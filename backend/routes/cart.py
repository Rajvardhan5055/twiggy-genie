
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.database import (
    carts_collection,
    dishes_collection,
    restaurants_collection
)
from backend.routes.auth import get_current_user
from backend.routes.restaurants import is_dish_allowed

router = APIRouter()


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


# Add a dish to the user's cart
@router.post("/api/cart/add")
def add_to_cart(
    request: AddToCartRequest,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    profile = current_user["profile"]

    # Find the requested dish
    dish = dishes_collection.find_one({"id": request.dish_id})

    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")

    # Check dietary, allergy and budget restrictions
    if not is_dish_allowed(dish, profile):
        raise HTTPException(
            status_code=400,
            detail="Dish does not match your food preferences"
        )

    # Find the restaurant
    restaurant = restaurants_collection.find_one({
        "id": dish["restaurant_id"],
        "city": {
            "$regex": f"^{profile['city']}$",
            "$options": "i"
        }
    })

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found in your city"
        )

    if not restaurant.get("is_open", False):
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    # Retrieve the user's existing cart
    cart = carts_collection.find_one({"user_id": user_id})

    # Create a new cart if one doesn't exist
    if not cart:
        cart = {
            "user_id": user_id,
            "restaurant_id": restaurant["id"],
            "restaurant_name": restaurant["name"],
            "items": []
        }

    # Keep one restaurant per cart
    if cart["restaurant_id"] != restaurant["id"]:
        raise HTTPException(
            status_code=400,
            detail="Your cart already contains dishes from another restaurant. Clear it first."
        )

    # Check whether the dish is already in the cart
    existing_item = next(
        (item for item in cart["items"]
         if item["dish_id"] == dish["id"]),
        None
    )

    if existing_item:
        existing_item["quantity"] += request.quantity
    else:
        cart["items"].append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "price": dish["price"],
            "quantity": request.quantity
        })

    # Calculate the total
    cart["total"] = sum(
        item["price"] * item["quantity"]
        for item in cart["items"]
    )

    # Save the updated cart
    carts_collection.replace_one(
        {"user_id": user_id},
        cart,
        upsert=True
    )
    cart.pop("_id", None)
    return {
        "message": "Dish added to cart successfully",
        "cart": cart
    }


# View the user's cart
@router.get("/api/cart")
def view_cart(
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    cart = carts_collection.find_one(
        {"user_id": user_id},
        {"_id": 0}
    )

    if not cart:
        return {
            "message": "Your cart is empty",
            "items": [],
            "total": 0
        }

    return cart
class UpdateCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(ge=0, le=20)


# Update quantity or remove a dish from the user's cart
@router.patch("/api/cart/item")
def update_cart_item(
    request: UpdateCartItemRequest,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    cart = carts_collection.find_one({"user_id": user_id})

    if not cart or not cart.get("items"):
        raise HTTPException(status_code=404, detail="Your cart is empty")

    updated_items = []
    found = False
    for item in cart["items"]:
        if item["dish_id"] == request.dish_id:
            found = True
            if request.quantity > 0:
                updated_items.append({**item, "quantity": request.quantity})
        else:
            updated_items.append(item)

    if not found:
        raise HTTPException(status_code=404, detail="Dish not found in cart")

    if not updated_items:
        carts_collection.delete_one({"user_id": user_id})
        return {
            "message": "Item removed and cart is now empty",
            "cart": {"items": [], "total": 0}
        }

    cart["items"] = updated_items
    cart["total"] = sum(item["price"] * item["quantity"] for item in updated_items)

    carts_collection.replace_one({"user_id": user_id}, cart, upsert=True)
    cart.pop("_id", None)
    return {
        "message": "Cart updated successfully",
        "cart": cart
    }


# Clear the user's cart
@router.delete("/api/cart")
def clear_cart(
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    result = carts_collection.delete_one({
        "user_id": user_id
    })

    return {
        "message": "Your cart has been cleared successfully.",
        "cleared": result.deleted_count > 0
    }
