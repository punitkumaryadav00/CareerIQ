"""Jobs catalog, personalized recommendations, filtering, and save/unsave routes."""
from __future__ import annotations

import math
import re
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query

from app.ai.embeddings import embedding_service
from app.ai.matching_engine import rank_jobs_for_user, score_candidate_job_pair
from app.api.deps import get_current_user, get_db, get_optional_user
from app.core.exceptions import NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs, utc_now_iso

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _latest_user_resume(db: Any, user_id: str) -> Optional[Dict[str, Any]]:
    docs = list(db[col.RESUMES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
    return docs[0] if docs else None


@router.get("")
def list_jobs(
    q: Optional[str] = Query(default=None),
    role: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    work_mode: Optional[str] = Query(default=None),
    job_type: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    technology: Optional[str] = Query(default=None),
    company: Optional[str] = Query(default=None),
    min_salary: Optional[int] = Query(default=None, ge=0),
    max_experience: Optional[float] = Query(default=None, ge=0),
    remote_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    db: Any = Depends(get_db),
):
    query: Dict[str, Any] = {"is_active": True}
    and_clauses = []

    if q:
        esc = re.escape(q.strip())
        and_clauses.append({
            "$or": [
                {"title": {"$regex": esc, "$options": "i"}},
                {"description": {"$regex": esc, "$options": "i"}},
                {"company_name": {"$regex": esc, "$options": "i"}},
                {"required_skills": {"$regex": esc, "$options": "i"}},
            ]
        })
    if role:
        and_clauses.append({"title": {"$regex": re.escape(role.strip()), "$options": "i"}})
    if location:
        and_clauses.append({"location": {"$regex": re.escape(location.strip()), "$options": "i"}})
    if remote_only:
        query["work_mode"] = "remote"
    elif work_mode:
        query["work_mode"] = work_mode.lower()
    if job_type:
        query["job_type"] = job_type.lower()
    if category:
        query["category"] = {"$regex": re.escape(category.strip()), "$options": "i"}
    if technology:
        esc_tech = re.escape(technology.strip())
        and_clauses.append({
            "$or": [
                {"required_skills": {"$regex": esc_tech, "$options": "i"}},
                {"preferred_skills": {"$regex": esc_tech, "$options": "i"}},
            ]
        })
    if company:
        and_clauses.append({"company_name": {"$regex": re.escape(company.strip()), "$options": "i"}})
    if min_salary is not None:
        and_clauses.append({"salary_max": {"$gte": min_salary}})
    if max_experience is not None:
        and_clauses.append({"min_experience_years": {"$lte": max_experience}})

    if and_clauses:
        query["$and"] = and_clauses

    total = db[col.JOBS].count_documents(query)
    skip = (page - 1) * page_size
    docs = list(db[col.JOBS].find(query).sort("created_at", -1).skip(skip).limit(page_size))
    items = serialize_docs(docs)

    saved_ids = set()
    match_map: Dict[str, Dict[str, Any]] = {}
    if user:
        user_id = str(user["_id"])
        saved_ids = {r["job_id"] for r in db[col.SAVED_JOBS].find({"user_id": user_id})}
        for m in db[col.JOB_MATCHES].find({"user_id": user_id}):
            match_map[m["job_id"]] = serialize_doc(m) or {}

    for item in items:
        item["is_saved"] = item["id"] in saved_ids
        if item["id"] in match_map:
            item["match"] = match_map[item["id"]]

    return {
        "success": True,
        "data": {
            "items": items,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": math.ceil(total / page_size) if total else 0,
            },
        },
    }


@router.get("/recommended")
def recommended_jobs(
    top_k: int = Query(default=20, ge=1, le=50),
    work_mode: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    job_filter: Dict[str, Any] = {}
    if work_mode:
        job_filter["work_mode"] = work_mode.lower()
    if category:
        job_filter["category"] = {"$regex": re.escape(category.strip()), "$options": "i"}

    resume = _latest_user_resume(db, str(user["_id"]))
    ranked = rank_jobs_for_user(
        db=db,
        user=user,
        resume=resume,
        top_k=top_k,
        job_filter=job_filter,
        persist_matches=True,
    )
    return {
        "success": True,
        "data": {
            "items": ranked,
            "embedding_engine": embedding_service.get_backend_info(),
            "used_resume": serialize_doc({"_id": resume["_id"], "filename": resume["filename"], "version_label": resume.get("version_label")}) if resume else None,
        },
    }


@router.get("/saved")
def list_saved_jobs(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    saves = list(db[col.SAVED_JOBS].find({"user_id": user_id}).sort("created_at", -1))
    items = []
    for s in saves:
        job = db[col.JOBS].find_one({"_id": s["job_id"]})
        if job:
            serialized = serialize_doc(job) or {}
            serialized["is_saved"] = True
            serialized["saved_at"] = s.get("created_at")
            items.append(serialized)
    return {"success": True, "data": items}


@router.get("/{job_id}")
def get_job(
    job_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    db: Any = Depends(get_db),
):
    job = db[col.JOBS].find_one({"_id": job_id})
    if not job:
        raise NotFoundError("Job listing not found.")
    data = serialize_doc(job) or {}
    if user:
        user_id = str(user["_id"])
        data["is_saved"] = bool(db[col.SAVED_JOBS].find_one({"user_id": user_id, "job_id": job_id}))
        resume = _latest_user_resume(db, user_id)
        u_vec = embedding_service.get_or_compute_user_embedding(db, user, resume)
        j_vec = embedding_service.get_or_compute_job_embedding(db, job)
        data["match"] = score_candidate_job_pair(user, job, u_vec, j_vec, resume)
    else:
        data["is_saved"] = False
    return {"success": True, "data": data}


@router.post("/{job_id}/save")
def toggle_save_job(
    job_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    job = db[col.JOBS].find_one({"_id": job_id})
    if not job:
        raise NotFoundError("Job listing not found.")
    user_id = str(user["_id"])
    existing = db[col.SAVED_JOBS].find_one({"user_id": user_id, "job_id": job_id})
    if existing:
        db[col.SAVED_JOBS].delete_one({"_id": existing["_id"]})
        return {"success": True, "message": "Job removed from saved list.", "data": {"is_saved": False}}
    now = utc_now_iso()
    db[col.SAVED_JOBS].insert_one({"user_id": user_id, "job_id": job_id, "created_at": now})
    return {"success": True, "message": "Job saved.", "data": {"is_saved": True}}
