"""Resume analysis orchestration and version comparison service."""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.ai.llm_provider import llm_provider
from app.ai.resume_parser import extract_text_from_bytes, parse_resume_text
from app.ai.resume_scorer import score_resume
from app.core.exceptions import NotFoundError, ValidationAppError
from app.database import collections as col
from app.models.helpers import serialize_doc, utc_now_iso
from app.services.file_service import store_user_file, validate_upload


def create_resume_from_upload(
    db: Any, user_doc: Dict[str, Any], filename: str, content: bytes, version_label: Optional[str] = None
) -> Dict[str, Any]:
    meta = validate_upload(filename, content)
    extracted = extract_text_from_bytes(content, meta["safe_filename"])
    raw_text = extracted["text"]
    if not raw_text or len(raw_text.strip()) < 20:
        raise ValidationAppError("Resume text appears empty or too short to analyze.")

    parsed = parse_resume_text(raw_text, page_count=extracted.get("page_count", 1))
    user_id = str(user_doc["_id"])
    stored = store_user_file(user_id, meta["safe_filename"], content)
    existing_count = db[col.RESUMES].count_documents({"user_id": user_id})
    now = utc_now_iso()

    resume_doc = {
        "user_id": user_id,
        "filename": meta["safe_filename"],
        "version_number": existing_count + 1,
        "version_label": version_label or f"Version {existing_count + 1}",
        "content_type": meta["content_type"],
        "size_bytes": int(stored["size_bytes"]),
        "sha256": stored["sha256"],
        "storage_key": stored["storage_key"],
        "parser_engine": extracted.get("parser", "unknown"),
        "raw_text": raw_text[:50000],
        "parsed_data": parsed,
        "latest_score": None,
        "created_at": now,
        "updated_at": now,
    }
    res = db[col.RESUMES].insert_one(resume_doc)
    resume_doc["_id"] = res.inserted_id

    # Invalidate cached user embedding so next job recommendation reflects the new resume
    db[col.USER_EMBEDDINGS].delete_many({"user_id": user_id})

    # Run initial deterministic analysis automatically
    analysis = run_resume_analysis(
        db=db,
        user_doc=user_doc,
        resume_id=str(res.inserted_id),
        target_role=(user_doc.get("preferred_job_roles") or [None])[0],
        use_external_llm=False,
        external_ai_consent=False,
    )
    out = serialize_doc(resume_doc) or {}
    out["raw_text_preview"] = raw_text[:600]
    out.pop("raw_text", None)
    out.pop("storage_key", None)
    out["latest_analysis"] = analysis
    return out


def run_resume_analysis(
    db: Any,
    user_doc: Dict[str, Any],
    resume_id: str,
    target_role: Optional[str] = None,
    use_external_llm: bool = False,
    external_ai_consent: bool = False,
) -> Dict[str, Any]:
    user_id = str(user_doc["_id"])
    resume_doc = db[col.RESUMES].find_one({"_id": resume_id, "user_id": user_id})
    if not resume_doc:
        raise NotFoundError("Resume not found.")

    role = target_role or (user_doc.get("preferred_job_roles") or ["Full Stack Developer"])[0]
    parsed = resume_doc.get("parsed_data", {})
    raw_text = resume_doc.get("raw_text", "")
    score_result = score_resume(
        parsed=parsed,
        raw_text=raw_text,
        target_role=role,
        user_category=user_doc.get("user_category", "student"),
    )

    consented = bool(external_ai_consent or user_doc.get("external_ai_consent"))
    llm_note = llm_provider.generate_text(
        prompt=(
            f"Target role: {role}\nResume Score: {score_result['overall_score']}/100\n"
            f"Skills: {', '.join(parsed.get('technical_skills', [])[:15])}\n"
            f"Missing Skills: {', '.join(score_result.get('missing_skills', [])[:8])}\n"
            "Provide 3 sharp, actionable improvement tips in bullet format."
        ),
        allow_external=use_external_llm,
        user_consented=consented,
    )

    now = utc_now_iso()
    analysis_doc = {
        "user_id": user_id,
        "resume_id": resume_id,
        "resume_filename": resume_doc.get("filename"),
        "version_label": resume_doc.get("version_label"),
        **score_result,
        "parsed_summary": {
            "personal_info": parsed.get("personal_info", {}),
            "education": parsed.get("education", {}),
            "experience_years": parsed.get("experience", {}).get("estimated_years", 0),
            "internships_detected": parsed.get("internships", {}).get("detected", False),
            "technical_skills": parsed.get("technical_skills", []),
            "soft_skills": parsed.get("soft_skills", []),
            "certifications": parsed.get("certifications", []),
            "achievements": parsed.get("achievements", []),
            "job_titles": parsed.get("job_titles", []),
            "sections_present": parsed.get("sections_present", []),
            "keywords": parsed.get("keywords", [])[:20],
        },
        "llm_coaching_note": llm_note["text"] if llm_note else None,
        "analysis_provider": llm_note["provider"] if llm_note else "local-rubric-nlp",
        "created_at": now,
    }
    res = db[col.RESUME_ANALYSES].insert_one(analysis_doc)
    analysis_doc["_id"] = res.inserted_id

    db[col.RESUMES].update_one(
        {"_id": resume_id, "user_id": user_id},
        {"$set": {"latest_score": score_result["overall_score"], "latest_analysis_id": str(res.inserted_id), "updated_at": now}},
    )
    return serialize_doc(analysis_doc) or {}
