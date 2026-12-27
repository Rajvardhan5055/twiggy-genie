import asyncio
import httpx
from backend.ai_agent.agent import create_twiggy_agent

BASE_URL = "http://127.0.0.1:8000"

async def main():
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

    agent = await create_twiggy_agent(token)
    print("\nAuthenticated. MCP agent ready.")

    prompts = [
        "Find restaurants for me.",
        "Show menu for restaurant R0001.",
        "Add one Mysore Masala Dosa with dish ID D0001 to my cart.",
        "Show my cart.",
        "Preview my order.",
        "Yes, confirm and place my order.",
        "Track my order.",
        "Cancel my order."
    ]

    for i, prompt in enumerate(prompts, 1):
        print(f"\n{'='*15} STEP {i}: {prompt} {'='*15}")
        try:
            result = await agent.ainvoke({
                "messages": [{"role": "user", "content": prompt}]
            })
            for message in result["messages"]:
                if message.type == "ai":
                    print(message.content)
        except Exception as e:
            print("ERROR:", e)
            break

if __name__ == "__main__":
    asyncio.run(main())
