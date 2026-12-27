from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database import (
    restaurants_collection,
    dishes_collection
)
from backend.routes.auth import get_current_user

router = APIRouter()


def is_dish_allowed(dish, profile):
    diet = profile.get("diet", "veg").lower()

    allergens = {
        str(item).lower().strip()
        for item in profile.get("allergens", [])
    }

    dish_type = str(dish.get("veg_type", "")).lower()

    # Dietary restrictions
    if diet == "veg" and dish_type != "veg":
        return False

    if diet == "jain":
        if dish_type != "veg":
            return False

        if dish.get("jain_friendly") is not True:
            return False

    if diet == "eggetarian":
        if dish_type not in ["veg", "egg"]:
            return False

    # Allergen restrictions
    dish_allergens = dish.get("allergens", [])

    if isinstance(dish_allergens, str):
        dish_allergens = [dish_allergens]

    dish_allergens = {
        str(item).lower().strip()
        for item in dish_allergens
    }

    if allergens.intersection(dish_allergens):
        return False

    # Budget restriction
    budget = float(profile.get("budget", 500))
    price = float(dish.get("price", 0))

    if price > budget:
        return False

    return True


def format_dish(dish):
    """Return dish information without removing validation fields."""
    return {
        "id": dish["id"],
        "name": dish["name"],
        "price": dish["price"],
        "veg_type": dish.get("veg_type"),
        "jain_friendly": dish.get("jain_friendly", False),
        "allergens": dish.get("allergens", []),
        "spice_level": dish.get("spice_level"),
        "prep_minutes": dish.get("prep_minutes"),
        "rating": dish.get("rating")
    }


@router.get("/api/restaurants/search")
def search_restaurants(
    current_user: dict = Depends(get_current_user),
    limit: int = Query(default=10, ge=1, le=50)
):
    profile = current_user["profile"]

    restaurants = restaurants_collection.find({
        "city": {
            "$regex": f"^{profile['city']}$",
            "$options": "i"
        },
        "is_open": True
    }).limit(50)

    results = []

    for restaurant in restaurants:
        dishes = dishes_collection.find({
            "restaurant_id": restaurant["id"]
        })

        matching_dishes = [
            format_dish(dish)
            for dish in dishes
            if is_dish_allowed(dish, profile)
        ]

        if matching_dishes:
            results.append({
                "restaurant_id": restaurant["id"],
                "name": restaurant["name"],
                "city": restaurant["city"],
                "cuisine": restaurant["cuisine"],
                "rating": restaurant["rating"],
                "dishes": matching_dishes
            })

        if len(results) >= limit:
            break

    return {
        "total_restaurants": len(results),
        "restaurants": results
    }


@router.get("/api/restaurants/{restaurant_id}/menu")
def get_restaurant_menu(
    restaurant_id: str,
    current_user: dict = Depends(get_current_user)
):
    profile = current_user["profile"]

    restaurant = restaurants_collection.find_one({
        "id": restaurant_id,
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

    dishes = dishes_collection.find({
        "restaurant_id": restaurant_id
    })

    matching_dishes = [
        format_dish(dish)
        for dish in dishes
        if is_dish_allowed(dish, profile)
    ]

    return {
        "restaurant": restaurant["name"],
        "total_dishes": len(matching_dishes),
        "menu": matching_dishes
    }
