"""User profile management and notification routes."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_db
from app.database import collections as col
from app.models.helpers import calculate_profile_completion, serialize_doc, serialize_docs, utc_now_iso
from app.schemas.auth import ProfileUpdateRequest

router = APIRouter(tags=["Profile"])


@router.get("/profile")
def get_profile(user: Dict[str, Any] = Depends(get_current_user)):
    data = serialize_doc(user) or {}
    data["profile_completion"] = calculate_profile_completion(user)
    return {"success": True, "data": data}


@router.patch("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        data = serialize_doc(user) or {}
        data["profile_completion"] = calculate_profile_completion(user)
        return {"success": True, "message": "No changes submitted.", "data": data}

    # Normalize list fields cleanly
    for list_field in ("technical_skills", "soft_skills", "certifications", "preferred_job_roles", "preferred_locations"):
        if list_field in updates and updates[list_field] is not None:
            updates[list_field] = list(dict.fromkeys(str(x).strip() for x in updates[list_field] if str(x).strip()))

    updates["updated_at"] = utc_now_iso()
    user_id = str(user["_id"])
    db[col.USERS].update_one({"_id": user_id}, {"$set": updates})
    # Invalidate cached user embedding so recommendations reflect updated profile
    db[col.USER_EMBEDDINGS].delete_many({"user_id": user_id})

    fresh = db[col.USERS].find_one({"_id": user_id}) or user
    data = serialize_doc(fresh) or {}
    data["profile_completion"] = calculate_profile_completion(fresh)
    return {"success": True, "message": "Profile updated successfully.", "data": data}


@router.get("/notifications")
def list_notifications(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    docs = list(
        db[col.NOTIFICATIONS]
        .find({"user_id": str(user["_id"])})
        .sort("created_at", -1)
        .limit(30)
    )
    unread = sum(1 for d in docs if not d.get("is_read"))
    return {"success": True, "data": {"items": serialize_docs(docs), "unread_count": unread}}


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    db[col.NOTIFICATIONS].update_one(
        {"_id": notification_id, "user_id": str(user["_id"])},
        {"$set": {"is_read": True}},
    )
    return {"success": True, "message": "Notification marked as read.", "data": {}}


@router.patch("/notifications/read-all")
def mark_all_notifications_read(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    db[col.NOTIFICATIONS].update_many(
        {"user_id": str(user["_id"]), "is_read": False},
        {"$set": {"is_read": True}},
    )
    return {"success": True, "message": "All notifications marked as read.", "data": {}}
