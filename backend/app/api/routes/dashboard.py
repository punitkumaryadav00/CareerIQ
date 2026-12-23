"""Dynamic user career analytics dashboard routes driven entirely by database state."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_db
from app.database import collections as col
from app.models.helpers import calculate_profile_completion, serialize_docs

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def dashboard_overview(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])

    latest_resume_list = list(db[col.RESUMES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
    latest_resume = latest_resume_list[0] if latest_resume_list else None
    latest_analysis_list = list(db[col.RESUME_ANALYSES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
    latest_ats_list = list(db[col.ATS_ANALYSES].find({"user_id": user_id}).sort("created_at", -1).limit(1))
    latest_roadmap_list = list(db[col.LEARNING_ROADMAPS].find({"user_id": user_id}).sort("created_at", -1).limit(1))
    latest_gap_list = list(db[col.SKILL_GAPS].find({"user_id": user_id}).sort("created_at", -1).limit(1))

    saved_count = db[col.SAVED_JOBS].count_documents({"user_id": user_id})
    total_apps = db[col.APPLICATIONS].count_documents({"user_id": user_id})
    applied_count = db[col.APPLICATIONS].count_documents(
        {"user_id": user_id, "status": {"$in": ["Applied", "Assessment", "Interview Scheduled", "Selected", "Rejected"]}}
    )
    interview_sessions = list(db[col.INTERVIEW_SESSIONS].find({"user_id": user_id}))
    avg_interview = (
        round(
            sum(float(s.get("average_score", 0)) for s in interview_sessions if s.get("answered_count", 0) > 0)
            / max(1, sum(1 for s in interview_sessions if s.get("answered_count", 0) > 0)),
            1,
        )
        if any(s.get("answered_count", 0) > 0 for s in interview_sessions)
        else 0.0
    )

    active_jobs_count = db[col.JOBS].count_documents({"is_active": True})
    recommended_matches_count = db[col.JOB_MATCHES].count_documents({"user_id": user_id})
    skills_set = set(user.get("technical_skills", []) or [])
    if latest_resume:
        skills_set.update(latest_resume.get("parsed_data", {}).get("technical_skills", []))

    profile_pct = calculate_profile_completion(user)
    resume_score = latest_analysis_list[0].get("overall_score") if latest_analysis_list else None
    ats_score = latest_ats_list[0].get("ats_score") if latest_ats_list else None
    roadmap_progress = latest_roadmap_list[0].get("progress_percent", 0) if latest_roadmap_list else 0

    # Dynamic next-step recommendations
    next_steps: List[Dict[str, str]] = []
    if profile_pct < 80:
        next_steps.append({"title": "Complete your career profile", "action": "/profile", "detail": f"Currently {profile_pct}% complete — richer profiles improve semantic job matches."})
    if not latest_resume:
        next_steps.append({"title": "Upload your first resume", "action": "/resume", "detail": "Get a transparent 7-criteria score out of 100 and actionable keyword feedback."})
    if not latest_ats_list:
        next_steps.append({"title": "Run an ATS compatibility check", "action": "/ats", "detail": "Compare your resume directly against a target job description."})
    if not latest_gap_list:
        next_steps.append({"title": "Analyze skill gaps", "action": "/skills", "detail": "See missing and transferable skills for your target role."})
    if not latest_roadmap_list:
        next_steps.append({"title": "Generate a learning roadmap", "action": "/roadmap", "detail": "Turn missing skills into a weekly project-based study plan."})
    if not interview_sessions:
        next_steps.append({"title": "Practice an AI mock interview", "action": "/interview", "detail": "Answer role-specific questions and receive concept coverage feedback."})

    # Recent activity feed assembled from real documents
    activities: List[Dict[str, Any]] = []
    for a in latest_analysis_list:
        activities.append({"type": "resume", "title": f"Analyzed {a.get('resume_filename', 'resume')} ({a.get('overall_score')}/100)", "timestamp": a.get("created_at")})
    for a in latest_ats_list:
        activities.append({"type": "ats", "title": f"ATS check for {a.get('target_role', 'role')} ({a.get('ats_score')}%)", "timestamp": a.get("created_at")})
    for app_doc in list(db[col.APPLICATIONS].find({"user_id": user_id}).sort("updated_at", -1).limit(4)):
        activities.append({"type": "application", "title": f"{app_doc.get('status')}: {app_doc.get('job_title')} at {app_doc.get('company_name')}", "timestamp": app_doc.get("updated_at")})
    for s in sorted(interview_sessions, key=lambda x: x.get("updated_at", ""), reverse=True)[:3]:
        activities.append({"type": "interview", "title": f"{s.get('interview_type')} interview ({s.get('role')}) — {s.get('average_score', 0)}/100", "timestamp": s.get("updated_at")})
    activities.sort(key=lambda x: x.get("timestamp") or "", reverse=True)

    return {
        "success": True,
        "data": {
            "user_category": user.get("user_category", "student"),
            "metrics": {
                "resume_score": resume_score,
                "ats_score": ats_score,
                "recommended_jobs": recommended_matches_count or active_jobs_count,
                "saved_jobs": saved_count,
                "applied_jobs": applied_count,
                "total_applications": total_apps,
                "interview_sessions": len(interview_sessions),
                "average_interview_score": avg_interview,
                "skills_acquired": len(skills_set),
                "roadmap_completion": roadmap_progress,
                "profile_completion": profile_pct,
            },
            "next_steps": next_steps[:4],
            "recent_activity": activities[:8],
            "latest_gap": serialize_docs(latest_gap_list)[0] if latest_gap_list else None,
        },
    }


@router.get("/analytics")
def dashboard_analytics(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])

    # Weekly activity across last 7 days computed from real timestamps
    today = datetime.now(timezone.utc).date()
    day_buckets = {(today - timedelta(days=i)).isoformat(): 0 for i in range(6, -1, -1)}

    timestamp_sources = [
        (col.RESUME_ANALYSES, "created_at"),
        (col.ATS_ANALYSES, "created_at"),
        (col.SKILL_GAPS, "created_at"),
        (col.INTERVIEW_SESSIONS, "updated_at"),
        (col.APPLICATIONS, "updated_at"),
    ]
    for coll_name, ts_field in timestamp_sources:
        for doc in db[coll_name].find({"user_id": user_id}):
            ts = str(doc.get(ts_field, ""))[:10]
            if ts in day_buckets:
                day_buckets[ts] += 1

    weekly_activity = [
        {"date": d, "label": datetime.fromisoformat(d).strftime("%a"), "actions": c}
        for d, c in day_buckets.items()
    ]

    # Resume score trend
    analyses = list(db[col.RESUME_ANALYSES].find({"user_id": user_id}).sort("created_at", 1).limit(12))
    resume_trend = [
        {
            "label": a.get("version_label") or f"Run {idx + 1}",
            "score": a.get("overall_score", 0),
            "date": str(a.get("created_at", ""))[:10],
        }
        for idx, a in enumerate(analyses)
    ]

    # Application funnel
    apps = list(db[col.APPLICATIONS].find({"user_id": user_id}))
    app_counter = Counter(a.get("status", "Interested") for a in apps)
    statuses = ["Interested", "Saved", "Applied", "Assessment", "Interview Scheduled", "Selected", "Rejected"]
    application_funnel = [{"status": s, "count": app_counter.get(s, 0)} for s in statuses]

    # Job match score distribution
    matches = list(db[col.JOB_MATCHES].find({"user_id": user_id}).sort("match_score", -1).limit(10))
    match_scores = []
    for m in matches:
        job = db[col.JOBS].find_one({"_id": m.get("job_id")})
        if job:
            match_scores.append({
                "title": job.get("title", "Role").replace(" [Sample Demo]", "")[:26],
                "match_score": m.get("match_score", 0),
                "semantic": m.get("sub_scores", {}).get("semantic", 0),
                "skills": m.get("sub_scores", {}).get("skills", 0),
            })

    # Skill progress from latest roadmap
    roadmaps = list(db[col.LEARNING_ROADMAPS].find({"user_id": user_id}).sort("created_at", -1).limit(1))
    roadmap_breakdown = []
    if roadmaps:
        for ms in roadmaps[0].get("milestones", []):
            lessons = ms.get("lessons", [])
            done = sum(1 for l in lessons if l.get("completed"))
            roadmap_breakdown.append({
                "week": f"Wk {ms.get('week')}",
                "completed": done,
                "remaining": max(0, len(lessons) - done),
            })

    return {
        "success": True,
        "data": {
            "weekly_activity": weekly_activity,
            "resume_trend": resume_trend,
            "application_funnel": application_funnel,
            "match_scores": match_scores,
            "roadmap_breakdown": roadmap_breakdown,
        },
    }
