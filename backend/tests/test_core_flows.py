"""Comprehensive domain, AI, security, and database tests runnable with pytest or unittest."""
from __future__ import annotations

import io
import zipfile

import pytest

from app.ai.ats_engine import analyze_ats_compatibility
from app.ai.embeddings import cosine_similarity, embedding_service
from app.ai.interview_engine import evaluate_interview_answer, generate_interview_questions
from app.ai.matching_engine import rank_jobs_for_user
from app.ai.resume_parser import extract_text_from_bytes, parse_resume_text
from app.ai.resume_scorer import score_resume
from app.ai.roadmap_generator import generate_learning_roadmap, recompute_roadmap_progress
from app.ai.skill_gap_engine import analyze_skill_gaps
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError, ValidationAppError
from app.core.security import decode_token, hash_password, verify_password
from app.database import collections as col
from app.database.mongo import DUPLICATE_KEY_ERRORS
from app.services import auth_service
from app.services.file_service import validate_upload
from app.services.resume_service import create_resume_from_upload
from tests.conftest import SAMPLE_RESUME_TEXT


def _make_minimal_docx(text: str) -> bytes:
    buf = io.BytesIO()
    try:
        import docx as python_docx  # type: ignore

        document = python_docx.Document()
        for line in text.splitlines():
            document.add_paragraph(line)
        document.save(buf)
        return buf.getvalue()
    except ImportError:
        with zipfile.ZipFile(buf, "w") as zf:
            xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                "<w:body>"
                + "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in text.splitlines())
                + "</w:body></w:document>"
            )
            zf.writestr("word/document.xml", xml.encode("utf-8"))
        return buf.getvalue()


def test_password_hashing_and_auth_lifecycle(isolated_db):
    hashed = hash_password("SecurePass123")
    assert verify_password("SecurePass123", hashed)
    assert not verify_password("WrongPass123", hashed)

    session, verify_tok = auth_service.register_user(
        isolated_db, "Maya Chen", "maya@example.com", "StrongPass99", "student"
    )
    assert session["user"]["email"] == "maya@example.com"
    assert "password_hash" not in session["user"]
    decoded = decode_token(session["access_token"], expected_type="access")
    assert decoded["sub"] == session["user"]["id"]

    # Duplicate email rejected
    with pytest.raises(ConflictError):
        auth_service.register_user(isolated_db, "Maya Dup", "maya@example.com", "StrongPass99", "student")

    # Wrong password rejected
    with pytest.raises(UnauthorizedError):
        auth_service.login_user(isolated_db, "maya@example.com", "WrongPass99")

    # Refresh rotates old token
    refreshed = auth_service.refresh_tokens(isolated_db, session["refresh_token"])
    assert refreshed["access_token"]
    with pytest.raises(UnauthorizedError):
        auth_service.refresh_tokens(isolated_db, session["refresh_token"])

    # Verify email + password reset flow
    auth_service.verify_email_with_token(isolated_db, verify_tok)
    user = isolated_db[col.USERS].find_one({"email": "maya@example.com"})
    assert user["email_verified"] is True

    reset_tok = auth_service.create_password_reset_token(isolated_db, "maya@example.com")
    assert reset_tok
    auth_service.reset_password_with_token(isolated_db, reset_tok, "BrandNewPass42")
    with pytest.raises(UnauthorizedError):
        auth_service.login_user(isolated_db, "maya@example.com", "StrongPass99")
    assert auth_service.login_user(isolated_db, "maya@example.com", "BrandNewPass42")["access_token"]


def test_file_validation_security_and_docx_parsing(isolated_db):
    # Reject spoofed executable disguised as PDF
    with pytest.raises(ValidationAppError):
        validate_upload("evil.pdf", b"MZ\x90\x00not-a-pdf")
    # Reject unsupported extension
    with pytest.raises(ValidationAppError):
        validate_upload("script.exe", b"hello")
    # Reject empty file
    with pytest.raises(ValidationAppError):
        validate_upload("empty.txt", b"")

    docx_bytes = _make_minimal_docx(SAMPLE_RESUME_TEXT)
    validate_upload("alex_resume.docx", docx_bytes)
    extracted = extract_text_from_bytes(docx_bytes, "alex_resume.docx")
    assert "FastAPI" in extracted["text"]
    assert "MongoDB" in extracted["text"]

    # Real PDF generation & PyMuPDF extraction test
    pymupdf = pytest.importorskip("pymupdf")
    pdf_doc = pymupdf.open()
    page = pdf_doc.new_page()
    page.insert_text((72, 72), "Jane Doe\njane@example.com\nSkills\nPython, FastAPI, Docker, MongoDB, React")
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()
    validate_upload("jane_resume.pdf", pdf_bytes)
    pdf_extracted = extract_text_from_bytes(pdf_bytes, "jane_resume.pdf")
    assert pdf_extracted["parser"] == "pymupdf"
    assert "FastAPI" in pdf_extracted["text"]


