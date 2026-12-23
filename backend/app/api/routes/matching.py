"""Dedicated semantic matching routes with configurable scoring weights."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query

from app.ai.embeddings import embedding_service
from app.ai.matching_engine import rank_candidates_for_job, rank_jobs_for_user, score_candidate_job_pair
from app.api.deps import get_current_user, get_db, require_admin
from app.core.config import MatchingWeights, get_settings
from app.core.exceptions import NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs
from app.schemas.job import MatchAnalyzeRequest

router = APIRouter(prefix="/matching", tags=["Semantic Matching"])


@router.post("/analyze")
def analyze_match(
    payload: MatchAnalyzeRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    resume: Optional[Dict[str, Any]] = None
    if payload.resume_id:
        resume = db[col.RESUMES].find_one({"_id": payload.resume_id, "user_id": user_id})
        if not resume:
            raise NotFoundError("Selected resume not found.")
    else:
        latest = list(db[col.RESUMES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
        resume = latest[0] if latest else None

    weights = (
        MatchingWeights(**payload.weights.model_dump()).normalized()
        if payload.weights
        else get_settings().matching_weights
    )

    if payload.job_id:
        job = db[col.JOBS].find_one({"_id": payload.job_id})
        if not job:
            raise NotFoundError("Job listing not found.")
        u_vec = embedding_service.get_or_compute_user_embedding(db, user, resume)
        j_vec = embedding_service.get_or_compute_job_embedding(db, job)
        evaluation = score_candidate_job_pair(user, job, u_vec, j_vec, resume, weights)
        return {
            "success": True,
            "data": {
                "job": serialize_doc(job),
                "match": evaluation,
                "embedding_engine": embedding_service.get_backend_info(),
            },
        }

    ranked = rank_jobs_for_user(
        db=db,
        user=user,
        resume=resume,
        weights=weights,
        top_k=payload.top_k,
        persist_matches=True,
    )
    return {
        "success": True,
        "data": {
            "weights": weights.model_dump(),
            "embedding_engine": embedding_service.get_backend_info(),
            "results": ranked,
        },
    }


@router.get("/recommendations")
def get_recommendations(
    top_k: int = Query(default=20, ge=1, le=50),
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    latest = list(db[col.RESUMES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
    resume = latest[0] if latest else None
    ranked = rank_jobs_for_user(db=db, user=user, resume=resume, top_k=top_k, persist_matches=True)
    return {
        "success": True,
        "data": {
            "items": ranked,
            "weights": get_settings().matching_weights.model_dump(),
            "embedding_engine": embedding_service.get_backend_info(),
            "cached_matches_count": len(serialize_docs(list(db[col.JOB_MATCHES].find({"user_id": user_id})))),
        },
    }


@router.post("/rank-candidates")
def rank_candidates(
    payload: MatchAnalyzeRequest,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    if not payload.job_id:
        raise NotFoundError("job_id is required to rank candidates.")
    job = db[col.JOBS].find_one({"_id": payload.job_id})
    if not job:
        raise NotFoundError("Job listing not found.")
    weights = (
        MatchingWeights(**payload.weights.model_dump()).normalized()
        if payload.weights
        else get_settings().matching_weights
    )
    ranked = rank_candidates_for_job(db=db, job=job, weights=weights, top_k=payload.top_k)
    return {
        "success": True,
        "data": {
            "job": serialize_doc(job),
            "weights": weights.model_dump(),
            "embedding_engine": embedding_service.get_backend_info(),
            "candidates": ranked,
        },
    }
