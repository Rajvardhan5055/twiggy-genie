
import hashlib
import hmac
import secrets
import re

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from backend.database import users_collection

router = APIRouter()
security = HTTPBearer()

class UserProfile(BaseModel):
    diet: Literal["veg", "vegan", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1)
    budget: float = Field(default=500, gt=0)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    profile: UserProfile


class LoginRequest(BaseModel):
    email: str
    password: str


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt, 310000
    )
    return salt.hex() + "$" + hashed.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, hash_hex = stored.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)

        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt, 310000
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def generate_token():
    access_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(access_token.encode()).hexdigest()
    return access_token, token_hash


@router.post("/api/auth/register")
def register_user(data: RegisterRequest):
    email = data.email.strip().lower()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=400, detail="Enter a valid email address")

    if users_collection.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="Email already registered. Please log in.")

    access_token, token_hash = generate_token()
    user_id = secrets.token_hex(12)

    user_data = {
        "user_id": user_id,
        "name": data.name.strip(),
        "email": email,
        "password_hash": hash_password(data.password),
        "profile": data.profile.model_dump(),
        "token_hash": token_hash,
        "created_at": datetime.now(timezone.utc)
    }

    users_collection.insert_one(user_data)

    return {
        "user_id": user_id,
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.post("/api/auth/login")
def login_user(data: LoginRequest):
    email = data.email.strip().lower()
    user = users_collection.find_one({"email": email})

    if not user or not verify_password(
        data.password, user.get("password_hash", "")
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    access_token, token_hash = generate_token()

    users_collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"token_hash": token_hash}}
    )

    return {
        "user_id": user["user_id"],
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.post("/api/eval/token")
def create_eval_token(profile: UserProfile):
    user_id = secrets.token_hex(12)
    access_token, token_hash = generate_token()

    users_collection.insert_one({
        "user_id": user_id,
        "profile": profile.model_dump(),
        "token_hash": token_hash,
        "created_at": datetime.now(timezone.utc)
    })

    return {
        "user_id": user_id,
        "access_token": access_token,
        "token_type": "bearer"
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token_hash = hashlib.sha256(
        credentials.credentials.encode()
    ).hexdigest()

    user = users_collection.find_one({"token_hash": token_hash})

    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return user


@router.get("/api/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return {
        "user_id": current_user["user_id"],
        "name": current_user.get("name"),
        "email": current_user.get("email"),
        "profile": current_user["profile"]
    }


@router.put("/api/me/profile")
def update_my_profile(
    profile: UserProfile,
    current_user: dict = Depends(get_current_user)
):
    normalized_profile = profile.model_dump()
    normalized_profile["allergens"] = [
        str(a).strip().lower()
        for a in normalized_profile.get("allergens", [])
        if str(a).strip()
    ]
    normalized_profile["city"] = normalized_profile["city"].strip()

    users_collection.update_one(
        {"user_id": current_user["user_id"]},
        {"$set": {"profile": normalized_profile}}
    )

    return {
        "message": "Profile updated successfully",
        "profile": normalized_profile
    }
