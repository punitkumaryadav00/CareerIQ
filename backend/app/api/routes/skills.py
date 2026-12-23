"""Skill gap analyzer routes."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.ai.skill_gap_engine import analyze_skill_gaps
from app.ai.skills_taxonomy import list_supported_roles
from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs, utc_now_iso
from app.schemas.career import SkillGapRequest

router = APIRouter(prefix="/skills", tags=["Skill Gap Analysis"])


@router.get("/roles")
def get_supported_roles():
    return {"success": True, "data": list_supported_roles()}


@router.post("/gap-analysis")
def run_skill_gap_analysis(
    payload: SkillGapRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    combined_skills: List[str] = list(user.get("technical_skills", []) or [])
    combined_skills.extend(payload.additional_skills)

    if payload.resume_id:
        resume = db[col.RESUMES].find_one({"_id": payload.resume_id, "user_id": user_id})
        if not resume:
            raise NotFoundError("Selected resume not found.")
        combined_skills.extend(resume.get("parsed_data", {}).get("technical_skills", []))
    else:
        latest = list(db[col.RESUMES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
        if latest:
            combined_skills.extend(latest[0].get("parsed_data", {}).get("technical_skills", []))

    result = analyze_skill_gaps(
        target_role=payload.target_role,
        user_skills=combined_skills,
        proficiencies=payload.skill_proficiencies,
    )
    doc = {
        "user_id": user_id,
        "resume_id": payload.resume_id,
        "user_skills_snapshot": sorted(set(combined_skills)),
        **result,
        "created_at": utc_now_iso(),
    }
    res = db[col.SKILL_GAPS].insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"success": True, "message": "Skill gap analysis completed.", "data": serialize_doc(doc)}


@router.get("/history")
def get_skill_gap_history(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    docs = list(
        db[col.SKILL_GAPS]
        .find({"user_id": str(user["_id"])})
        .sort("created_at", -1)
        .limit(20)
    )
    return {"success": True, "data": serialize_docs(docs)}
