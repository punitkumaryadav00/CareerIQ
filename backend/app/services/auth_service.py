"""Authentication lifecycle service: register, login, refresh rotation, logout, reset, email verify."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from app.core.config import get_settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import (
    create_token_pair,
    decode_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.database import collections as col
from app.database.mongo import DUPLICATE_KEY_ERRORS
from app.models.helpers import calculate_profile_completion, serialize_doc, utc_now_iso

logger = logging.getLogger(__name__)


def _issue_session(db: Any, user_doc: Dict[str, Any]) -> Dict[str, Any]:
    settings = get_settings()
    user_id = str(user_doc["_id"])
    access_token, refresh_token, refresh_jti, expires_in = create_token_pair(
        user_id=user_id, email=user_doc["email"], role=user_doc.get("role", "user")
    )
    now = datetime.now(timezone.utc)
    db[col.AUTH_TOKENS].insert_one({
        "user_id": user_id,
        "token_hash": hash_token(refresh_token),
        "jti": refresh_jti,
        "purpose": "refresh",
        "revoked": False,
        "expires_at": (now + timedelta(days=settings.refresh_token_expire_days)).isoformat(),
        "created_at": now.isoformat(),
    })
    serialized = serialize_doc(user_doc) or {}
    serialized["profile_completion"] = calculate_profile_completion(user_doc)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": serialized,
    }


def register_user(
    db: Any, full_name: str, email: str, password: str, user_category: str = "student"
) -> Tuple[Dict[str, Any], str]:
    normalized_email = email.strip().lower()
    if db[col.USERS].find_one({"email": normalized_email}):
        raise ConflictError("An account with this email address already exists.")

    now = utc_now_iso()
    user_doc: Dict[str, Any] = {
        "full_name": full_name.strip(),
        "email": normalized_email,
        "password_hash": hash_password(password),
        "role": "user",
        "user_category": user_category,
        "is_active": True,
        "email_verified": False,
        "phone": None,
        "profile_picture": None,
        "headline": "Aspiring Software Professional" if user_category == "student" else "Experienced Technology Professional",
        "bio": "",
        "education": None,
        "university": None,
        "graduation_year": None,
        "degree": None,
        "years_of_experience": 0.0,
        "work_experience": [],
        "technical_skills": [],
        "soft_skills": [],
        "certifications": [],
        "projects": [],
        "preferred_job_roles": [],
        "preferred_locations": [],
        "expected_salary": None,
        "work_mode_preference": "remote",
        "external_ai_consent": False,
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = db[col.USERS].insert_one(user_doc)
    except DUPLICATE_KEY_ERRORS as exc:
        raise ConflictError("An account with this email address already exists.") from exc
    user_doc["_id"] = res.inserted_id

    # Create email verification token (architecture ready for SMTP delivery)
    verify_token = generate_secure_token()
    db[col.AUTH_TOKENS].insert_one({
        "user_id": str(res.inserted_id),
        "token_hash": hash_token(verify_token),
        "purpose": "email_verify",
        "revoked": False,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat(),
        "created_at": now,
    })
    logger.info("Verification token prepared for %s (email_provider=%s)", normalized_email, get_settings().email_provider)

    # Welcome notification
    db[col.NOTIFICATIONS].insert_one({
        "user_id": str(res.inserted_id),
        "title": "Welcome to CareerIQ",
        "message": "Complete your profile and upload a resume to unlock AI scoring, ATS checks, and semantic job matching.",
        "type": "info",
        "is_read": False,
        "created_at": now,
    })
    return _issue_session(db, user_doc), verify_token


def login_user(db: Any, email: str, password: str) -> Dict[str, Any]:
    normalized_email = email.strip().lower()
    user_doc = db[col.USERS].find_one({"email": normalized_email})
    if not user_doc or not verify_password(password, user_doc.get("password_hash", "")):
        raise UnauthorizedError("Invalid email or password.")
    if not user_doc.get("is_active", True):
        raise ForbiddenError("Your account has been deactivated. Contact an administrator.")
    db[col.USERS].update_one({"_id": user_doc["_id"]}, {"$set": {"last_login_at": utc_now_iso()}})
    return _issue_session(db, user_doc)


def refresh_tokens(db: Any, refresh_token: str) -> Dict[str, Any]:
    payload = decode_token(refresh_token, expected_type="refresh")
    token_hash = hash_token(refresh_token)
    stored = db[col.AUTH_TOKENS].find_one({"token_hash": token_hash, "purpose": "refresh"})
    if not stored or stored.get("revoked"):
        raise UnauthorizedError("Refresh token has been revoked or is invalid.")
    user_doc = db[col.USERS].find_one({"_id": payload["sub"]})
    if not user_doc or not user_doc.get("is_active", True):
        raise UnauthorizedError("Account is inactive or not found.")

    # Rotate refresh token (revoke old one)
    db[col.AUTH_TOKENS].update_one(
        {"_id": stored["_id"]},
        {"$set": {"revoked": True, "revoked_at": utc_now_iso()}},
    )
    return _issue_session(db, user_doc)


def logout_user(db: Any, user_id: str, refresh_token: Optional[str] = None) -> None:
    now = utc_now_iso()
    if refresh_token:
        db[col.AUTH_TOKENS].update_one(
            {"token_hash": hash_token(refresh_token), "user_id": user_id},
            {"$set": {"revoked": True, "revoked_at": now}},
        )
    else:
        db[col.AUTH_TOKENS].update_many(
            {"user_id": user_id, "purpose": "refresh", "revoked": False},
            {"$set": {"revoked": True, "revoked_at": now}},
        )


def create_password_reset_token(db: Any, email: str) -> Optional[str]:
    normalized_email = email.strip().lower()
    user_doc = db[col.USERS].find_one({"email": normalized_email})
    if not user_doc:
        return None
    raw_token = generate_secure_token()
    now = datetime.now(timezone.utc)
    db[col.AUTH_TOKENS].insert_one({
        "user_id": str(user_doc["_id"]),
        "token_hash": hash_token(raw_token),
        "purpose": "password_reset",
        "revoked": False,
        "expires_at": (now + timedelta(hours=1)).isoformat(),
        "created_at": now.isoformat(),
    })
    logger.info("Password reset token generated for %s (email_provider=%s)", normalized_email, get_settings().email_provider)
    return raw_token


def reset_password_with_token(db: Any, token: str, new_password: str) -> None:
    stored = db[col.AUTH_TOKENS].find_one(
        {"token_hash": hash_token(token), "purpose": "password_reset", "revoked": False}
    )
    if not stored:
        raise UnauthorizedError("Invalid or already used password reset token.")
    if stored.get("expires_at", "") < utc_now_iso():
        raise UnauthorizedError("Password reset token has expired.")
    user_id = stored["user_id"]
    db[col.USERS].update_one(
        {"_id": user_id},
        {"$set": {"password_hash": hash_password(new_password), "updated_at": utc_now_iso()}},
    )
    # Revoke reset token and all existing refresh sessions
    db[col.AUTH_TOKENS].update_one({"_id": stored["_id"]}, {"$set": {"revoked": True}})
    db[col.AUTH_TOKENS].update_many(
        {"user_id": user_id, "purpose": "refresh"},
        {"$set": {"revoked": True}},
    )


def verify_email_with_token(db: Any, token: str) -> None:
    stored = db[col.AUTH_TOKENS].find_one(
        {"token_hash": hash_token(token), "purpose": "email_verify", "revoked": False}
    )
    if not stored:
        raise NotFoundError("Invalid or already used verification token.")
    db[col.USERS].update_one(
        {"_id": stored["user_id"]},
        {"$set": {"email_verified": True, "updated_at": utc_now_iso()}},
    )
    db[col.AUTH_TOKENS].update_one({"_id": stored["_id"]}, {"$set": {"revoked": True}})
