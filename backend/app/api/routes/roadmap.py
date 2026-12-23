"""Personalized learning roadmap routes."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, status

from app.ai.roadmap_generator import generate_learning_roadmap, recompute_roadmap_progress
from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs, utc_now_iso
from app.schemas.career import RoadmapGenerateRequest, RoadmapProgressUpdateRequest

router = APIRouter(prefix="/roadmap", tags=["Learning Roadmap"])


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_roadmap(
    payload: RoadmapGenerateRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    missing_skills: List[str] = list(payload.missing_skills or [])

    if payload.skill_gap_id and not missing_skills:
        gap = db[col.SKILL_GAPS].find_one({"_id": payload.skill_gap_id, "user_id": user_id})
        if gap:
            missing_skills = [item["skill"] for item in gap.get("learning_priority", [])][: payload.duration_weeks * 2]
    elif not missing_skills:
        # Automatically pull latest gap analysis for this target role if available
        latest_gap = list(
            db[col.SKILL_GAPS]
            .find({"user_id": user_id, "target_role": payload.target_role})
            .sort("created_at", -1)
            .limit(1)
        )
        if latest_gap:
            missing_skills = [item["skill"] for item in latest_gap[0].get("learning_priority", [])][: payload.duration_weeks * 2]

    generated = generate_learning_roadmap(
        target_role=payload.target_role,
        missing_skills=missing_skills or None,
        weekly_hours=payload.weekly_hours,
        duration_weeks=payload.duration_weeks,
        experience_level=payload.experience_level or user.get("user_category", "student"),
    )
    now = utc_now_iso()
    doc = {
        "user_id": user_id,
        "skill_gap_id": payload.skill_gap_id,
        **generated,
        "created_at": now,
        "updated_at": now,
    }
    res = db[col.LEARNING_ROADMAPS].insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"success": True, "message": "Learning roadmap generated.", "data": serialize_doc(doc)}


@router.get("")
def list_roadmaps(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    docs = list(
        db[col.LEARNING_ROADMAPS]
        .find({"user_id": str(user["_id"])})
        .sort("created_at", -1)
        .limit(15)
    )
    return {"success": True, "data": serialize_docs(docs)}


@router.patch("/{roadmap_id}/progress")
def update_roadmap_progress(
    roadmap_id: str,
    payload: RoadmapProgressUpdateRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    roadmap = db[col.LEARNING_ROADMAPS].find_one({"_id": roadmap_id, "user_id": user_id})
    if not roadmap:
        raise NotFoundError("Roadmap not found.")

    found = False
    for milestone in roadmap.get("milestones", []):
        if milestone.get("id") == payload.milestone_id:
            if payload.lesson_id:
                for lesson in milestone.get("lessons", []):
                    if lesson.get("id") == payload.lesson_id:
                        lesson["completed"] = payload.completed
                        found = True
            else:
                for lesson in milestone.get("lessons", []):
                    lesson["completed"] = payload.completed
                milestone["completed"] = payload.completed
                found = True
            break

    if not found:
        raise NotFoundError("Milestone or lesson not found in this roadmap.")

    recompute_roadmap_progress(roadmap)
    roadmap["updated_at"] = utc_now_iso()
    db[col.LEARNING_ROADMAPS].update_one(
        {"_id": roadmap_id, "user_id": user_id},
        {
            "$set": {
                "milestones": roadmap["milestones"],
                "total_lessons": roadmap["total_lessons"],
                "completed_lessons": roadmap["completed_lessons"],
                "progress_percent": roadmap["progress_percent"],
                "updated_at": roadmap["updated_at"],
            }
        },
    )
    return {"success": True, "message": "Roadmap progress updated.", "data": serialize_doc(roadmap)}


@router.delete("/{roadmap_id}")
def delete_roadmap(
    roadmap_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    res = db[col.LEARNING_ROADMAPS].delete_one({"_id": roadmap_id, "user_id": str(user["_id"])})
    if res.deleted_count == 0:
        raise NotFoundError("Roadmap not found.")
    return {"success": True, "message": "Roadmap deleted.", "data": {}}
