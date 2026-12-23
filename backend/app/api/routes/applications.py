"""Job application tracker CRUD and funnel analytics routes."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs, utc_now_iso
from app.schemas.career import ApplicationCreateRequest, ApplicationUpdateRequest

router = APIRouter(prefix="/applications", tags=["Application Tracker"])

STATUS_ORDER = [
    "Interested",
    "Saved",
    "Applied",
    "Assessment",
    "Interview Scheduled",
    "Selected",
    "Rejected",
]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    now = utc_now_iso()
    doc = {
        "user_id": str(user["_id"]),
        **payload.model_dump(),
        "created_at": now,
        "updated_at": now,
    }
    res = db[col.APPLICATIONS].insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"success": True, "message": "Application added.", "data": serialize_doc(doc)}


@router.get("")
def list_applications(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    query: Dict[str, Any] = {"user_id": user_id}
    if status_filter:
        query["status"] = status_filter
    docs = list(db[col.APPLICATIONS].find(query).sort("updated_at", -1))

    all_apps = list(db[col.APPLICATIONS].find({"user_id": user_id}))
    counts = {s: 0 for s in STATUS_ORDER}
    for app_doc in all_apps:
        st = app_doc.get("status", "Interested")
        counts[st] = counts.get(st, 0) + 1

    return {
        "success": True,
        "data": {
            "items": serialize_docs(docs),
            "status_counts": counts,
            "total": len(all_apps),
        },
    }


@router.patch("/{application_id}")
def update_application(
    application_id: str,
    payload: ApplicationUpdateRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)
    updates["updated_at"] = utc_now_iso()
    user_id = str(user["_id"])
    res = db[col.APPLICATIONS].update_one(
        {"_id": application_id, "user_id": user_id},
        {"$set": updates},
    )
    if res.matched_count == 0:
        raise NotFoundError("Application not found.")
    doc = db[col.APPLICATIONS].find_one({"_id": application_id, "user_id": user_id})
    return {"success": True, "message": "Application updated.", "data": serialize_doc(doc)}


@router.delete("/{application_id}")
def delete_application(
    application_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    res = db[col.APPLICATIONS].delete_one({"_id": application_id, "user_id": str(user["_id"])})
    if res.deleted_count == 0:
        raise NotFoundError("Application not found.")
    return {"success": True, "message": "Application deleted.", "data": {}}
