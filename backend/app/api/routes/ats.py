"""ATS compatibility scoring and history routes."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.ai.ats_engine import analyze_ats_compatibility
from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundError, ValidationAppError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs, utc_now_iso
from app.schemas.ats import AtsAnalyzeRequest

router = APIRouter(prefix="/ats", tags=["ATS Compatibility"])


@router.post("/analyze")
def analyze_ats(
    payload: AtsAnalyzeRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    resume_text = payload.resume_text or ""
    parsed_resume = None
    resume_label = "Pasted Resume"

    if payload.resume_id:
        res_doc = db[col.RESUMES].find_one({"_id": payload.resume_id, "user_id": user_id})
        if not res_doc:
            raise NotFoundError("Selected resume not found.")
        resume_text = res_doc.get("raw_text", "")
        parsed_resume = res_doc.get("parsed_data")
        resume_label = res_doc.get("filename", "Uploaded Resume")

    if not resume_text or len(resume_text.strip()) < 30:
        raise ValidationAppError("Provide either an uploaded resume_id or at least 30 characters of resume text.")

    result = analyze_ats_compatibility(
        resume_text=resume_text,
        job_description=payload.job_description,
        target_role=payload.target_role,
        parsed_resume=parsed_resume,
    )
    doc = {
        "user_id": user_id,
        "resume_id": payload.resume_id,
        "resume_label": resume_label,
        "job_id": payload.job_id,
        "job_description_preview": payload.job_description[:400],
        **result,
        "created_at": utc_now_iso(),
    }
    res = db[col.ATS_ANALYSES].insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"success": True, "message": "ATS compatibility analysis completed.", "data": serialize_doc(doc)}


@router.get("/history")
def ats_history(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    docs = list(
        db[col.ATS_ANALYSES]
        .find({"user_id": str(user["_id"])})
        .sort("created_at", -1)
        .limit(25)
    )
    return {"success": True, "data": serialize_docs(docs)}
