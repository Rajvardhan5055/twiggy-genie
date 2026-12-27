from collections import OrderedDict
import hashlib
import logging

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from backend.routes.auth import get_current_user
from backend.ai_agent.agent import create_twiggy_agent

router = APIRouter()
logger = logging.getLogger("twiggy.routes.ai")

MAX_CACHED_AGENTS = 200
user_agents: OrderedDict[str, object] = OrderedDict()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


def _agent_cache_key(user_id: str, token: str) -> str:
    token_digest = hashlib.sha256(token.encode()).hexdigest()[:16]
    return f"{user_id}:{token_digest}"


@router.post("/api/ai/chat")
async def chat_with_agent(
    request: ChatRequest,
    authorization: str = Header(...),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    token = authorization.replace("Bearer ", "", 1).strip()
    cache_key = _agent_cache_key(user_id, token)

    try:
        if cache_key not in user_agents:
            user_agents[cache_key] = await create_twiggy_agent(token)
            while len(user_agents) > MAX_CACHED_AGENTS:
                user_agents.popitem(last=False)
        else:
            user_agents.move_to_end(cache_key)

        agent = user_agents[cache_key]

        result = await agent.ainvoke({
            "messages": [
                {"role": "user", "content": request.message}
            ]
        })

        reply = result["messages"][-1].content
        return {
            "reply": reply,
            "tools_used": list(dict.fromkeys(agent.last_tools_used)),
            "pending_confirmation": bool(agent.pending_confirmation_id),
            "last_order_id": agent.last_order_id,
        }

    except Exception:
        logger.exception("AI chat failed for user_id=%s", user_id)
        raise HTTPException(
            status_code=500,
            detail="The AI assistant could not process your request."
        )


@router.post("/api/ai/reset")
def reset_chat_session(
    authorization: str = Header(...),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    token = authorization.replace("Bearer ", "", 1).strip()
    cache_key = _agent_cache_key(user_id, token)

    agent = user_agents.get(cache_key)
    if agent is not None:
        agent.reset()

    return {"message": "Conversation reset successfully"}
