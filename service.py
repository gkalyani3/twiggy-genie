import hashlib, json, math, secrets, time
from sqlalchemy import Column, Integer, String, Float, Boolean, JSON
from database import Base
from models import Restaurant, Dish

STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


class CartItem(Base):
    __tablename__ = "cart_items"
    user_id = Column(Integer, primary_key=True)
    dish_id = Column(String, primary_key=True)
    quantity = Column(Integer)


class Confirmation(Base):
    __tablename__ = "confirmations"
    id = Column(String, primary_key=True)
    user_id = Column(Integer)
    cart_hash = Column(String)
    expires_at = Column(Float)
    used = Column(Boolean, default=False)


class Order(Base):
    __tablename__ = "orders"
    id = Column(String, primary_key=True)
    user_id = Column(Integer, index=True)
    items = Column(JSON)
    total = Column(Integer)
    created_at = Column(Float)
    cancelled = Column(Boolean, default=False)


# ---------- Guardrails ----------
def blocked_reason(user, dish, restaurant):
    bad = set(user.allergens) & set(dish.allergens)
    if bad:
        return f"Contains your allergen: {', '.join(sorted(bad))}"
    ok = {"veg": dish.veg_type == "veg",
          "jain": dish.veg_type == "veg" and dish.jain_friendly,
          "eggetarian": dish.veg_type in ("veg", "egg"),
          "nonveg": True}[user.diet]
    if not ok:
        return f"Not allowed for your {user.diet} diet"
    if not restaurant.is_open:
        return "Restaurant is closed"
    if restaurant.city != user.city:
        return "Restaurant does not deliver to your city"
    return None


def eta_minutes(user, dish, r):
    km = math.hypot(user.lat - r.lat, (user.lng - r.lng) * math.cos(math.radians(user.lat))) * 111
    return dish.prep_minutes + round(km * 3)  # 20 km/h


def show(user, d, r):
    # description ni return cheyyam (prompt injection)
    return {"dish_id": d.id, "name": d.name, "restaurant_id": r.id, "restaurant": r.name,
            "cuisine": r.cuisine, "price": d.price, "veg_type": d.veg_type,
            "spice_level": d.spice_level, "allergens": d.allergens, "rating": d.rating,
            "eta_minutes": eta_minutes(user, d, r)}


# ---------- Search and menu ----------
def search_restaurants(db, user, query="", cuisine="", max_price=None, min_rating=0,
                       max_eta=None, min_spice=1, limit=10):
    rows = db.query(Dish, Restaurant).join(Restaurant, Dish.restaurant_id == Restaurant.id)
    found = []
    for d, r in rows.filter(Restaurant.city == user.city):
        if blocked_reason(user, d, r):
            continue
        if query.lower() not in f"{d.name} {r.name}".lower():
            continue
        if cuisine and cuisine.lower() != r.cuisine.lower():
            continue
        if max_price is not None and d.price > max_price:
            continue
        if r.rating < min_rating or d.spice_level < min_spice:
            continue
        item = show(user, d, r)
        if max_eta is None or item["eta_minutes"] <= max_eta:
            found.append(item)
    found.sort(key=lambda x: (-x["rating"], x["eta_minutes"]))
    return {"results": found[:limit]}


def get_menu(db, user, restaurant_id):
    r = db.get(Restaurant, restaurant_id)
    if not r:
        raise ValueError("Restaurant not found")
    dishes = db.query(Dish).filter_by(restaurant_id=r.id).all()
    return {"restaurant": r.name, "is_open": r.is_open,
            "dishes": [show(user, d, r) for d in dishes if not blocked_reason(user, d, r)]}


