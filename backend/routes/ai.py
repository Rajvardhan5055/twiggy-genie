import traceback

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from backend.routes.auth import get_current_user
from backend.ai_agent.agent import create_twiggy_agent

router = APIRouter()
user_agents = {}


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


@router.post("/api/ai/chat")
async def chat_with_agent(
    request: ChatRequest,
    authorization: str = Header(...),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    token = authorization.replace("Bearer ", "", 1)

    try:
        if user_id not in user_agents:
            user_agents[user_id] = await create_twiggy_agent(token)

        agent = user_agents[user_id]

        result = await agent.ainvoke({
            "messages": [
                {"role": "user", "content": request.message}
            ]
        })

        reply = result["messages"][-1].content
        return {"reply": reply}

    except Exception:
        print("AI CHAT FULL TRACEBACK:")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="The AI assistant could not process your request."
        )
