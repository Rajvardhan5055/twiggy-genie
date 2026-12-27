import re
import json

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import AIMessage


class TwiggyAgent:

    def __init__(self, tools):
        self.tools = {tool.name: tool for tool in tools}
        self.pending_confirmation_id = None
        self.high_value_confirmation_required = False
        self.awaiting_high_value_confirmation = False
        self.last_order_id = None

    def select_tool(self, message):
        msg = message.lower()

        if self.awaiting_high_value_confirmation:
            return "place_order"

        if "cancel" in msg:
            return "cancel_order"

        if any(x in msg for x in ["track", "order status", "where is my order"]):
            return "track_order"

        if any(x in msg for x in ["place order", "place my order", "confirm order", "confirm my order"]):
            return "place_order"

        if any(x in msg for x in ["preview", "checkout", "order summary"]):
            return "preview_order"

        # Add-to-cart must come before view-cart
        if "add" in msg and "cart" in msg:
            return "add_to_cart"

        if any(x in msg for x in ["show my cart", "view cart", "my cart"]):
            return "view_cart"

        if "menu" in msg:
            return "get_menu"

        if any(x in msg for x in ["restaurant", "find food", "search"]):
            return "search_restaurants"

        return None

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

    async def ainvoke(self, input_data):
        message = input_data["messages"][-1]["content"]
        tool_name = self.select_tool(message)

        if not tool_name:
            return {"messages": [AIMessage(content="How can I help you with food ordering?")]}

        if tool_name not in self.tools:
            return {"messages": [AIMessage(content=f"Tool {tool_name} is unavailable.")]}

        args = {}

        if tool_name == "add_to_cart":
            dish = re.search(r"\bD\d+\b", message, re.I)
            quantity = re.search(r"\b(\d+)\b", message)

            if not dish:
                return {"messages": [AIMessage(content="Please provide a dish ID.")]}

            args = {
                "dish_id": dish.group().upper(),
                "quantity": int(quantity.group()) if quantity else 1
            }

        elif tool_name == "get_menu":
            restaurant = re.search(r"\bR\d+\b", message, re.I)

            if not restaurant:
                return {"messages": [AIMessage(content="Please provide a restaurant ID.")]}

            args = {"restaurant_id": restaurant.group().upper()}

        elif tool_name == "search_restaurants":
            args = {"limit": 10}

        elif tool_name == "place_order":
            if not self.pending_confirmation_id:
                return {"messages": [AIMessage(content="Please preview your order first.")]}

            if not re.search(r"\b(yes|confirm|approved)\b", message, re.I):
                return {"messages": [AIMessage(content="Please explicitly confirm your order.")]}

            if self.high_value_confirmation_required:
                if not self.awaiting_high_value_confirmation:
                    self.awaiting_high_value_confirmation = True
                    return {"messages": [AIMessage(content="Your order exceeds ₹2,000. Please confirm once more to proceed.")]}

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
            if not self.last_order_id:
                order = re.search(r"\b[a-f0-9]{16,32}\b", message, re.I)

                if not order:
                    return {"messages": [AIMessage(content="Please provide your order ID.")]}

                self.last_order_id = order.group()

            args = {"order_id": self.last_order_id}

        result = await self.tools[tool_name].ainvoke(args)
        data = self.extract_data(result)

        if tool_name == "preview_order":
            self.pending_confirmation_id = data.get("confirmation_id")
            self.high_value_confirmation_required = data.get("requires_extra_confirmation", False)

        elif tool_name == "place_order" and data.get("order_id"):
            self.last_order_id = data.get("order_id")
            self.pending_confirmation_id = None
            self.high_value_confirmation_required = False
            self.awaiting_high_value_confirmation = False

        elif tool_name == "cancel_order" and data.get("status") == "CANCELLED":
            self.last_order_id = None

        formatted = json.dumps(data, indent=2, ensure_ascii=False, default=str)

        return {"messages": [AIMessage(content=formatted[:5000])]}


async def create_twiggy_agent(access_token: str):
    client = MultiServerMCPClient({
        "twiggy": {
            "transport": "streamable_http",
            "url": "http://127.0.0.1:8000/mcp",
            "headers": {"Authorization": f"Bearer {access_token}"}
        }
    })

    tools = await client.get_tools()

    print("Loaded MCP tools:")
    for tool in tools:
        print("-", tool.name)

    return TwiggyAgent(tools)
