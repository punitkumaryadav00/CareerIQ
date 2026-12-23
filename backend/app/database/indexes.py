"""MongoDB index definitions for performance, uniqueness, and ownership queries."""
from __future__ import annotations

import logging
from typing import Any

from app.database import collections as col

logger = logging.getLogger(__name__)


def ensure_indexes(db: Any) -> None:
    """Create all indexes and unique constraints across CareerIQ collections."""
    index_specs = [
        (col.USERS, [("email", 1)], {"unique": True, "name": "idx_users_email_unique"}),
        (col.USERS, [("role", 1), ("is_active", 1)], {"name": "idx_users_role_active"}),
        (col.AUTH_TOKENS, [("token_hash", 1)], {"unique": True, "name": "idx_auth_tokens_hash"}),
        (col.AUTH_TOKENS, [("user_id", 1), ("purpose", 1)], {"name": "idx_auth_tokens_user_purpose"}),
        (col.RESUMES, [("user_id", 1), ("created_at", -1)], {"name": "idx_resumes_user_created"}),
        (col.RESUME_ANALYSES, [("user_id", 1), ("resume_id", 1)], {"name": "idx_resume_analyses_user_resume"}),
        (col.RESUME_ANALYSES, [("user_id", 1), ("created_at", -1)], {"name": "idx_resume_analyses_user_created"}),
        (col.ATS_ANALYSES, [("user_id", 1), ("created_at", -1)], {"name": "idx_ats_user_created"}),
        (col.JOBS, [("is_active", 1), ("created_at", -1)], {"name": "idx_jobs_active_created"}),
        (col.JOBS, [("category", 1), ("work_mode", 1)], {"name": "idx_jobs_category_mode"}),
        (col.JOBS, [("company_id", 1)], {"name": "idx_jobs_company"}),
        (col.JOBS, [("external_id", 1), ("source", 1)], {"name": "idx_jobs_external_source"}),
        (col.COMPANIES, [("name", 1)], {"unique": True, "name": "idx_companies_name_unique"}),
        (col.JOB_CATEGORIES, [("slug", 1)], {"unique": True, "name": "idx_job_categories_slug"}),
        (col.JOB_EMBEDDINGS, [("job_id", 1), ("model_name", 1)], {"unique": True, "name": "idx_job_emb_unique"}),
        (col.USER_EMBEDDINGS, [("user_id", 1), ("model_name", 1)], {"unique": True, "name": "idx_user_emb_unique"}),
        (col.JOB_MATCHES, [("user_id", 1), ("job_id", 1)], {"unique": True, "name": "idx_job_matches_unique"}),
        (col.JOB_MATCHES, [("user_id", 1), ("match_score", -1)], {"name": "idx_job_matches_user_score"}),
        (col.SKILL_GAPS, [("user_id", 1), ("created_at", -1)], {"name": "idx_skill_gaps_user_created"}),
        (col.LEARNING_ROADMAPS, [("user_id", 1), ("created_at", -1)], {"name": "idx_roadmaps_user_created"}),
        (col.INTERVIEW_SESSIONS, [("user_id", 1), ("created_at", -1)], {"name": "idx_interview_sessions_user"}),
        (col.INTERVIEW_QUESTIONS, [("session_id", 1), ("order", 1)], {"name": "idx_interview_questions_session"}),
        (col.APPLICATIONS, [("user_id", 1), ("status", 1)], {"name": "idx_applications_user_status"}),
        (col.APPLICATIONS, [("user_id", 1), ("updated_at", -1)], {"name": "idx_applications_user_updated"}),
        (col.SAVED_JOBS, [("user_id", 1), ("job_id", 1)], {"unique": True, "name": "idx_saved_jobs_unique"}),
        (col.NOTIFICATIONS, [("user_id", 1), ("is_read", 1), ("created_at", -1)], {"name": "idx_notifications_user"}),
        (col.ADMIN_LOGS, [("created_at", -1)], {"name": "idx_admin_logs_created"}),
        (col.INGESTION_RUNS, [("started_at", -1)], {"name": "idx_ingestion_runs_started"}),
    ]

    for collection_name, keys, kwargs in index_specs:
        try:
            db[collection_name].create_index(keys, **kwargs)
        except Exception as exc:
            logger.warning("Could not create index on %s (%s): %s", collection_name, kwargs.get("name"), exc)