# ---------- Cart ----------
def view_cart(db, user):
    items, total, eta = [], 0, 0
    for c in db.query(CartItem).filter_by(user_id=user.id).order_by(CartItem.dish_id):
        d = db.get(Dish, c.dish_id)
        r = db.get(Restaurant, d.restaurant_id)
        items.append({**show(user, d, r), "quantity": c.quantity})
        total += d.price * c.quantity
        eta = max(eta, eta_minutes(user, d, r))
    return {"items": items, "total": total, "eta_minutes": eta,
            "over_budget": total > user.budget}


def add_to_cart(db, user, dish_id, quantity=1):
    d = db.get(Dish, dish_id)
    if not d:
        raise ValueError("Dish not found")
    item = db.get(CartItem, (user.id, dish_id))
    new_qty = (item.quantity if item else 0) + quantity  # negative = remove
    if new_qty > 50:
        raise ValueError("Maximum quantity is 50")
    if new_qty <= 0:
        if item:
            db.delete(item)
    else:
        reason = blocked_reason(user, d, db.get(Restaurant, d.restaurant_id))
        if reason:
            raise ValueError(reason)
        for other in view_cart(db, user)["items"]:
            if other["restaurant_id"] != d.restaurant_id:
                raise ValueError("Cart has another restaurant. Remove those items first")
        if item:
            item.quantity = new_qty
        else:
            db.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=new_qty))
    db.commit()
    return view_cart(db, user)


# ---------- Order ----------
def safe_cart(db, user):
    cart = view_cart(db, user)
    if not cart["items"]:
        raise ValueError("Cart is empty")
    for i in cart["items"]:  # malli check
        d = db.get(Dish, i["dish_id"])
        reason = blocked_reason(user, d, db.get(Restaurant, d.restaurant_id))
        if reason:
            raise ValueError(f"{d.name}: {reason}")
    key = json.dumps([[i["dish_id"], i["quantity"], i["price"]] for i in cart["items"]])
    return cart, hashlib.sha256(key.encode()).hexdigest()


def preview_order(db, user):
    cart, cart_hash = safe_cart(db, user)
    cid = secrets.token_urlsafe(12)
    db.add(Confirmation(id=cid, user_id=user.id, cart_hash=cart_hash, expires_at=time.time() + 600))
    db.commit()
    return {**cart, "confirmation_id": cid, "needs_extra_confirmation": cart["total"] > 2000}


def place_order(db, user, confirmation_id, confirm_high_value=False):
    c = db.get(Confirmation, confirmation_id)
    if not c or c.user_id != user.id or c.used or c.expires_at < time.time():
        raise ValueError("Invalid or expired confirmation id. Call preview_order again")
    cart, cart_hash = safe_cart(db, user)
    if cart_hash != c.cart_hash:
        raise ValueError("Cart changed. Call preview_order again")
    if cart["total"] > 2000 and not confirm_high_value:
        raise ValueError("Above Rs 2000: ask the user again, then set confirm_high_value=true")
    claimed = db.query(Confirmation).filter_by(id=c.id, used=False).update({"used": True})
    if not claimed:
        raise ValueError("Confirmation id already used")
    order = Order(id="O" + secrets.token_hex(6), user_id=user.id, items=cart["items"],
                  total=cart["total"], created_at=time.time())
    db.add(order)
    db.query(CartItem).filter_by(user_id=user.id).delete()
    db.commit()
    return track_order(db, user, order.id)


def find_order(db, user, order_id):
    o = db.get(Order, order_id)
    if not o or o.user_id != user.id:
        raise ValueError("Order not found")
    return o


def track_order(db, user, order_id):
    o = find_order(db, user, order_id)
    step = min(int((time.time() - o.created_at) // 60), 4)  # 1 min per stage
    return {"order_id": o.id, "status": "CANCELLED" if o.cancelled else STAGES[step],
            "total": o.total, "items": o.items}


def cancel_order(db, user, order_id):
    if track_order(db, user, order_id)["status"] not in ("PLACED", "ACCEPTED"):
        raise ValueError("This order can no longer be cancelled")
    find_order(db, user, order_id).cancelled = True
    db.commit()
    return track_order(db, user, order_id)
