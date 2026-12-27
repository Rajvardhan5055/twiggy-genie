
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0
)

SYSTEM_PROMPT = """
You are the intent classifier for Twiggy Genie,
an AI food ordering assistant.

Identify the customer's intent and extract relevant information.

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
- general

Return ONLY valid JSON in this format:

{
  "intent": "search_restaurants",
  "restaurant_id": null,
  "dish_id": null,
  "quantity": 1,
  "order_id": null,
  "city": null,
  "diet": null,
  "max_budget": null,
  "min_spice_level": null,
  "message": "short explanation"
}

Extraction rules:

1. Extract IDs only when explicitly provided.
2. Extract quantity when mentioned; otherwise use 1.
3. Never invent restaurant, dish or order IDs.
4. Extract city only when explicitly mentioned.
5. Extract diet only when explicitly requested:
   veg, jain, eggetarian or nonveg.
6. Extract max_budget when the customer mentions a spending limit.
7. Extract min_spice_level:
   - mild: 1
   - medium: 2
   - spicy: 3
   - very spicy: 4
   - extremely spicy: 5
8. If no filter is mentioned, use null.
9. Never invent preferences.
10. Never decide that an order is confirmed.
11. Never execute an action. Only classify the request.
12. General questions should use general intent.
"""


async def classify_intent(message: str) -> dict:
    response = await llm.ainvoke([
        ("system", SYSTEM_PROMPT),
        ("human", message)
    ])

    content = response.content

    if isinstance(content, list):
        content = "".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    content = content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        return {
            "intent": "general",
            "message": "I couldn't understand that request."
        }

    allowed_intents = {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "clear_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
        "general"
    }

    if result.get("intent") not in allowed_intents:
        result["intent"] = "general"

    return result
