"""Notification and admin audit logging services."""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.database import collections as col
from app.models.helpers import utc_now_iso


def notify_user(db: Any, user_id: str, title: str, message: str, notif_type: str = "info") -> None:
    db[col.NOTIFICATIONS].insert_one({
        "user_id": user_id,
        "title": title,
        "message": message,
        "type": notif_type,
        "is_read": False,
        "created_at": utc_now_iso(),
    })


def log_admin_action(
    db: Any, admin_id: str, admin_email: str, action: str, target_type: str, target_id: Optional[str] = None, details: Optional[Dict[str, Any]] = None
) -> None:
    db[col.ADMIN_LOGS].insert_one({
        "admin_id": admin_id,
        "admin_email": admin_email,
        "action": action,
        "target_type": target_type,
        "target_id": target_id,
        "details": details or {},
        "created_at": utc_now_iso(),
    })
