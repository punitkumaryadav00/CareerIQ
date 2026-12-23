"""Shared FastAPI dependencies for database access, JWT auth, and RBAC."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import Depends, Header

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.database import collections as col
from app.database.mongo import get_database


def get_db() -> Any:
    return get_database()


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Any = Depends(get_db),
) -> Dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Missing or malformed Authorization header.")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise UnauthorizedError("Empty bearer token.")
    payload = decode_token(token, expected_type="access")
    user_doc = db[col.USERS].find_one({"_id": payload["sub"]})
    if not user_doc:
        raise UnauthorizedError("User account not found.")
    if not user_doc.get("is_active", True):
        raise ForbiddenError("Account has been deactivated.")
    return user_doc


def get_optional_user(
    authorization: Optional[str] = Header(default=None),
    db: Any = Depends(get_db),
) -> Optional[Dict[str, Any]]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    try:
        return get_current_user(authorization=authorization, db=db)
    except Exception:
        return None


def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("role") != "admin":
        raise ForbiddenError("Administrator access required.")
    return user
