
import re
import json
import os
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import AIMessage

from backend.ai_agent.intent_classifier import classify_intent


class TwiggyAgent:

    def __init__(self, tools):
        self.tools = {tool.name: tool for tool in tools}

        self.pending_confirmation_id = None
        self.high_value_confirmation_required = False
        self.awaiting_high_value_confirmation = False
        self.last_order_id = None

    # Convert MCP results into Python dictionaries.
    def extract_data(self, result):

        if isinstance(result, dict):
            return result

        if isinstance(result, list):
            for item in result:

                if isinstance(item, dict) and item.get("type") == "text":
                    try:
                        return json.loads(item["text"])
                    except json.JSONDecodeError:
                        return {"message": item["text"]}

                if hasattr(item, "text"):
                    try:
                        return json.loads(item.text)
                    except json.JSONDecodeError:
                        return {"message": item.text}

        return {"message": str(result)}

    # Detect explicit order confirmation.
    def is_confirmation(self, message):
        return bool(
            re.search(
                r"\b(yes|confirm|confirmed|approved|proceed|go ahead)\b",
                message,
                re.I
            )
        )

    # Format tool results into readable responses.
    def format_response(self, tool_name, data):

        # Restaurant search response.
        if tool_name == "search_restaurants":

            restaurants = data.get("restaurants", [])

            if not restaurants:
                return "Sorry, I couldn't find any restaurants matching your preferences."

            response = [
                f"I found {len(restaurants)} restaurants matching your preferences:\n"
            ]

            for index, restaurant in enumerate(restaurants, start=1):

                response.append(
                    f"\n{index}. {restaurant.get('name', 'Unknown Restaurant')}"
                )

                response.append(
                    f"   Cuisine: {restaurant.get('cuisine', 'Not available')}"
                )

                response.append(
                    f"   Rating: {restaurant.get('rating', 'Not available')}"
                )

                dishes = restaurant.get("dishes", [])

                if dishes:
                    response.append("   Available dishes:")

                    for dish in dishes[:5]:
                        response.append(
                            f"   - {dish.get('name', 'Unknown dish')} "
                            f"(₹{dish.get('price', 0)}, "
                            f"ID: {dish.get('dish_id', 'N/A')})"
                        )

            return "\n".join(response)

        # View cart response.
        if tool_name == "view_cart":

            items = data.get("items", [])

            if not items:
                return (
                    "Your cart is currently empty. "
                    "Would you like me to help you find something to order?"
                )

            response = ["Here is your current cart:\n"]

            for index, item in enumerate(items, start=1):

                name = item.get(
                    "name",
                    item.get("dish_name", item.get("dish_id", "Dish"))
                )

                quantity = item.get("quantity", 0)
                price = item.get("price", 0)

                response.append(
                    f"{index}. {name}"
                )

                response.append(
                    f"   Quantity: {quantity}"
                )

                response.append(
                    f"   Price: ₹{price}"
                )

            response.append(
                f"\nTotal: ₹{data.get('total', 0)}"
            )

            return "\n".join(response)

        # Clear cart response.
        if tool_name == "clear_cart":
            return data.get(
                "message",
                "Your cart has been cleared successfully."
            )

        # Add to cart response.
        if tool_name == "add_to_cart":

            if data.get("error"):
                return f"Sorry, {data['error']}."

            return data.get(
                "message",
                "Your item has been added to the cart."
            )

        # Menu response.
        if tool_name == "get_menu":

            dishes = data.get("dishes", [])

            if not dishes:
                return json.dumps(
                    data,
                    indent=2,
                    ensure_ascii=False,
                    default=str
                )

            response = ["Here is the restaurant menu:\n"]

            for dish in dishes[:30]:
                response.append(
                    f"- {dish.get('name', 'Dish')} "
                    f"(₹{dish.get('price', 0)}, "
                    f"ID: {dish.get('id', dish.get('dish_id', 'N/A'))})"
                )

            return "\n".join(response)

        # Order preview response.
        if tool_name == "preview_order":

            response = data.get("message", "Your order preview is ready.")

            confirmation_id = data.get("confirmation_id")

            if confirmation_id:
                response += (
                    "\n\nPlease confirm if you want me to place this order."
                )

            return response

        # Place order response.
        if tool_name == "place_order":

            message = data.get(
                "message",
                "Your order request has been processed."
            )

            order_id = data.get("order_id")

            if order_id:
                message += f"\nYour order ID is: {order_id}"

            return message

        # Track order response.
        if tool_name == "track_order":

            return data.get(
                "message",
                json.dumps(data, indent=2, ensure_ascii=False, default=str)
            )

        # Cancel order response.
        if tool_name == "cancel_order":

            return data.get(
                "message",
                json.dumps(data, indent=2, ensure_ascii=False, default=str)
            )

        # Fallback for other tools.
        return json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            default=str
        )

    async def ainvoke(self, input_data):

        message = input_data["messages"][-1]["content"]

        # Step 1: Understand user intent using Groq.
        intent_data = await classify_intent(message)

        tool_name = intent_data.get("intent", "general")

        # Step 2: Handle pending order confirmations.
        if self.awaiting_high_value_confirmation:
            tool_name = "place_order"

        elif (
            self.pending_confirmation_id
            and self.is_confirmation(message)
        ):
            tool_name = "place_order"

        if tool_name == "general":
            return {
                "messages": [
                    AIMessage(
                        content=(
                            "I can help you find restaurants, explore menus, "
                            "manage your cart, and place or track orders. "
                            "What would you like to do?"
                        )
                    )
                ]
            }

        # Step 3: Check MCP tool availability.
        if tool_name not in self.tools:
            return {
                "messages": [
                    AIMessage(
                        content=f"The requested action is unavailable: {tool_name}"
                    )
                ]
            }

        args = {}

        # Step 4: Prepare MCP tool arguments.

        if tool_name == "search_restaurants":

            args = {"limit": 10}

            optional_filters = {
                "city": intent_data.get("city"),
                "diet": intent_data.get("diet"),
                "max_budget": intent_data.get("max_budget"),
                "min_spice_level": intent_data.get("min_spice_level")
            }

            args.update({
                key: value
                for key, value in optional_filters.items()
                if value is not None
            })

        elif tool_name == "get_menu":

            restaurant_id = intent_data.get("restaurant_id")

            if not restaurant_id:
                return {
                    "messages": [
                        AIMessage(
                            content="Please provide a restaurant ID, such as R001."
                        )
                    ]
                }

            args = {
                "restaurant_id": restaurant_id.upper()
            }

        elif tool_name == "add_to_cart":

            dish_id = intent_data.get("dish_id")

            if not dish_id:
                return {
                    "messages": [
                        AIMessage(
                            content="Please provide a dish ID, such as D0001."
                        )
                    ]
                }

            args = {
                "dish_id": dish_id.upper(),
                "quantity": max(
                    1,
                    min(int(intent_data.get("quantity", 1)), 50)
                )
            }

        elif tool_name in [
            "view_cart",
            "clear_cart",
            "preview_order"
        ]:

            args = {}

        elif tool_name == "place_order":

            if not self.pending_confirmation_id:
                return {
                    "messages": [
                        AIMessage(
                            content="Please preview your order before placing it."
                        )
                    ]
                }

            if not self.is_confirmation(message):
                return {
                    "messages": [
                        AIMessage(
                            content="Please explicitly confirm your order before I place it."
                        )
                    ]
                }

            if self.high_value_confirmation_required:

                if not self.awaiting_high_value_confirmation:
                    self.awaiting_high_value_confirmation = True

                    return {
                        "messages": [
                            AIMessage(
                                content=(
                                    "Your order exceeds ₹2,000. "
                                    "Please confirm once more to proceed."
                                )
                            )
                        ]
                    }

                args = {
                    "confirmation_id": self.pending_confirmation_id,
                    "confirmed": True,
                    "high_value_confirmed": True
                }

            else:

                args = {
                    "confirmation_id": self.pending_confirmation_id,
                    "confirmed": True,
                    "high_value_confirmed": False
                }

        elif tool_name in ["track_order", "cancel_order"]:

            order_id = (
                intent_data.get("order_id")
                or self.last_order_id
            )

            if not order_id:
                return {
                    "messages": [
                        AIMessage(
                            content="Please provide your order ID."
                        )
                    ]
                }

            args = {
                "order_id": order_id
            }

        # Step 5: Execute authenticated MCP tool.
        result = await self.tools[tool_name].ainvoke(args)

        data = self.extract_data(result)

        # Step 6: Update agent state.

        if tool_name == "preview_order":

            self.pending_confirmation_id = data.get("confirmation_id")

            self.high_value_confirmation_required = data.get(
                "requires_extra_confirmation", False
            )

            self.awaiting_high_value_confirmation = False

        elif tool_name == "place_order" and data.get("order_id"):

            self.last_order_id = data.get("order_id")

            self.pending_confirmation_id = None
            self.high_value_confirmation_required = False
            self.awaiting_high_value_confirmation = False

        elif (
            tool_name == "cancel_order"
            and data.get("status") == "CANCELLED"
        ):

            self.last_order_id = None

        # Step 7: Format and return response.
        formatted = self.format_response(tool_name, data)

        return {
            "messages": [
                AIMessage(content=formatted[:5000])
            ]
        }


# Create authenticated MCP client.
async def create_twiggy_agent(access_token: str):

    default_port = os.getenv("PORT", "8000")
    mcp_url = os.getenv(
        "MCP_SERVER_URL",
        f"http://127.0.0.1:{default_port}/mcp"
    )

    client = MultiServerMCPClient({
        "twiggy": {
            "transport": "streamable_http",
            "url": mcp_url,
            "headers": {
                "Authorization": f"Bearer {access_token}"
            }
        }
    })

    tools = await client.get_tools()

    print("Loaded MCP tools:")

    for tool in tools:
        print("-", tool.name)

    return TwiggyAgent(tools)
