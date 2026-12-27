from mcp.server.fastmcp import FastMCP, Context
from mcp.server.auth.middleware.auth_context import get_access_token
import secrets
import os
from datetime import datetime, timezone, timedelta
from backend.database import (
    users_collection,
    restaurants_collection,
    dishes_collection,
    carts_collection,
    confirmations_collection,
    orders_collection
)
from mcp.server.transport_security import TransportSecuritySettings
from backend.routes.restaurants import is_dish_allowed
from pydantic import AnyHttpUrl
from mcp.server.auth.settings import AuthSettings
from backend.mcp_server.auth import TwiggyTokenVerifier
render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME")
render_url = os.getenv("RENDER_EXTERNAL_URL", "http://127.0.0.1:8000").rstrip("/")

allowed_hosts = [
    "twiggy-genie-api-sdta.onrender.com",
    "twiggy-genie-api-sdta.onrender.com:*",
    "localhost",
    "localhost:*",
    "127.0.0.1",
    "127.0.0.1:*",
]
if render_host:
    for host_entry in (render_host, f"{render_host}:*"):
        if host_entry not in allowed_hosts:
            allowed_hosts.append(host_entry)

mcp = FastMCP(
    "Twiggy Genie",
    token_verifier=TwiggyTokenVerifier(),

    auth=AuthSettings(
        issuer_url=AnyHttpUrl(
            os.getenv(
                "MCP_ISSUER_URL",
                render_url
            )
        ),
        resource_server_url=AnyHttpUrl(
            os.getenv(
                "MCP_RESOURCE_SERVER_URL",
                f"{render_url}/mcp"
            )
        ),
        required_scopes=["user"],
    ),

    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=allowed_hosts,
        allowed_origins=[
            "https://twiggy-genie-api-sdta.onrender.com",
            "https://twiggy-genie-rose-eta.vercel.app",
            "http://localhost:*",
            "http://127.0.0.1:*",
        ],
    ),
)

def get_authenticated_user(ctx: Context):
    access_token = get_access_token()

    if not access_token:
        raise PermissionError("Authentication required")

    user_id = access_token.client_id

    user = users_collection.find_one({"user_id": user_id})

    if not user:
        raise PermissionError("Authenticated user not found")

    return user


@mcp.tool()
def search_restaurants(
    limit: int = 10,
    city: str = None,
    diet: str = None,
    max_budget: float = None,
    min_spice_level: int = None,
    ctx: Context = None
) -> dict:
    """
    Search restaurants using saved user restrictions and optional AI filters.
    """
    user = get_authenticated_user(ctx)
    profile = user["profile"]

    # Use the requested city, otherwise use the saved profile city.
    search_city = city.strip() if city else profile["city"]

    # Never allow AI filters to weaken saved dietary restrictions.
    saved_diet = profile.get("diet", "veg").lower()
    requested_diet = diet.lower() if diet else saved_diet

    diet_priority = {
        "veg": 1,
        "eggetarian": 2,
        "nonveg": 3
    }

    if saved_diet == "jain":
        effective_diet = "jain"
    elif requested_diet == "jain":
        effective_diet = "jain"
    elif diet_priority.get(requested_diet, 99) <= diet_priority.get(saved_diet, 99):
        effective_diet = requested_diet
    else:
        effective_diet = saved_diet

    # Never allow the requested budget to exceed the saved budget.
    saved_budget = float(profile.get("budget", 500))
    effective_budget = saved_budget

    if max_budget is not None:
        effective_budget = min(saved_budget, float(max_budget))

    # Build temporary profile for dish filtering.
    effective_profile = {
        **profile,
        "diet": effective_diet,
        "budget": effective_budget
    }

    restaurants = restaurants_collection.find({
        "city": {
            "$regex": f"^{search_city}$",
            "$options": "i"
        },
        "is_open": True
    }).limit(min(max(limit, 1), 50))

    results = []

    for restaurant in restaurants:
        dishes = dishes_collection.find({
            "restaurant_id": restaurant["id"]
        })

        matching_dishes = []

        for dish in dishes:
            if not is_dish_allowed(dish, effective_profile):
                continue

            spice_level = dish.get("spice_level")

            if min_spice_level is not None:
                if spice_level is None or spice_level < min_spice_level:
                    continue

            matching_dishes.append({
                "dish_id": dish["id"],
                "name": dish["name"],
                "price": dish["price"],
                "veg_type": dish["veg_type"],
                "spice_level": spice_level,
                "rating": dish.get("rating")
            })

        if matching_dishes:
            results.append({
                "restaurant_id": restaurant["id"],
                "name": restaurant["name"],
                "city": restaurant["city"],
                "cuisine": restaurant["cuisine"],
                "rating": restaurant["rating"],
                "dishes": matching_dishes
            })

    return {
        "total_restaurants": len(results),
        "filters_applied": {
            "city": search_city,
            "diet": effective_diet,
            "max_budget": effective_budget,
            "min_spice_level": min_spice_level
        },
        "restaurants": results
    }

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str) -> dict:
    """
    Get the available menu of a restaurant based on the user's food preferences.
    """


    user = get_authenticated_user(ctx)
    profile = user["profile"]

    restaurant = restaurants_collection.find_one({
        "id": restaurant_id,
        "city": {
            "$regex": f"^{profile['city']}$",
            "$options": "i"
        },
        "is_open": True
    })

    if not restaurant:
        return {"error": "Restaurant not found, closed or unavailable"}

    dishes = dishes_collection.find({
        "restaurant_id": restaurant_id
    })

    matching_dishes = [
        {
            "dish_id": dish["id"],
            "name": dish["name"],
            "price": dish["price"],
            "veg_type": dish["veg_type"],
            "jain_friendly": dish.get("jain_friendly", False),
            "spice_level": dish.get("spice_level"),
            "rating": dish.get("rating")
        }
        for dish in dishes
        if is_dish_allowed(dish, profile)
    ]

    return {
        "restaurant": restaurant["name"],
        "total_dishes": len(matching_dishes),
        "menu": matching_dishes
    }
