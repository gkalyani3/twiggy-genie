from fastapi import APIRouter, Depends, HTTPException
import service
from auth import current_user
from database import SessionLocal

router = APIRouter(prefix="/api")


def run(fn, user, *args, **kwargs):
    with SessionLocal() as db:
        try:
            return fn(db, user, *args, **kwargs)
        except ValueError as e:
            raise HTTPException(400, str(e))


@router.get("/search")
def search(query: str = "", cuisine: str = "", max_price: int | None = None, min_rating: float = 0,
           max_eta: int | None = None, min_spice: int = 1, user=Depends(current_user)):
    return run(service.search_restaurants, user, query, cuisine, max_price, min_rating, max_eta, min_spice)


@router.get("/menu/{restaurant_id}")
def menu(restaurant_id: str, user=Depends(current_user)):
    return run(service.get_menu, user, restaurant_id)


@router.get("/cart")
def cart(user=Depends(current_user)):
    return run(service.view_cart, user)


@router.post("/cart")
def add(dish_id: str, quantity: int = 1, user=Depends(current_user)):
    return run(service.add_to_cart, user, dish_id, quantity)


@router.post("/orders/preview")
def preview(user=Depends(current_user)):
    return run(service.preview_order, user)


@router.post("/orders")
def place(confirmation_id: str, confirm_high_value: bool = False, user=Depends(current_user)):
    return run(service.place_order, user, confirmation_id, confirm_high_value)


@router.get("/orders/{order_id}")
def track(order_id: str, user=Depends(current_user)):
    return run(service.track_order, user, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: str, user=Depends(current_user)):
    return run(service.cancel_order, user, order_id)
