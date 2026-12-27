
import secrets
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException

from backend.database import (
    carts_collection,
    dishes_collection,
    restaurants_collection,
    confirmations_collection,
    orders_collection
)

from backend.routes.auth import get_current_user
from backend.routes.restaurants import is_dish_allowed

router = APIRouter()


@router.post("/api/order/preview")
def preview_order(
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    profile = current_user["profile"]

    # Find the user's cart
    cart = carts_collection.find_one({"user_id": user_id})

    if not cart or not cart.get("items"):
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    # Check that the restaurant is still open
    restaurant = restaurants_collection.find_one({
        "id": cart["restaurant_id"],
        "is_open": True
    })

    if not restaurant:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed or unavailable"
        )

    validated_items = []
    total = 0

    # Verify every dish and calculate the latest price
    for item in cart["items"]:
        dish = dishes_collection.find_one({
            "id": item["dish_id"],
            "restaurant_id": restaurant["id"]
        })

        if not dish or not is_dish_allowed(dish, profile):
            raise HTTPException(
                status_code=400,
                detail=f"Dish {item['dish_id']} is no longer eligible"
            )

        quantity = item["quantity"]
        price = dish["price"]
        subtotal = price * quantity
        total += subtotal

        validated_items.append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "price": price,
            "quantity": quantity,
            "subtotal": subtotal
        })

    # Generate a confirmation ID valid for 10 minutes
    confirmation_id = secrets.token_urlsafe(24)

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    confirmation_data = {
        "confirmation_id": confirmation_id,
        "user_id": user_id,
        "restaurant_id": restaurant["id"],
        "restaurant_name": restaurant["name"],
        "items": validated_items,
        "total": total,
        "used": False,
        "created_at": datetime.now(timezone.utc),
        "expires_at": expires_at
    }

    confirmations_collection.insert_one(confirmation_data)

    return {
        "message": "Order preview generated successfully",
        "confirmation_id": confirmation_id,
        "restaurant": restaurant["name"],
        "items": validated_items,
        "total": total,
        "requires_extra_confirmation": total > 2000,
        "expires_in_minutes": 10,
        "message_for_user": (
            "Your order exceeds Rs. 2000. Please provide explicit "
            "additional confirmation."
            if total > 2000
            else "Please review your order and confirm before placing it."
        )
    }


from pydantic import BaseModel


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirmed: bool
    high_value_confirmed: bool = False


@router.post("/api/order/place")
def place_order(
    request: PlaceOrderRequest,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    # Require explicit user confirmation
    if not request.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Please confirm your order before placing it"
        )

    # Find the confirmation created during preview
    confirmation = confirmations_collection.find_one({
        "confirmation_id": request.confirmation_id,
        "user_id": user_id,
        "used": False
    })

    if not confirmation:
        raise HTTPException(
            status_code=400,
            detail="Invalid or already used confirmation ID"
        )

    # Check confirmation expiry
    now = datetime.now(timezone.utc)

    expires_at = confirmation["expires_at"]

    if expires_at.tzinfo is None:
         expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Confirmation has expired. Please preview again."
        )

    # Require extra confirmation for orders above Rs. 2000
    if confirmation["total"] > 2000 and not request.high_value_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Additional confirmation required for orders above Rs. 2000"
        )

    # Check that the restaurant is still open
    restaurant = restaurants_collection.find_one({
        "id": confirmation["restaurant_id"],
        "is_open": True
    })

    if not restaurant:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed or unavailable"
        )

    # Atomically mark confirmation as used.
    # This prevents the same confirmation from placing two orders.
    result = confirmations_collection.update_one(
        {
            "confirmation_id": request.confirmation_id,
            "user_id": user_id,
            "used": False,
            "expires_at": {"$gt": now}
        },
        {
            "$set": {"used": True}
        }
    )

    if result.modified_count != 1:
        raise HTTPException(
            status_code=400,
            detail="Confirmation is invalid, expired or already used"
        )

    # Create the order
    order_id = secrets.token_hex(8)

    order_data = {
        "order_id": order_id,
        "user_id": user_id,
        "restaurant_id": confirmation["restaurant_id"],
        "restaurant_name": confirmation["restaurant_name"],
        "restaurant": confirmation["restaurant_name"],
        "items": confirmation["items"],
        "total": confirmation["total"],
        "status": "PLACED",
        "created_at": now,
        "updated_at": now
    }

    orders_collection.insert_one(order_data)

    # Empty the user's cart after successful order placement
    carts_collection.delete_one({"user_id": user_id})

    return {
        "message": "Order placed successfully!",
        "order_id": order_id,
        "restaurant": confirmation["restaurant_name"],
        "items": confirmation["items"],
        "total": confirmation["total"],
        "status": "PLACED"
    }


@router.get("/api/orders")
def list_orders(
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    orders = list(
        orders_collection.find({"user_id": user_id}, {"_id": 0})
        .sort("created_at", -1)
        .limit(20)
    )
    formatted = [
        {
            "order_id": order["order_id"],
            "restaurant_id": order.get("restaurant_id"),
            "restaurant": order.get("restaurant_name") or order.get("restaurant"),
            "items": order.get("items", []),
            "total": order.get("total", 0),
            "status": order.get("status", "PLACED"),
            "created_at": order.get("created_at"),
        }
        for order in orders
    ]
    return {"orders": formatted}

@router.get("/api/order/{order_id}/track")
def track_order(
    order_id: str,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    order = orders_collection.find_one(
        {
            "order_id": order_id,
            "user_id": user_id
        },
        {"_id": 0}
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "order_id": order["order_id"],
        "restaurant": order.get("restaurant_name") or order.get("restaurant"),
        "items": order["items"],
        "total": order["total"],
        "status": order["status"],
        "created_at": order["created_at"]
    }
@router.post("/api/order/{order_id}/cancel")
def cancel_order(
    order_id: str,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    order = orders_collection.find_one({
        "order_id": order_id,
        "user_id": user_id
    })

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    allowed_statuses = ["PLACED", "ACCEPTED"]

    if order["status"] not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be cancelled at {order['status']} stage"
        )

    result = orders_collection.update_one(
        {
            "order_id": order_id,
            "user_id": user_id,
            "status": {"$in": allowed_statuses}
        },
        {
            "$set": {
                "status": "CANCELLED",
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )

    if result.modified_count != 1:
        raise HTTPException(
            status_code=400,
            detail="Order status changed. Please check your order again."
        )

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": "CANCELLED"
    }
