"""AI interview preparation and simulation routes."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, status

from app.ai.interview_engine import evaluate_interview_answer, generate_interview_questions
from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundError
from app.database import collections as col
from app.models.helpers import serialize_doc, serialize_docs, utc_now_iso
from app.schemas.career import InterviewAnswerRequest, InterviewStartRequest

router = APIRouter(prefix="/interview", tags=["Interview Preparation"])


@router.post("/start", status_code=status.HTTP_201_CREATED)
def start_interview(
    payload: InterviewStartRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    now = utc_now_iso()
    questions_raw = generate_interview_questions(
        role=payload.role,
        interview_type=payload.interview_type,
        experience_level=payload.experience_level,
        technology=payload.technology,
        difficulty=payload.difficulty,
        count=payload.question_count,
    )
    session_doc = {
        "user_id": user_id,
        "role": payload.role,
        "experience_level": payload.experience_level,
        "technology": payload.technology,
        "interview_type": payload.interview_type,
        "difficulty": payload.difficulty,
        "simulation_mode": payload.simulation_mode,
        "question_count": len(questions_raw),
        "answered_count": 0,
        "average_score": 0.0,
        "status": "in_progress",
        "created_at": now,
        "updated_at": now,
    }
    res = db[col.INTERVIEW_SESSIONS].insert_one(session_doc)
    session_id = str(res.inserted_id)
    session_doc["_id"] = session_id

    question_docs: List[Dict[str, Any]] = []
    for q in questions_raw:
        q_doc = {
            **q,
            "session_id": session_id,
            "user_id": user_id,
            "created_at": now,
        }
        q_res = db[col.INTERVIEW_QUESTIONS].insert_one(q_doc)
        q_doc["_id"] = q_res.inserted_id
        # Hide reference answer until user submits their answer
        pub = serialize_doc(q_doc) or {}
        pub.pop("reference_answer", None)
        question_docs.append(pub)

    out = serialize_doc(session_doc) or {}
    out["questions"] = question_docs
    return {"success": True, "message": "Interview session started.", "data": out}


@router.post("/answer")
def submit_answer(
    payload: InterviewAnswerRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    session = db[col.INTERVIEW_SESSIONS].find_one({"_id": payload.session_id, "user_id": user_id})
    if not session:
        raise NotFoundError("Interview session not found.")
    question = db[col.INTERVIEW_QUESTIONS].find_one(
        {"_id": payload.question_id, "session_id": payload.session_id, "user_id": user_id}
    )
    if not question:
        raise NotFoundError("Interview question not found.")

    consented = bool(payload.external_ai_consent or user.get("external_ai_consent"))
    evaluation = evaluate_interview_answer(
        question_doc=question,
        answer_text=payload.answer_text,
        role=session.get("role", "Software Engineer"),
        use_external_llm=payload.use_external_llm,
        external_ai_consent=consented,
    )
    now = utc_now_iso()
    db[col.INTERVIEW_QUESTIONS].update_one(
        {"_id": payload.question_id, "user_id": user_id},
        {"$set": {"user_answer": payload.answer_text.strip(), "evaluation": evaluation, "answered_at": now}},
    )

    all_qs = list(db[col.INTERVIEW_QUESTIONS].find({"session_id": payload.session_id, "user_id": user_id}))
    answered_scores = [
        float(q["evaluation"]["overall_score"]) for q in all_qs if q.get("evaluation")
    ]
    avg_score = round(sum(answered_scores) / len(answered_scores), 1) if answered_scores else 0.0
    status_val = "completed" if len(answered_scores) >= len(all_qs) else "in_progress"
    db[col.INTERVIEW_SESSIONS].update_one(
        {"_id": payload.session_id, "user_id": user_id},
        {
            "$set": {
                "answered_count": len(answered_scores),
                "average_score": avg_score,
                "status": status_val,
                "updated_at": now,
            }
        },
    )

    return {
        "success": True,
        "message": "Answer evaluated.",
        "data": {
            "question_id": payload.question_id,
            "evaluation": evaluation,
            "session_progress": {
                "answered_count": len(answered_scores),
                "question_count": len(all_qs),
                "average_score": avg_score,
                "status": status_val,
            },
        },
    }


@router.get("/history")
def interview_history(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    user_id = str(user["_id"])
    sessions = list(
        db[col.INTERVIEW_SESSIONS]
        .find({"user_id": user_id})
        .sort("created_at", -1)
        .limit(20)
    )
    items = []
    for s in sessions:
        serialized = serialize_doc(s) or {}
        qs = list(
            db[col.INTERVIEW_QUESTIONS]
            .find({"session_id": serialized["id"], "user_id": user_id})
            .sort("order", 1)
        )
        cleaned_qs = []
        for q in qs:
            qd = serialize_doc(q) or {}
            if not qd.get("evaluation"):
                qd.pop("reference_answer", None)
            cleaned_qs.append(qd)
        serialized["questions"] = cleaned_qs
        items.append(serialized)
    return {"success": True, "data": items}
