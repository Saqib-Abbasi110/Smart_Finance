"""Authorization layer: turns a token into a user id and checks ownership."""
from finance.auth.tokens import decode_token
from finance.errors import AuthError, NotFoundError
from finance.repositories import users


class Guard:
    def __init__(self, db, secret: str):
        self.db = db
        self.secret = secret

    def user_id(self, token) -> int:
        """Every service method calls this first. It is the only source of user ids."""
        claims = decode_token(token, self.secret)
        with self.db.session() as conn:
            if users.is_revoked(conn, claims["jti"]):
                raise AuthError("You have logged out. Please log in again.")
            try:
                user = users.get(conn, int(claims["sub"]))
            except ValueError:
                user = None
        if user is None:
            raise AuthError("Invalid session. Please log in again.")
        return user["id"]


def owned(row, name: str):
    """Repositories filter by user_id, so None means missing or not yours."""
    if row is None:
        raise NotFoundError(f"{name} not found.")
    return row
