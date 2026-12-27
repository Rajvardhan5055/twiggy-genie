

import hashlib
import secrets
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from backend.database import users_collection

router = APIRouter()
security = HTTPBearer()


class UserProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1)
    budget: float = Field(default=500, gt=0)


# Generate a new user and access token
@router.post("/api/eval/token")
def create_eval_token(profile: UserProfile):
    user_id = secrets.token_hex(12)
    access_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(access_token.encode()).hexdigest()

    user_data = {
        "user_id": user_id,
        "profile": profile.model_dump(),
        "token_hash": token_hash,
        "created_at": datetime.now(timezone.utc)
    }

    users_collection.insert_one(user_data)

    return {
        "user_id": user_id,
        "access_token": access_token,
        "token_type": "bearer"
    }


# Verify the user's access token
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    access_token = credentials.credentials

    token_hash = hashlib.sha256(access_token.encode()).hexdigest()

    user = users_collection.find_one({"token_hash": token_hash})

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return user


# Protected endpoint to get logged-in user's profile
@router.get("/api/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return {
        "user_id": current_user["user_id"],
        "profile": current_user["profile"]
    }













