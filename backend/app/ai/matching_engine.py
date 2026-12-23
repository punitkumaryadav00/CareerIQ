"""Reusable weighted semantic job matching engine with cached embeddings and explanations."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

from app.ai.embeddings import cosine_similarity, embedding_service
from app.ai.skills_taxonomy import normalize_skill
from app.core.config import MatchingWeights, get_settings
from app.database import collections as col
from app.models.helpers import serialize_doc, utc_now_iso


def _education_rank(text: str) -> int:
    low = (text or "").lower()
    if re.search(r"ph\.?d|doctorate", low):
        return 4
    if re.search(r"master|m\.?s\.?\b|m\.?tech|mba|m\.?sc", low):
        return 3
    if re.search(r"bachelor|b\.?s\.?\b|b\.?tech|b\.?e\.?\b|b\.?sc|bca", low):
        return 2
    if re.search(r"associate|diploma", low):
        return 1
    return 0


def _candidate_skills(user: Dict[str, Any], resume: Optional[Dict[str, Any]]) -> Set[str]:
    skills: Set[str] = set()
    for s in user.get("technical_skills", []) or []:
        norm = normalize_skill(str(s))
        if norm:
            skills.add(norm)
    if resume:
        for s in resume.get("parsed_data", {}).get("technical_skills", []) or []:
            norm = normalize_skill(str(s))
            if norm:
                skills.add(norm)
    return skills


def _candidate_years(user: Dict[str, Any], resume: Optional[Dict[str, Any]]) -> float:
    years = float(user.get("years_of_experience") or 0.0)
    if resume:
        parsed_years = float(resume.get("parsed_data", {}).get("experience", {}).get("estimated_years") or 0.0)
        years = max(years, parsed_years)
    return years


def _title_similarity(preferred_roles: List[str], resume_titles: List[str], job_title: str) -> float:
    job_tokens = set(re.findall(r"[a-z]+", (job_title or "").lower()))
    if not job_tokens:
        return 0.5
    candidates = preferred_roles + resume_titles
    if not candidates:
        return 0.5
    best = 0.0
    for c in candidates:
        tokens = set(re.findall(r"[a-z]+", str(c).lower()))
        if not tokens:
            continue
        overlap = len(job_tokens & tokens) / len(job_tokens | tokens)
        best = max(best, overlap)
    return min(1.0, best)


def score_candidate_job_pair(
    user: Dict[str, Any],
    job: Dict[str, Any],
    user_vector: List[float],
    job_vector: List[float],
    resume: Optional[Dict[str, Any]] = None,
    weights: Optional[MatchingWeights] = None,
) -> Dict[str, Any]:
    """Compute a transparent, explainable match score (0–100) for a candidate and job."""
    w = (weights or get_settings().matching_weights).normalized()

    # 1. Semantic similarity (cosine similarity rescaled cleanly from [0..1])
    raw_cos = cosine_similarity(user_vector, job_vector)
    semantic_ratio = max(0.0, min(1.0, (raw_cos + 0.05) / 0.85 if raw_cos > 0 else 0.0))

    # 2. Skills overlap
    cand_skills = _candidate_skills(user, resume)
    req_skills = [normalize_skill(s) for s in job.get("required_skills", []) if s]
    pref_skills = [normalize_skill(s) for s in job.get("preferred_skills", []) if s]
    req_set = set(req_skills)
    pref_set = set(pref_skills)
    matched_req = sorted(cand_skills & req_set)
    matched_pref = sorted(cand_skills & pref_set)
    missing_req = sorted(req_set - cand_skills)
    if req_set:
        req_cov = len(matched_req) / len(req_set)
        pref_cov = (len(matched_pref) / len(pref_set)) if pref_set else req_cov
        skills_ratio = min(1.0, 0.80 * req_cov + 0.20 * pref_cov)
    else:
        skills_ratio = 0.55

    # 3. Experience relevance
    cand_yrs = _candidate_years(user, resume)
    min_yrs = float(job.get("min_experience_years") or 0.0)
    max_yrs = job.get("max_experience_years")
    if min_yrs <= 0:
        exp_ratio = 1.0 if cand_yrs <= 4 else 0.85
    elif cand_yrs >= min_yrs:
        if max_yrs and cand_yrs > float(max_yrs) + 4:
            exp_ratio = 0.85
        else:
            exp_ratio = 1.0
    else:
        exp_ratio = max(0.25, cand_yrs / min_yrs)

    # 4. Education relevance
    edu_text_user = f"{user.get('degree', '')} {user.get('education', '')}"
    if resume:
        edu_text_user += " " + " ".join(resume.get("parsed_data", {}).get("education", {}).get("degrees", []))
    req_edu_rank = _education_rank(job.get("education_requirement", ""))
    cand_edu_rank = _education_rank(edu_text_user)
    if req_edu_rank == 0:
        edu_ratio = 1.0
    elif cand_edu_rank >= req_edu_rank:
        edu_ratio = 1.0
    elif cand_edu_rank > 0:
        edu_ratio = 0.65
    else:
        edu_ratio = 0.45

    # 5. Preferences (work mode, location, salary, title alignment)
    pref_components: List[float] = []
    work_pref = (user.get("work_mode_preference") or "any").lower()
    job_mode = (job.get("work_mode") or "remote").lower()
    if work_pref == "any" or work_pref == job_mode:
        pref_components.append(1.0)
    elif job_mode == "remote":
        pref_components.append(0.85)
    else:
        pref_components.append(0.45)

    pref_locs = [l.lower() for l in (user.get("preferred_locations") or [])]
    job_loc = (job.get("location") or "").lower()
    if not pref_locs or "remote" in job_loc or job_mode == "remote":
        pref_components.append(1.0)
    elif any(pl in job_loc or job_loc in pl for pl in pref_locs):
        pref_components.append(1.0)
    else:
        pref_components.append(0.4)

    expected_sal = user.get("expected_salary")
    sal_max = job.get("salary_max")
    if expected_sal and sal_max:
        pref_components.append(1.0 if sal_max >= expected_sal else max(0.35, sal_max / expected_sal))
    else:
        pref_components.append(0.75)

    resume_titles = resume.get("parsed_data", {}).get("job_titles", []) if resume else []
    title_sim = _title_similarity(user.get("preferred_job_roles") or [], resume_titles, job.get("title", ""))
    pref_components.append(title_sim)
    prefs_ratio = sum(pref_components) / len(pref_components)

    final_score = round(
        (
            w.semantic * semantic_ratio
            + w.skills * skills_ratio
            + w.experience * exp_ratio
            + w.education * edu_ratio
            + w.preferences * prefs_ratio
        )
        * 100,
        1,
    )

    # Human-readable match explanation
    reasons: List[str] = []
    if matched_req:
        reasons.append(f"Matches {len(matched_req)}/{len(req_set)} required skills ({', '.join(matched_req[:5])})")
    if matched_pref:
        reasons.append(f"Bonus overlap with preferred skills: {', '.join(matched_pref[:3])}")
    if semantic_ratio >= 0.55:
        reasons.append("Strong semantic alignment between your background and role description")
    if min_yrs == 0 or cand_yrs >= min_yrs:
        reasons.append(f"Meets experience level ({cand_yrs:.1f} yrs vs {min_yrs:.0f}+ yrs required)")
    if work_pref == job_mode or work_pref == "any":
        reasons.append(f"Fits your {job_mode} work-mode preference")

    missing_qualifications: List[str] = []
    if missing_req:
        missing_qualifications.append(f"Missing required skills: {', '.join(missing_req[:6])}")
    if min_yrs > cand_yrs:
        missing_qualifications.append(f"Experience gap: role asks for {min_yrs:.0f}+ yrs ({cand_yrs:.1f} yrs listed)")
    if req_edu_rank > cand_edu_rank and req_edu_rank > 0:
        missing_qualifications.append(f"Education note: {job.get('education_requirement')}")

    return {
        "match_score": final_score,
        "cosine_similarity": round(raw_cos, 4),
        "weights": w.model_dump(),
        "sub_scores": {
            "semantic": round(semantic_ratio * 100, 1),
            "skills": round(skills_ratio * 100, 1),
            "experience": round(exp_ratio * 100, 1),
            "education": round(edu_ratio * 100, 1),
            "preferences": round(prefs_ratio * 100, 1),
        },
        "matched_skills": matched_req + [s for s in matched_pref if s not in matched_req],
        "missing_skills": missing_req,
        "reasons": reasons or ["Aligned based on general profile and semantic text similarity."],
        "missing_qualifications": missing_qualifications,
    }


def rank_jobs_for_user(
    db: Any,
    user: Dict[str, Any],
    resume: Optional[Dict[str, Any]] = None,
    weights: Optional[MatchingWeights] = None,
    top_k: int = 20,
    job_filter: Optional[Dict[str, Any]] = None,
    persist_matches: bool = True,
) -> List[Dict[str, Any]]:
    """Rank active jobs for a user using cached embeddings and configurable weights."""
    query: Dict[str, Any] = {"is_active": True}
    if job_filter:
        query.update(job_filter)

    jobs = list(db[col.JOBS].find(query))
    if not jobs:
        return []

    user_id = str(user.get("_id") or user.get("id"))
    user_vec = embedding_service.get_or_compute_user_embedding(db, user, resume)
    backend_info = embedding_service.get_backend_info()
    now = utc_now_iso()

    saved_ids = {
        row["job_id"] for row in db[col.SAVED_JOBS].find({"user_id": user_id})
    }

    ranked: List[Dict[str, Any]] = []
    for job in jobs:
        job_id = str(job["_id"])
        job_vec = embedding_service.get_or_compute_job_embedding(db, job)
        evaluation = score_candidate_job_pair(user, job, user_vec, job_vec, resume, weights)

        if persist_matches:
            db[col.JOB_MATCHES].update_one(
                {"user_id": user_id, "job_id": job_id},
                {
                    "$set": {
                        "user_id": user_id,
                        "job_id": job_id,
                        "match_score": evaluation["match_score"],
                        "cosine_similarity": evaluation["cosine_similarity"],
                        "sub_scores": evaluation["sub_scores"],
                        "weights": evaluation["weights"],
                        "matched_skills": evaluation["matched_skills"],
                        "missing_skills": evaluation["missing_skills"],
                        "reasons": evaluation["reasons"],
                        "missing_qualifications": evaluation["missing_qualifications"],
                        "embedding_model": backend_info["model_name"],
                        "updated_at": now,
                    }
                },
                upsert=True,
            )

        serialized = serialize_doc(job) or {}
        serialized["is_saved"] = job_id in saved_ids
        serialized["match"] = evaluation
        ranked.append(serialized)

    ranked.sort(key=lambda item: item["match"]["match_score"], reverse=True)
    return ranked[:top_k]


def rank_candidates_for_job(
    db: Any,
    job: Dict[str, Any],
    weights: Optional[MatchingWeights] = None,
    top_k: int = 20,
) -> List[Dict[str, Any]]:
    """Rank active candidates for a specific job using cached embeddings (admin-only for privacy)."""
    users = list(db[col.USERS].find({"is_active": True, "role": "user"}))
    if not users:
        return []

    job_vec = embedding_service.get_or_compute_job_embedding(db, job)
    ranked: List[Dict[str, Any]] = []
    for user in users:
        user_id = str(user["_id"])
        latest_resumes = list(db[col.RESUMES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
        resume = latest_resumes[0] if latest_resumes else None
        user_vec = embedding_service.get_or_compute_user_embedding(db, user, resume)
        evaluation = score_candidate_job_pair(user, job, user_vec, job_vec, resume, weights)
        ranked.append({
            "candidate": {
                "id": user_id,
                "full_name": user.get("full_name"),
                "email": user.get("email"),
                "user_category": user.get("user_category", "student"),
                "headline": user.get("headline"),
                "years_of_experience": user.get("years_of_experience", 0),
                "technical_skills": user.get("technical_skills", []),
            },
            "match": evaluation,
        })

    ranked.sort(key=lambda item: item["match"]["match_score"], reverse=True)
    return ranked[:top_k]