def test_resume_analysis_and_ats_scoring(isolated_db):
    session, _ = auth_service.register_user(
        isolated_db, "Alex Rivera", "alex@example.com", "StrongPass99", "student"
    )
    user_doc = isolated_db[col.USERS].find_one({"_id": session["user"]["id"]})
    uploaded = create_resume_from_upload(
        isolated_db, user_doc, "alex.docx", _make_minimal_docx(SAMPLE_RESUME_TEXT), "v1"
    )
    analysis = uploaded["latest_analysis"]
    assert 50 <= analysis["overall_score"] <= 100
    assert len(analysis["breakdown"]) == 7
    assert "Python" in analysis["parsed_summary"]["technical_skills"]
    assert "React" in analysis["parsed_summary"]["technical_skills"]

    jd = """
    We are hiring a Full Stack Developer with strong experience in React, TypeScript, Node.js,
    Express.js, MongoDB, Docker, AWS, Kubernetes, and REST APIs. 2+ years of web application development
    and Bachelor's degree in Computer Science preferred.
    """
    ats = analyze_ats_compatibility(SAMPLE_RESUME_TEXT, jd, target_role="Full Stack Developer")
    assert 0 <= ats["ats_score"] <= 100
    assert "React" in ats["matching_skills"]
    assert "AWS" in ats["matching_skills"]
    assert "Node.js" in ats["missing_skills"]
    assert "Kubernetes" in ats["missing_skills"]
    assert "does not guarantee" in ats["disclaimer"].lower()


def test_semantic_embeddings_caching_and_job_ranking(isolated_db):
    vec_py_a = embedding_service.embed_text("Python FastAPI PostgreSQL Docker backend REST APIs")
    vec_py_b = embedding_service.embed_text("Backend engineer building Python FastAPI microservices and SQL APIs")
    vec_design = embedding_service.embed_text("Figma wireframing typography brand illustration UI/UX designer")
    assert cosine_similarity(vec_py_a, vec_py_b) > cosine_similarity(vec_py_a, vec_design)

    demo_user = isolated_db[col.USERS].find_one({"email": "alex.morgan@careeriq.dev"})
    ranked = rank_jobs_for_user(isolated_db, demo_user, top_k=10, persist_matches=True)
    assert len(ranked) == 10
    scores = [j["match"]["match_score"] for j in ranked]
    assert scores == sorted(scores, reverse=True)
    # Embeddings were cached in MongoDB
    assert isolated_db[col.JOB_EMBEDDINGS].count_documents({}) >= 10
    assert isolated_db[col.USER_EMBEDDINGS].count_documents({"user_id": str(demo_user["_id"])}) == 1


def test_skill_gap_roadmap_and_interview_engine():
    gap = analyze_skill_gaps(
        "Full Stack Developer",
        ["HTML", "CSS", "JavaScript", "React", "Python"],
    )
    missing_names = [m["skill"] for m in gap["missing_skills"]]
    partial_names = [p["skill"] for p in gap["partial_skills"]]
    assert "Docker" in missing_names
    assert "TypeScript" in partial_names or "Node.js" in partial_names

    roadmap = generate_learning_roadmap("Full Stack Developer", ["Node.js", "Express.js", "Docker", "AWS"], duration_weeks=4)
    assert len(roadmap["milestones"]) == 4
    roadmap["milestones"][0]["lessons"][0]["completed"] = True
    recompute_roadmap_progress(roadmap)
    assert roadmap["progress_percent"] > 0

    questions = generate_interview_questions("Python Developer", "Technical", "junior", "Python", difficulty="beginner", count=3)
    assert len(questions) == 3
    eval_res = evaluate_interview_answer(
        questions[0],
        "A list is mutable and suited for dynamic data, while a tuple is immutable, ordered, slightly better in memory performance, and hashable so it can serve as a dictionary key. For example, I use tuples for coordinates.",
        "Python Developer",
    )
    assert eval_res["overall_score"] >= 65
    assert "mutable" in eval_res["matched_concepts"]
    assert "immutable" in eval_res["matched_concepts"]


def test_unique_index_and_empty_resume_edge_case(isolated_db):
    isolated_db[col.COMPANIES].insert_one({"name": "Unique Corp"})
    with pytest.raises(DUPLICATE_KEY_ERRORS):
        isolated_db[col.COMPANIES].insert_one({"name": "Unique Corp"})

    with pytest.raises(ValueError):
        parse_resume_text("   \n  ")
