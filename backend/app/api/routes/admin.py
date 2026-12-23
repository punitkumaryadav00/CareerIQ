"""Protected RBAC Administrator routes for users, jobs, companies, categories, ingestion, and reports."""
from __future__ import annotations

import re
from typing import Any, Dict

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_db, require_admin
from app.core.exceptions import ConflictError, NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs, utc_now_iso
from app.schemas.career import (
    AdminCategoryCreateRequest,
    AdminCompanyCreateRequest,
    AdminUserUpdateRequest,
    JobSyncRequest,
    ReportCreateRequest,
)
from app.schemas.job import JobCreateRequest, JobUpdateRequest
from app.services.audit_service import log_admin_action
from app.services.job_ingestion import sync_external_jobs

router = APIRouter(tags=["Admin & Reports"])


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def submit_report(
    payload: ReportCreateRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    doc = {
        "user_id": str(user["_id"]),
        "user_email": user.get("email"),
        "target_type": payload.target_type,
        "target_id": payload.target_id,
        "reason": payload.reason,
        "status": "open",
        "created_at": utc_now_iso(),
    }
    res = db[col.REPORTS].insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"success": True, "message": "Report submitted for admin review.", "data": serialize_doc(doc)}


@router.get("/admin/analytics")
def admin_analytics(
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    return {
        "success": True,
        "data": {
            "total_users": db[col.USERS].count_documents({}),
            "active_users": db[col.USERS].count_documents({"is_active": True}),
            "students_count": db[col.USERS].count_documents({"user_category": "student"}),
            "experienced_count": db[col.USERS].count_documents({"user_category": "experienced"}),
            "total_jobs": db[col.JOBS].count_documents({}),
            "active_jobs": db[col.JOBS].count_documents({"is_active": True}),
            "sample_jobs": db[col.JOBS].count_documents({"is_sample": True}),
            "companies_count": db[col.COMPANIES].count_documents({}),
            "categories_count": db[col.JOB_CATEGORIES].count_documents({}),
            "resumes_uploaded": db[col.RESUMES].count_documents({}),
            "resume_analyses": db[col.RESUME_ANALYSES].count_documents({}),
            "ats_checks": db[col.ATS_ANALYSES].count_documents({}),
            "applications_tracked": db[col.APPLICATIONS].count_documents({}),
            "interview_sessions": db[col.INTERVIEW_SESSIONS].count_documents({}),
            "cached_job_embeddings": db[col.JOB_EMBEDDINGS].count_documents({}),
            "open_reports": db[col.REPORTS].count_documents({"status": "open"}),
            "recent_logs": serialize_docs(list(db[col.ADMIN_LOGS].find({}).sort("created_at", -1).limit(15))),
        },
    }


@router.get("/admin/users")
def admin_list_users(
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    docs = list(db[col.USERS].find({}).sort("created_at", -1).limit(100))
    return {"success": True, "data": serialize_docs(docs)}


@router.patch("/admin/users/{user_id}")
def admin_update_user(
    user_id: str,
    payload: AdminUserUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise NotFoundError("No updates provided.")
    updates["updated_at"] = utc_now_iso()
    res = db[col.USERS].update_one({"_id": user_id}, {"$set": updates})
    if res.matched_count == 0:
        raise NotFoundError("User not found.")
    log_admin_action(db, str(admin["_id"]), admin["email"], "update_user", "user", user_id, updates)
    doc = db[col.USERS].find_one({"_id": user_id})
    return {"success": True, "message": "User updated.", "data": serialize_doc(doc)}


@router.get("/admin/jobs")
def admin_list_jobs(
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    docs = list(db[col.JOBS].find({}).sort("created_at", -1).limit(200))
    return {"success": True, "data": serialize_docs(docs)}


@router.post("/admin/jobs", status_code=status.HTTP_201_CREATED)
def admin_create_job(
    payload: JobCreateRequest,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    now = utc_now_iso()
    doc = {
        **payload.model_dump(),
        "source": "sample-demo" if payload.is_sample else "admin-curated",
        "created_by": str(admin["_id"]),
        "created_at": now,
        "updated_at": now,
    }
    res = db[col.JOBS].insert_one(doc)
    doc["_id"] = res.inserted_id
    log_admin_action(db, str(admin["_id"]), admin["email"], "create_job", "job", str(res.inserted_id), {"title": payload.title})
    return {"success": True, "message": "Job created.", "data": serialize_doc(doc)}


@router.patch("/admin/jobs/{job_id}")
def admin_update_job(
    job_id: str,
    payload: JobUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)
    updates["updated_at"] = utc_now_iso()
    res = db[col.JOBS].update_one({"_id": job_id}, {"$set": updates})
    if res.matched_count == 0:
        raise NotFoundError("Job not found.")
    # Invalidate cached job embedding if content changed
    db[col.JOB_EMBEDDINGS].delete_many({"job_id": job_id})
    log_admin_action(db, str(admin["_id"]), admin["email"], "update_job", "job", job_id, {"fields": list(updates.keys())})
    doc = db[col.JOBS].find_one({"_id": job_id})
    return {"success": True, "message": "Job updated.", "data": serialize_doc(doc)}


@router.delete("/admin/jobs/{job_id}")
def admin_delete_job(
    job_id: str,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    res = db[col.JOBS].delete_one({"_id": job_id})
    if res.deleted_count == 0:
        raise NotFoundError("Job not found.")
    db[col.JOB_EMBEDDINGS].delete_many({"job_id": job_id})
    db[col.JOB_MATCHES].delete_many({"job_id": job_id})
    log_admin_action(db, str(admin["_id"]), admin["email"], "delete_job", "job", job_id)
    return {"success": True, "message": "Job deleted.", "data": {}}


@router.get("/admin/companies")
def admin_list_companies(admin: Dict[str, Any] = Depends(require_admin), db: Any = Depends(get_db)):
    return {"success": True, "data": serialize_docs(list(db[col.COMPANIES].find({}).sort("name", 1)))}


@router.post("/admin/companies", status_code=status.HTTP_201_CREATED)
def admin_create_company(
    payload: AdminCompanyCreateRequest,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    if db[col.COMPANIES].find_one({"name": payload.name}):
        raise ConflictError("Company with this name already exists.")
    now = utc_now_iso()
    doc = {**payload.model_dump(), "created_at": now, "updated_at": now}
    res = db[col.COMPANIES].insert_one(doc)
    doc["_id"] = res.inserted_id
    log_admin_action(db, str(admin["_id"]), admin["email"], "create_company", "company", str(res.inserted_id))
    return {"success": True, "message": "Company created.", "data": serialize_doc(doc)}


@router.get("/admin/categories")
def admin_list_categories(admin: Dict[str, Any] = Depends(require_admin), db: Any = Depends(get_db)):
    return {"success": True, "data": serialize_docs(list(db[col.JOB_CATEGORIES].find({}).sort("name", 1)))}


@router.post("/admin/categories", status_code=status.HTTP_201_CREATED)
def admin_create_category(
    payload: AdminCategoryCreateRequest,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    slug = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    if db[col.JOB_CATEGORIES].find_one({"slug": slug}):
        raise ConflictError("Category already exists.")
    doc = {"name": payload.name, "slug": slug, "description": payload.description, "is_active": True, "created_at": utc_now_iso()}
    res = db[col.JOB_CATEGORIES].insert_one(doc)
    doc["_id"] = res.inserted_id
    log_admin_action(db, str(admin["_id"]), admin["email"], "create_category", "category", str(res.inserted_id), {"name": payload.name})
    return {"success": True, "message": "Category created.", "data": serialize_doc(doc)}


@router.delete("/admin/companies/{company_id}")
def admin_delete_company(
    company_id: str,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    res = db[col.COMPANIES].delete_one({"_id": company_id})
    if res.deleted_count == 0:
        raise NotFoundError("Company not found.")
    log_admin_action(db, str(admin["_id"]), admin["email"], "delete_company", "company", company_id)
    return {"success": True, "message": "Company deleted.", "data": {}}


@router.delete("/admin/categories/{category_id}")
def admin_delete_category(
    category_id: str,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    res = db[col.JOB_CATEGORIES].delete_one({"_id": category_id})
    if res.deleted_count == 0:
        raise NotFoundError("Category not found.")
    log_admin_action(db, str(admin["_id"]), admin["email"], "delete_category", "category", category_id)
    return {"success": True, "message": "Category deleted.", "data": {}}


@router.get("/admin/ingestion-runs")
def admin_ingestion_runs(admin: Dict[str, Any] = Depends(require_admin), db: Any = Depends(get_db)):
    runs = list(db[col.INGESTION_RUNS].find({}).sort("started_at", -1).limit(20))
    return {"success": True, "data": serialize_docs(runs)}


@router.post("/admin/jobs/sync")
def admin_sync_jobs(
    payload: JobSyncRequest,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    run = sync_external_jobs(
        db=db,
        provider=payload.provider,
        query=payload.query,
        limit=payload.limit,
        triggered_by=admin["email"],
    )
    log_admin_action(db, str(admin["_id"]), admin["email"], "sync_jobs", "ingestion", None, {"provider": payload.provider, "status": run["status"]})
    return {"success": True, "message": f"Ingestion run {run['status']}.", "data": serialize_doc(run)}


@router.get("/admin/reports")
def admin_list_reports(admin: Dict[str, Any] = Depends(require_admin), db: Any = Depends(get_db)):
    docs = list(db[col.REPORTS].find({}).sort("created_at", -1).limit(50))
    return {"success": True, "data": serialize_docs(docs)}


@router.patch("/admin/reports/{report_id}/resolve")
def admin_resolve_report(
    report_id: str,
    admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_db),
):
    res = db[col.REPORTS].update_one(
        {"_id": report_id},
        {"$set": {"status": "resolved", "resolved_by": admin["email"], "resolved_at": utc_now_iso()}},
    )
    if res.matched_count == 0:
        raise NotFoundError("Report not found.")
    log_admin_action(db, str(admin["_id"]), admin["email"], "resolve_report", "report", report_id)
    return {"success": True, "message": "Report marked as resolved.", "data": {}}
