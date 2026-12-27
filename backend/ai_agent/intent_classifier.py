import json
import logging
import os
import re
from typing import Optional

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

logger = logging.getLogger("twiggy.intent")

ALLOWED_INTENTS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "clear_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
    "get_order_history",
    "compare_restaurants",
    "general",
}

SYSTEM_PROMPT = """
You are the intent classifier for Twiggy Genie, an AI food ordering assistant.
Identify the customer's intent and extract relevant structured filters.

Allowed intents:
- search_restaurants
- get_menu
- add_to_cart
- view_cart
- clear_cart
- preview_order
- place_order
- track_order
- cancel_order
- get_order_history
- compare_restaurants
- general

Return ONLY valid JSON in this format:
{
  "intent": "search_restaurants",
  "restaurant_id": null,
  "restaurant_id_b": null,
  "dish_id": null,
  "quantity": 1,
  "order_id": null,
  "city": null,
  "diet": null,
  "cuisine": null,
  "query": null,
  "max_budget": null,
  "min_spice_level": null,
  "max_prep_minutes": null,
  "exclude_allergens": [],
  "message": "short explanation"
}

Extraction rules:
1. Extract IDs only when explicitly provided (e.g. R001, D0001, order hex IDs).
2. Extract quantity when mentioned; otherwise use 1.
3. Never invent restaurant, dish, or order IDs.
4. Extract city only when explicitly mentioned.
5. Extract diet only when explicitly requested: veg, vegan, jain, eggetarian, or nonveg.
6. Extract cuisine when explicitly mentioned (South Indian, North Indian, Biryani, Chinese, Healthy, Street Food, Desserts, Seafood).
7. Extract query for specific dish/food keywords (e.g. "paneer", "dosa", "healthy", "biryani").
8. Extract max_budget when the customer mentions a spending limit.
9. Extract min_spice_level: mild=1, medium=2, spicy=3, very spicy=4, extremely spicy=5.
10. Extract max_prep_minutes if user mentions delivery/prep speed (e.g. "within 30 minutes" -> 30).
11. Extract exclude_allergens if user mentions avoiding allergens (peanut, dairy, gluten, shellfish, soy, egg, tree_nut).
12. Never decide that an order is confirmed or execute an action.
"""


def get_llm(model: str = "openai/gpt-oss-120b", temperature: float = 0) -> Optional[ChatGroq]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        logger.warning("GROQ_API_KEY is not set; LLM features will use deterministic fallback.")
        return None
    return ChatGroq(
        model=os.getenv("GROQ_MODEL", model),
        temperature=temperature,
        timeout=25,
        max_retries=1,
    )


def _rule_based_intent(message: str) -> dict:
    """Deterministic fallback intent extraction when the LLM is unavailable."""
    lower = message.lower().strip()
    base = {
        "intent": "general",
        "restaurant_id": None,
        "restaurant_id_b": None,
        "dish_id": None,
        "quantity": 1,
        "order_id": None,
        "city": None,
        "diet": None,
        "cuisine": None,
        "query": None,
        "max_budget": None,
        "min_spice_level": None,
        "max_prep_minutes": None,
        "exclude_allergens": [],
        "message": "Fallback rule classification",
    }

    restaurant_ids = re.findall(r"\bR\d{3,4}\b", message, re.I)
    dish_ids = re.findall(r"\bD\d{4}\b", message, re.I)
    qty_match = re.search(r"\b(\d+)\b", lower)
    budget_match = re.search(r"(?:under|below|max|budget|rs\.?|₹)\s*(\d+)", lower)

    for d in ("vegan", "jain", "eggetarian", "nonveg", "veg"):
        if re.search(rf"\b{d}\b", lower):
            base["diet"] = d
            break

    if budget_match:
        base["max_budget"] = float(budget_match.group(1))
    if "spicy" in lower:
        base["min_spice_level"] = 3

    if len(restaurant_ids) >= 2 and "compar" in lower:
        base["intent"] = "compare_restaurants"
        base["restaurant_id"] = restaurant_ids[0].upper()
        base["restaurant_id_b"] = restaurant_ids[1].upper()
    elif "last order" in lower or "order history" in lower or "past order" in lower:
        base["intent"] = "get_order_history"
    elif "cancel" in lower:
        base["intent"] = "cancel_order"
    elif "track" in lower or "status" in lower:
        base["intent"] = "track_order"
    elif "preview" in lower or "checkout" in lower:
        base["intent"] = "preview_order"
    elif "clear" in lower and "cart" in lower:
        base["intent"] = "clear_cart"
    elif "cart" in lower and ("view" in lower or "show" in lower or "my cart" in lower):
        base["intent"] = "view_cart"
    elif dish_ids and ("add" in lower or "order" in lower):
        base["intent"] = "add_to_cart"
        base["dish_id"] = dish_ids[0].upper()
        if qty_match:
            base["quantity"] = max(1, min(int(qty_match.group(1)), 20))
    elif restaurant_ids and "menu" in lower:
        base["intent"] = "get_menu"
        base["restaurant_id"] = restaurant_ids[0].upper()
    elif re.search(r"\b(find|search|suggest|recommend|show|restaurant|food|dinner|lunch|healthy|spicy)\b", lower):
        base["intent"] = "search_restaurants"
        base["query"] = message[:80]

    return base


async def classify_intent(message: str) -> dict:
    llm = get_llm()
    if llm is None:
        return _rule_based_intent(message)

    try:
        response = await llm.ainvoke([
            ("system", SYSTEM_PROMPT),
            ("human", message),
        ])
    except Exception as exc:
        logger.warning("LLM intent classification failed, using fallback: %s", exc)
        return _rule_based_intent(message)

    content = response.content
    if isinstance(content, list):
        content = "".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    content = content.strip().replace("```json", "").replace("```", "").strip()

    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        return _rule_based_intent(message)

    if result.get("intent") not in ALLOWED_INTENTS:
        result["intent"] = "general"

    return result
