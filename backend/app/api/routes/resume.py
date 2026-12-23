"""Resume upload, parsing, analysis, version management, and comparison routes."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs
from app.schemas.ats import ResumeAnalyzeRequest, ResumeCompareRequest
from app.services.file_service import delete_stored_file
from app.services.resume_service import create_resume_from_upload, run_resume_analysis

router = APIRouter(prefix="/resume", tags=["Resume Intelligence"])


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    version_label: Optional[str] = Form(default=None),
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    content = await file.read()
    result = create_resume_from_upload(
        db=db,
        user_doc=user,
        filename=file.filename or "resume.pdf",
        content=content,
        version_label=version_label,
    )
    return {"success": True, "message": "Resume uploaded and analyzed.", "data": result}


@router.get("")
def list_resumes(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    docs = list(
        db[col.RESUMES]
        .find({"user_id": str(user["_id"])})
        .sort("created_at", -1)
    )
    items = []
    for d in docs:
        item = serialize_doc(d) or {}
        item.pop("raw_text", None)
        item.pop("storage_key", None)
        items.append(item)
    return {"success": True, "data": items}


@router.post("/compare")
def compare_resumes(
    payload: ResumeCompareRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    a_list = list(
        db[col.RESUME_ANALYSES]
        .find({"resume_id": payload.resume_id_a, "user_id": user_id})
        .sort("created_at", -1)
        .limit(1)
    )
    b_list = list(
        db[col.RESUME_ANALYSES]
        .find({"resume_id": payload.resume_id_b, "user_id": user_id})
        .sort("created_at", -1)
        .limit(1)
    )
    if not a_list or not b_list:
        raise NotFoundError("Both resume versions must have completed analyses to compare.")

    a_latest = a_list[0]
    b_latest = b_list[0]

    skills_a = set(a_latest.get("parsed_summary", {}).get("technical_skills", []))
    skills_b = set(b_latest.get("parsed_summary", {}).get("technical_skills", []))

    return {
        "success": True,
        "data": {
            "version_a": serialize_doc(a_latest),
            "version_b": serialize_doc(b_latest),
            "score_delta": round(float(b_latest.get("overall_score", 0)) - float(a_latest.get("overall_score", 0)), 1),
            "skills_added": sorted(skills_b - skills_a),
            "skills_removed": sorted(skills_a - skills_b),
            "common_skills": sorted(skills_a & skills_b),
        },
    }


@router.get("/{resume_id}")
def get_resume(
    resume_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    doc = db[col.RESUMES].find_one({"_id": resume_id, "user_id": user_id})
    if not doc:
        raise NotFoundError("Resume not found.")
    item = serialize_doc(doc) or {}
    item["raw_text_preview"] = (doc.get("raw_text") or "")[:1200]
    item.pop("raw_text", None)
    item.pop("storage_key", None)
    analyses = list(
        db[col.RESUME_ANALYSES]
        .find({"resume_id": resume_id, "user_id": user_id})
        .sort("created_at", -1)
        .limit(10)
    )
    item["analyses"] = serialize_docs(analyses)
    return {"success": True, "data": item}


@router.post("/{resume_id}/analyze")
def analyze_resume(
    resume_id: str,
    payload: ResumeAnalyzeRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    analysis = run_resume_analysis(
        db=db,
        user_doc=user,
        resume_id=resume_id,
        target_role=payload.target_role,
        use_external_llm=payload.use_external_llm,
        external_ai_consent=payload.external_ai_consent,
    )
    return {"success": True, "message": "Resume analysis completed.", "data": analysis}


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    doc = db[col.RESUMES].find_one({"_id": resume_id, "user_id": user_id})
    if not doc:
        raise NotFoundError("Resume not found.")
    delete_stored_file(doc.get("storage_key", ""))
    db[col.RESUMES].delete_one({"_id": resume_id, "user_id": user_id})
    db[col.RESUME_ANALYSES].delete_many({"resume_id": resume_id, "user_id": user_id})
    db[col.USER_EMBEDDINGS].delete_many({"user_id": user_id})
    return {"success": True, "message": "Resume deleted.", "data": {}}
