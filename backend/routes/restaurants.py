from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database import (
    restaurants_collection,
    dishes_collection
)
from backend.routes.auth import get_current_user

router = APIRouter()

DIET_STRICTNESS = {
    "jain": 1,
    "vegan": 2,
    "veg": 3,
    "eggetarian": 4,
    "nonveg": 5,
}


def resolve_stricter_diet(saved_diet: str, requested_diet: Optional[str]) -> str:
    """Return the stricter of saved_diet and requested_diet so preferences are never weakened."""
    saved = (saved_diet or "veg").lower().strip()
    if not requested_diet:
        return saved
    requested = requested_diet.lower().strip()
    if requested not in DIET_STRICTNESS:
        return saved
    if saved == "jain" or requested == "jain":
        return "jain"
    if saved == "vegan" or requested == "vegan":
        return "vegan" if saved != "jain" else "jain"
    if DIET_STRICTNESS.get(requested, 99) <= DIET_STRICTNESS.get(saved, 99):
        return requested
    return saved


def is_dish_allowed(dish, profile):
    diet = profile.get("diet", "veg").lower().strip()

    allergens = {
        str(item).lower().strip()
        for item in profile.get("allergens", [])
        if str(item).strip()
    }

    dish_type = str(dish.get("veg_type", "")).lower().strip()

    dish_allergens = dish.get("allergens", [])
    if isinstance(dish_allergens, str):
        dish_allergens = [dish_allergens]

    dish_allergens = {
        str(item).lower().strip()
        for item in dish_allergens
        if str(item).strip()
    }

    # Dietary restrictions
    if diet == "veg" and dish_type != "veg":
        return False

    if diet == "vegan":
        if dish_type != "veg":
            return False
        if dish_allergens.intersection({"dairy", "egg"}):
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
    limit: int = Query(default=10, ge=1, le=50),
    q: Optional[str] = Query(default=None, max_length=100),
    cuisine: Optional[str] = Query(default=None, max_length=60),
    max_price: Optional[float] = Query(default=None, gt=0),
    min_spice: Optional[int] = Query(default=None, ge=1, le=5),
    max_prep_minutes: Optional[int] = Query(default=None, ge=1, le=180),
    diet: Optional[str] = Query(default=None, max_length=20),
):
    profile = current_user["profile"]
    saved_budget = float(profile.get("budget", 500))
    effective_budget = min(saved_budget, float(max_price)) if max_price is not None else saved_budget
    effective_diet = resolve_stricter_diet(profile.get("diet", "veg"), diet)

    effective_profile = {
        **profile,
        "diet": effective_diet,
        "budget": effective_budget,
    }

    query_filter: dict = {
        "city": {
            "$regex": f"^{profile['city']}$",
            "$options": "i"
        },
        "is_open": True
    }

    if cuisine:
        query_filter["cuisine"] = {
            "$regex": f"^{cuisine.strip()}$",
            "$options": "i"
        }

    restaurants = list(restaurants_collection.find(query_filter).limit(120))
    search_term = q.strip().lower() if q else ""

    results = []

    for restaurant in restaurants:
        dishes = list(dishes_collection.find({
            "restaurant_id": restaurant["id"]
        }))

        restaurant_matches_q = (
            not search_term
            or search_term in restaurant["name"].lower()
            or search_term in restaurant.get("cuisine", "").lower()
        )

        matching_dishes = []
        for dish in dishes:
            if not is_dish_allowed(dish, effective_profile):
                continue
            if min_spice is not None:
                spice = dish.get("spice_level")
                if spice is None or spice < min_spice:
                    continue
            if max_prep_minutes is not None:
                prep = dish.get("prep_minutes")
                if prep is None or prep > max_prep_minutes:
                    continue
            if search_term and not restaurant_matches_q:
                if search_term not in dish["name"].lower():
                    continue
            matching_dishes.append(format_dish(dish))

        if matching_dishes:
            matching_dishes.sort(key=lambda d: (-(d.get("rating") or 0), d.get("price", 0)))
            results.append({
                "restaurant_id": restaurant["id"],
                "name": restaurant["name"],
                "city": restaurant["city"],
                "cuisine": restaurant["cuisine"],
                "rating": restaurant["rating"],
                "open_hours": restaurant.get("open_hours"),
                "price_band": restaurant.get("price_band"),
                "dishes": matching_dishes
            })

    results.sort(key=lambda r: -(r.get("rating") or 0))
    results = results[:limit]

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
        "restaurant_id": restaurant["id"],
        "cuisine": restaurant.get("cuisine"),
        "rating": restaurant.get("rating"),
        "is_open": restaurant.get("is_open", True),
        "total_dishes": len(matching_dishes),
        "menu": matching_dishes
    }