@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: int = 1) -> dict:
    """
    Add an eligible dish to the user's shopping cart.
    """
    user = get_authenticated_user(ctx)
    user_id = user["user_id"]
    profile = user["profile"]
    if quantity < 1 or quantity > 20:
        return {"error": "Quantity must be between 1 and 20"}

    user = users_collection.find_one({"user_id": user_id})

    if not user:
        return {"error": "User not found"}

    profile = user["profile"]

    dish = dishes_collection.find_one({"id": dish_id})

    if not dish:
        return {"error": "Dish not found"}

    if not is_dish_allowed(dish, profile):
        return {"error": "Dish does not match user's food preferences"}

    restaurant = restaurants_collection.find_one({
        "id": dish["restaurant_id"],
        "city": {
            "$regex": f"^{profile['city']}$",
            "$options": "i"
        }
    })

    if not restaurant:
        return {"error": "Restaurant not found in user's city"}

    if not restaurant.get("is_open", False):
        return {"error": "Restaurant is currently closed"}

    cart = carts_collection.find_one({"user_id": user_id})

    if not cart:
        cart = {
            "user_id": user_id,
            "restaurant_id": restaurant["id"],
            "restaurant_name": restaurant["name"],
            "items": []
        }

    if cart["restaurant_id"] != restaurant["id"]:
        return {
            "error": "Your cart already contains dishes from another restaurant"
        }

    existing_item = next(
        (item for item in cart["items"] if item["dish_id"] == dish_id),
        None
    )

    if existing_item:
        existing_item["quantity"] += quantity
    else:
        cart["items"].append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "price": dish["price"],
            "quantity": quantity
        })

    cart["total"] = sum(
        item["price"] * item["quantity"]
        for item in cart["items"]
    )

    carts_collection.replace_one(
        {"user_id": user_id},
        cart,
        upsert=True
    )

    return {
        "message": "Dish added successfully",
        "restaurant": restaurant["name"],
        "cart": cart
    }
@mcp.tool()
def view_cart(ctx: Context) -> dict:
    """
    View the user's shopping cart and calculate the total amount.
    """


    user = get_authenticated_user(ctx)
    user_id = user["user_id"]
    cart = carts_collection.find_one(
        {"user_id": user_id},
        {"_id": 0}
    )

    if not cart or not cart.get("items"):
        return {
            "message": "Your cart is empty",
            "items": [],
            "total": 0
        }

    total = sum(
        item["price"] * item["quantity"]
        for item in cart["items"]
    )

    return {
        "restaurant": cart["restaurant_name"],
        "items": cart["items"],
        "total": total,
        "item_count": sum(
            item["quantity"] for item in cart["items"]
        )
    }
@mcp.tool()
def clear_cart(ctx: Context) -> dict:
    """
    Remove all items from the authenticated user's shopping cart.
    """
    user = get_authenticated_user(ctx)
    user_id = user["user_id"]

    result = carts_collection.delete_one({
        "user_id": user_id
    })

    if result.deleted_count == 0:
        return {
            "message": "Your cart is already empty",
            "items": [],
            "total": 0
        }

    return {
        "message": "Your cart has been cleared successfully",
        "items": [],
        "total": 0
    }
