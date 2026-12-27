import asyncio
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

BASE_URL = "http://127.0.0.1:8000"


async def main():

    # 1. Create a fresh authenticated user
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()
        token = response.json()["access_token"]

    # 2. Connect to the MCP server
    async with streamablehttp_client(
        f"{BASE_URL}/mcp",
        headers={"Authorization": f"Bearer {token}"}
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()
            print("\nMCP connection successful!")

            # 3. List available tools
            tools = await session.list_tools()

            print("\nAvailable MCP Tools:")
            for tool in tools.tools:
                print("-", tool.name)

            # 4. Search restaurants
            result = await session.call_tool(
                "search_restaurants",
                arguments={"limit": 5}
            )
            print("\nRestaurant Search Result:")
            print(result)

            # 5. Get restaurant menu
            menu_result = await session.call_tool(
                "get_menu",
                arguments={"restaurant_id": "R031"}
            )
            print("\nRestaurant Menu Result:")
            print(menu_result)

            # 6. Add dish to cart
            cart_result = await session.call_tool(
                "add_to_cart",
                arguments={
                    "dish_id": "D0001",
                    "quantity": 1
                }
            )
            print("\nAdd to Cart Result:")
            print(cart_result)

            # 7. View cart
            view_result = await session.call_tool(
                "view_cart",
                arguments={}
            )
            print("\nView Cart Result:")
            print(view_result)

            # 8. Preview order
            preview_result = await session.call_tool(
                "preview_order",
                arguments={}
            )
            print("\nPreview Order Result:")
            print(preview_result)

            # 9. Extract confirmation ID
            import json

            preview_data = json.loads(
                preview_result.content[0].text
            )

            confirmation_id = preview_data["confirmation_id"]

            # 10. Place order using the fresh confirmation ID
            place_result = await session.call_tool(
                "place_order",
                arguments={
                    "confirmation_id": confirmation_id,
                    "confirmed": True,
                    "high_value_confirmed": False
                }
            )
            print("\nPlace Order Result:")
            print(place_result)
                       # 11. Extract order ID
            place_data = json.loads(
                place_result.content[0].text
            )

            order_id = place_data["order_id"]

            # 12. Track order
            track_result = await session.call_tool(
                "track_order",
                arguments={
                    "order_id": order_id
                }
            )
            print("\nTrack Order Result:")
            print(track_result)

            # 13. Cancel order
            cancel_result = await session.call_tool(
                "cancel_order",
                arguments={
                    "order_id": order_id
                }
            )
            print("\nCancel Order Result:")
            print(cancel_result)

if __name__ == "__main__":
    asyncio.run(main())
