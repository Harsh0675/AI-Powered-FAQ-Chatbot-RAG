import secrets
import time
from collections import defaultdict, deque

from fastapi import Depends, Header, HTTPException, Request

from .auth import read_token
from .models import AuditEntry, User

STAFF_ROLES = ("expert", "officer", "admin")


def get_db(request: Request):
    with request.app.state.sessions() as session:
        yield session


def current_user(request: Request, authorization: str = Header(default=""), db=Depends(get_db)) -> User | None:
    if not authorization.startswith("Bearer "):
        return None
    user_id = read_token(authorization[7:], request.app.state.settings.jwt_secret)
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(401, "Your sign-in has expired. Please sign in again.")
    return user


def require_role(*roles):
    """Allow signed-in users with one of these roles (admins always), or the server's ADMIN_TOKEN."""
    def check(request: Request, x_admin_token: str = Header(default=""), user=Depends(current_user)) -> str:
        expected = request.app.state.settings.admin_token
        if x_admin_token:
            if expected and secrets.compare_digest(x_admin_token.encode(), expected.encode()):
                return "admin-token"
            raise HTTPException(401, "Wrong admin token.")
        if user is None:
            raise HTTPException(401, "Please sign in.")
        if user.role != "admin" and user.role not in roles:
            raise HTTPException(403, "Your account can't do this.")
        return user.email
    return check


class RateLimiter:
    def __init__(self):
        self.hits: dict[str, deque] = defaultdict(deque)

    def check(self, key: str, per_minute: int):
        window = self.hits[key]
        current = time.monotonic()
        while window and current - window[0] > 60:
            window.popleft()
        if len(window) >= per_minute:
            raise HTTPException(429, "Too many requests. Please wait a minute.")
        window.append(current)


def limit(request: Request):
    host = request.client.host if request.client else "unknown"
    request.app.state.limiter.check(host, request.app.state.settings.rate_limit_per_minute)


def audit(db, actor: str, action: str, target: str):
    db.add(AuditEntry(actor=actor, action=action, target=target))


def require_row(db, model, key):
    row = db.get(model, key)
    if row is None:
        raise HTTPException(404, "Not found.")
    return row