@mcp.tool()
def preview_order(ctx: Context) -> dict:
    """
    Review the cart and generate a temporary order confirmation ID.
    This tool does not place the order.
    """

    user = get_authenticated_user(ctx)
    user_id = user["user_id"]
    profile = user["profile"]

    cart = carts_collection.find_one({"user_id": user_id})

    if not cart or not cart.get("items"):
        return {"error": "Your cart is empty"}

    restaurant = restaurants_collection.find_one({
        "id": cart["restaurant_id"]
    })

    if not restaurant or not restaurant.get("is_open", False):
        return {"error": "Restaurant is currently closed"}

    profile = user["profile"]
    verified_items = []
    total = 0

    for item in cart["items"]:
        dish = dishes_collection.find_one({
            "id": item["dish_id"]
        })

        if not dish or not is_dish_allowed(dish, profile):
            return {
                "error": f"{item['name']} is no longer available or eligible"
            }

        subtotal = dish["price"] * item["quantity"]
        total += subtotal

        verified_items.append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "price": dish["price"],
            "quantity": item["quantity"],
            "subtotal": subtotal
        })

    confirmation_id = secrets.token_urlsafe(24)

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=10)

    confirmations_collection.insert_one({
        "confirmation_id": confirmation_id,
        "user_id": user_id,
        "restaurant_id": restaurant["id"],
        "restaurant_name": restaurant["name"],
        "items": verified_items,
        "total": total,
        "used": False,
        "created_at": now,
        "expires_at": expires_at
    })

    return {
        "message": "Order preview generated successfully",
        "confirmation_id": confirmation_id,
        "restaurant": restaurant["name"],
        "items": verified_items,
        "total": total,
        "requires_extra_confirmation": total > 2000,
        "expires_in_minutes": 10
    }
@mcp.tool()
def place_order(
    ctx: Context,
    confirmation_id: str,
    confirmed: bool,
    high_value_confirmed: bool = False
) -> dict:
    """
    Place an order using a valid confirmation ID.
    Requires explicit user confirmation.
    """
    user = get_authenticated_user(ctx)
    user_id = user["user_id"]
    if not confirmed:
        return {"error": "Order placement requires your explicit confirmation."}


    confirmation = confirmations_collection.find_one({
        "confirmation_id": confirmation_id,
        "user_id": user_id
    })

    if not confirmation:
        return {"error": "Invalid confirmation ID"}

    if confirmation["used"]:
        return {"error": "This confirmation ID has already been used"}

    expires_at = confirmation["expires_at"]

    # MongoDB may return a timezone-naive datetime.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)

    if now > expires_at:
        return {"error": "Confirmation has expired. Please preview your order again"}

    if confirmation["total"] > 2000 and not high_value_confirmed:
        return {
            "error": "Order exceeds ₹2,000. Additional confirmation is required"
        }

    restaurant = restaurants_collection.find_one({
        "id": confirmation["restaurant_id"]
    })

    if not restaurant or not restaurant.get("is_open", False):
        return {"error": "Restaurant is currently closed"}

    # Mark confirmation as used to prevent duplicate orders.
    result = confirmations_collection.update_one(
        {
            "confirmation_id": confirmation_id,
            "user_id": user_id,
            "used": False
        },
        {
            "$set": {
                "used": True,
                "used_at": now
            }
        }
    )

    if result.modified_count == 0:
        return {"error": "Confirmation has already been used"}

    order_id = secrets.token_hex(8)

    order = {
        "order_id": order_id,
        "user_id": user_id,
        "restaurant_id": confirmation["restaurant_id"],
        "restaurant": confirmation["restaurant_name"],
        "items": confirmation["items"],
        "total": confirmation["total"],
        "status": "PLACED",
        "created_at": now,
        "updated_at": now
    }

    orders_collection.insert_one(order)

    # Clear the cart after successful order placement.
    carts_collection.delete_one({"user_id": user_id})

    return {
        "message": "Order placed successfully!",
        "order_id": order_id,
        "restaurant": order["restaurant"],
        "items": order["items"],
        "total": order["total"],
        "status": order["status"]
    }
@mcp.tool()
def track_order(ctx: Context, order_id: str) -> dict:
    """
    Track an order and return its latest delivery status.
    """

    user = get_authenticated_user(ctx)
    user_id = user["user_id"]

    order = orders_collection.find_one({
        "order_id": order_id,
        "user_id": user_id
    })

    if not order:
        return {"error": "Order not found"}

    return {
        "order_id": order["order_id"],
        "restaurant": order["restaurant"],
        "items": order["items"],
        "total": order["total"],
        "status": order["status"],
        "created_at": order["created_at"].isoformat()
    }
@mcp.tool()
def cancel_order(ctx: Context, order_id: str) -> dict:
    """
    Cancel an order if it has not entered preparation.
    """

    user = get_authenticated_user(ctx)
    user_id = user["user_id"]

    order = orders_collection.find_one({
        "order_id": order_id,
        "user_id": user_id
    })

    if not order:
        return {"error": "Order not found"}

    if order["status"] not in ["PLACED", "ACCEPTED"]:
        return {
            "error": f"Order cannot be cancelled because its status is {order['status']}"
        }

    result = orders_collection.update_one(
        {
            "order_id": order_id,
            "user_id": user_id,
            "status": {"$in": ["PLACED", "ACCEPTED"]}
        },
        {
            "$set": {
                "status": "CANCELLED",
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )

    if result.modified_count == 0:
        return {"error": "Order status changed. Cancellation was not completed"}

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": "CANCELLED"
    }



if __name__ == "__main__":
    mcp.run()
