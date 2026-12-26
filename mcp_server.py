from pydantic import BaseModel
from mcp.server.mcpserver import MCPServer, Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
import service
from auth import current_user
from database import SessionLocal

mcp = MCPServer("twiggy", instructions=(
    "Order food on Twiggy. Show the preview_order result to the user and get a clear yes "
    "before place_order. If the request is vague, ask one question."))


# ---------- Output schemas ----------
class DishOut(BaseModel):
    dish_id: str
    name: str
    restaurant_id: str
    restaurant: str
    cuisine: str
    price: int
    veg_type: str
    spice_level: int
    allergens: list[str]
    rating: float
    eta_minutes: int


class SearchOut(BaseModel):
    results: list[DishOut]


class MenuOut(BaseModel):
    restaurant: str
    is_open: bool
    dishes: list[DishOut]


class CartDish(DishOut):
    quantity: int


class CartOut(BaseModel):
    items: list[CartDish]
    total: int
    eta_minutes: int
    over_budget: bool


class PreviewOut(CartOut):
    confirmation_id: str
    needs_extra_confirmation: bool


class OrderOut(BaseModel):
    order_id: str
    status: str
    total: int
    items: list[CartDish]


def run(ctx, fn, *args):
    user = current_user((ctx.headers or {}).get("authorization", ""))  # token -> user
    with SessionLocal() as db:
        try:
            return fn(db, user, *args)
        except ValueError as e:
            raise ToolError(str(e))


# ---------- Tools ----------
@mcp.tool()
def search_restaurants(ctx: Context, query: str = "", cuisine: str = "", max_price: int | None = None,
                       min_rating: float = 0, max_eta: int | None = None, min_spice: int = 1) -> SearchOut:
    """Search dishes safe for this user (diet and allergens already filtered). query is only a dish or restaurant name such as biryani; leave it empty otherwise. For spicy use min_spice=3. max_price is per item in rupees, max_eta in minutes."""    
    return run(ctx, service.search_restaurants, query, cuisine, max_price, min_rating, max_eta, min_spice)


@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str) -> MenuOut:
    """Menu of a restaurant, filtered for the user's diet and allergens."""
    return run(ctx, service.get_menu, restaurant_id)


@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: int = 1) -> CartOut:
    """Add quantity of a dish. A negative quantity removes."""
    return run(ctx, service.add_to_cart, dish_id, quantity)


@mcp.tool()
def view_cart(ctx: Context) -> CartOut:
    """Show the current cart."""
    return run(ctx, service.view_cart)


@mcp.tool()
def preview_order(ctx: Context) -> PreviewOut:
    """Preview the cart and get a confirmation_id. Show this to the user."""
    return run(ctx, service.preview_order)


@mcp.tool()
def place_order(ctx: Context, confirmation_id: str, confirm_high_value: bool = False) -> OrderOut:
    """Place the order only after the user says yes. confirm_high_value needs a second yes above Rs 2000."""
    return run(ctx, service.place_order, confirmation_id, confirm_high_value)


@mcp.tool()
def track_order(ctx: Context, order_id: str) -> OrderOut:
    """Current status of an order."""
    return run(ctx, service.track_order, order_id)


@mcp.tool()
def cancel_order(ctx: Context, order_id: str) -> OrderOut:
    """Cancel an order that is not yet being prepared."""
    return run(ctx, service.cancel_order, order_id)


# Deploy chesina domain lo pani cheyyali; security bearer token dwara
mcp_app = mcp.streamable_http_app(
    stateless_http=True, json_response=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))