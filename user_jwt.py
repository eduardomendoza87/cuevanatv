from datetime import datetime, timedelta, timezone

import jwt

from settings import JWT_SECRET, TOKEN_EXPIRE_MINUTES


def create_token(email: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": email,
            "iat": now,
            "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
        },
        key=JWT_SECRET,
        algorithm="HS256",
    )


def validate_token(token: str) -> dict:
    return jwt.decode(token, key=JWT_SECRET, algorithms=["HS256"])
