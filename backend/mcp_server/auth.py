import hashlib

from backend.database import users_collection
from mcp.server.auth.provider import AccessToken, TokenVerifier


class TwiggyTokenVerifier(TokenVerifier):

    async def verify_token(self, token: str) -> AccessToken | None:

        token_hash = hashlib.sha256(token.encode()).hexdigest()

        user = users_collection.find_one({
            "token_hash": token_hash
        })

        if not user:
            return None

        return AccessToken(
            token=token,
            client_id=user["user_id"],
            subject=user["user_id"],
            scopes=["user"]
        )
