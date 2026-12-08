"""Issue and validate signed JWTs (HS256).

Claims
    sub  user id, as a string
    iat  time the token was issued
    exp  time the token expires
    jti  unique token id, used to revoke the token on logout
"""
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from finance.errors import AuthError

ALGORITHM = "HS256"


def issue_token(user_id: int, secret: str, minutes: int) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(claims, secret, algorithm=ALGORITHM)


def decode_token(token, secret: str) -> dict:
    """Return the claims, or raise AuthError if anything is wrong."""
    if not token or not isinstance(token, str):
        raise AuthError("Please log in.")
    try:
        # Fixing the algorithm here blocks "alg: none" and algorithm-swap attacks.
        return jwt.decode(
            token, secret, algorithms=[ALGORITHM],
            options={"require": ["sub", "iat", "exp", "jti"]},
        )
    except jwt.ExpiredSignatureError:
        raise AuthError("Your session has expired. Please log in again.") from None
    except jwt.InvalidTokenError:
        raise AuthError("Invalid session. Please log in again.") from None
