"""Provider-independent job ingestion adapters (Remotive, Arbeitnow, Adzuna)."""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List

import httpx

from app.ai.skills_taxonomy import extract_technical_skills
from app.core.config import get_settings
from app.database import collections as col
from app.models.helpers import utc_now_iso

logger = logging.getLogger(__name__)


def _strip_html(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()


def fetch_remotive_jobs(query: str = "software engineer", limit: int = 15) -> List[Dict[str, Any]]:
    """Fetch remote jobs from the authorized public Remotive API."""
    resp = httpx.get(
        "https://remotive.com/api/remote-jobs",
        params={"search": query, "limit": limit},
        timeout=15.0,
    )
    resp.raise_for_status()
    items = resp.json().get("jobs", [])[:limit]
    normalized: List[Dict[str, Any]] = []
    for item in items:
        desc = _strip_html(item.get("description", ""))
        skills = extract_technical_skills(f"{item.get('title', '')} {' '.join(item.get('tags', []))} {desc}")
        normalized.append({
            "external_id": str(item.get("id")),
            "source": "remotive",
            "title": item.get("title", "Software Role"),
            "company_name": item.get("company_name", "Unknown Company"),
            "location": item.get("candidate_required_location") or "Remote",
            "work_mode": "remote",
            "job_type": "full-time" if "full" in str(item.get("job_type", "")).lower() else "contract",
            "category": item.get("category") or "Software Engineering",
            "description": desc[:8000],
            "required_skills": skills[:12],
            "preferred_skills": [],
            "min_experience_years": 0,
            "max_experience_years": None,
            "education_requirement": None,
            "salary_min": None,
            "salary_max": None,
            "currency": "USD",
            "apply_url": item.get("url"),
            "is_sample": False,
            "is_active": True,
        })
    return normalized


def fetch_arbeitnow_jobs(query: str = "developer", limit: int = 15) -> List[Dict[str, Any]]:
    """Fetch jobs from the authorized public Arbeitnow job board API."""
    resp = httpx.get("https://www.arbeitnow.com/api/job-board-api", timeout=15.0)
    resp.raise_for_status()
    raw_items = resp.json().get("data", [])
    q_low = query.lower()
    filtered = [
        item for item in raw_items
        if not q_low or q_low in item.get("title", "").lower() or q_low in item.get("description", "").lower()
    ][:limit]
    normalized: List[Dict[str, Any]] = []
    for item in filtered:
        desc = _strip_html(item.get("description", ""))
        skills = extract_technical_skills(f"{item.get('title', '')} {' '.join(item.get('tags', []))} {desc}")
        normalized.append({
            "external_id": str(item.get("slug")),
            "source": "arbeitnow",
            "title": item.get("title", "Engineering Role"),
            "company_name": item.get("company_name", "Unknown Company"),
            "location": item.get("location") or "Europe / Remote",
            "work_mode": "remote" if item.get("remote") else "onsite",
            "job_type": "full-time",
            "category": "Software Engineering",
            "description": desc[:8000],
            "required_skills": skills[:12],
            "preferred_skills": [],
            "min_experience_years": 0,
            "max_experience_years": None,
            "education_requirement": None,
            "salary_min": None,
            "salary_max": None,
            "currency": "EUR",
            "apply_url": item.get("url"),
            "is_sample": False,
            "is_active": True,
        })
    return normalized


def fetch_adzuna_jobs(query: str = "software engineer", limit: int = 15) -> List[Dict[str, Any]]:
    """Fetch authorized jobs from Adzuna API (requires ADZUNA_APP_ID & ADZUNA_APP_KEY)."""
    settings = get_settings()
    if not settings.adzuna_app_id or not settings.adzuna_app_key:
        raise RuntimeError("Adzuna credentials are not configured (set ADZUNA_APP_ID and ADZUNA_APP_KEY).")
    url = f"https://api.adzuna.com/v1/api/jobs/{settings.adzuna_country}/search/1"
    resp = httpx.get(
        url,
        params={
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key,
            "what": query,
            "results_per_page": limit,
        },
        timeout=15.0,
    )
    resp.raise_for_status()
    items = resp.json().get("results", [])[:limit]
    normalized: List[Dict[str, Any]] = []
    for item in items:
        desc = _strip_html(item.get("description", ""))
        skills = extract_technical_skills(f"{item.get('title', '')} {desc}")
        normalized.append({
            "external_id": str(item.get("id")),
            "source": "adzuna",
            "title": item.get("title", "Role"),
            "company_name": (item.get("company") or {}).get("display_name", "Unknown Company"),
            "location": (item.get("location") or {}).get("display_name", "Various"),
            "work_mode": "remote" if "remote" in desc.lower() else "hybrid",
            "job_type": "full-time",
            "category": (item.get("category") or {}).get("label", "Software Engineering"),
            "description": desc[:8000],
            "required_skills": skills[:12],
            "preferred_skills": [],
            "min_experience_years": 0,
            "max_experience_years": None,
            "education_requirement": None,
            "salary_min": int(item["salary_min"]) if item.get("salary_min") else None,
            "salary_max": int(item["salary_max"]) if item.get("salary_max") else None,
            "currency": "USD",
            "apply_url": item.get("redirect_url"),
            "is_sample": False,
            "is_active": True,
        })
    return normalized


def sync_external_jobs(db: Any, provider: str, query: str, limit: int, triggered_by: str) -> Dict[str, Any]:
    """Run an auditable job ingestion sync from an authorized provider."""
    started_at = utc_now_iso()
    providers = {
        "remotive": fetch_remotive_jobs,
        "arbeitnow": fetch_arbeitnow_jobs,
        "adzuna": fetch_adzuna_jobs,
    }
    fetcher = providers.get(provider)
    if not fetcher:
        raise ValueError(f"Unsupported job provider: {provider}")

    inserted = 0
    updated = 0
    status = "completed"
    error_message = None
    try:
        jobs = fetcher(query=query, limit=limit)
        now = utc_now_iso()
        for job_data in jobs:
            existing = db[col.JOBS].find_one(
                {"external_id": job_data["external_id"], "source": job_data["source"]}
            )
            if existing:
                db[col.JOBS].update_one(
                    {"_id": existing["_id"]},
                    {"$set": {**job_data, "updated_at": now}},
                )
                updated += 1
            else:
                db[col.JOBS].insert_one({**job_data, "created_at": now, "updated_at": now})
                inserted += 1
    except Exception as exc:
        status = "failed"
        error_message = str(exc)
        logger.warning("Job ingestion failed for provider '%s': %s", provider, exc)

    run_doc = {
        "provider": provider,
        "query": query,
        "limit": limit,
        "status": status,
        "inserted_count": inserted,
        "updated_count": updated,
        "error": error_message,
        "triggered_by": triggered_by,
        "started_at": started_at,
        "finished_at": utc_now_iso(),
    }
    db[col.INGESTION_RUNS].insert_one(run_doc)
    return run_doc
