"""Authentication routes: register, login, refresh, logout, forgot/reset password, email verify, me."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_db
from app.core.config import get_settings
from app.models.helpers import calculate_profile_completion, serialize_doc
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    VerifyEmailRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Any = Depends(get_db)):
    session, verify_token = auth_service.register_user(
        db=db,
        full_name=payload.full_name,
        email=payload.email,
        password=payload.password,
        user_category=payload.user_category,
    )
    settings = get_settings()
    if settings.app_env.lower() != "production":
        session["email_verification_preview_token"] = verify_token
    return {"success": True, "message": "Account created successfully.", "data": session}


@router.post("/login")
def login(payload: LoginRequest, db: Any = Depends(get_db)):
    session = auth_service.login_user(db=db, email=payload.email, password=payload.password)
    return {"success": True, "message": "Signed in successfully.", "data": session}


@router.post("/refresh")
def refresh(payload: RefreshRequest, db: Any = Depends(get_db)):
    session = auth_service.refresh_tokens(db=db, refresh_token=payload.refresh_token)
    return {"success": True, "message": "Token refreshed.", "data": session}


@router.post("/logout")
def logout(
    payload: LogoutRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    auth_service.logout_user(db=db, user_id=str(user["_id"]), refresh_token=payload.refresh_token)
    return {"success": True, "message": "Logged out successfully.", "data": {}}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Any = Depends(get_db)):
    token = auth_service.create_password_reset_token(db=db, email=payload.email)
    settings = get_settings()
    data: Dict[str, Any] = {}
    # Never leak whether email exists in production; expose preview token only in local dev
    if token and settings.app_env.lower() != "production":
        data["reset_token_preview"] = token
    return {
        "success": True,
        "message": "If an account exists for that email, a password reset link has been prepared.",
        "data": data,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Any = Depends(get_db)):
    auth_service.reset_password_with_token(db=db, token=payload.token, new_password=payload.new_password)
    return {"success": True, "message": "Password reset successfully. Please sign in again.", "data": {}}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Any = Depends(get_db)):
    auth_service.verify_email_with_token(db=db, token=payload.token)
    return {"success": True, "message": "Email verified successfully.", "data": {}}


@router.post("/request-email-verification")
def request_email_verification(
    user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_db),
):
    from datetime import datetime, timedelta, timezone
    from app.core.security import generate_secure_token, hash_token
    from app.database import collections as col
    from app.models.helpers import utc_now_iso

    if user.get("email_verified"):
        return {"success": True, "message": "Email is already verified.", "data": {"already_verified": True}}
    raw_token = generate_secure_token()
    now = datetime.now(timezone.utc)
    db[col.AUTH_TOKENS].insert_one({
        "user_id": str(user["_id"]),
        "token_hash": hash_token(raw_token),
        "purpose": "email_verify",
        "revoked": False,
        "expires_at": (now + timedelta(hours=24)).isoformat(),
        "created_at": utc_now_iso(),
    })
    settings = get_settings()
    data: Dict[str, Any] = {}
    if settings.app_env.lower() != "production":
        data["verification_token_preview"] = raw_token
    return {"success": True, "message": "Verification token generated.", "data": data}


@router.get("/me")
def me(user: Dict[str, Any] = Depends(get_current_user)):
    serialized = serialize_doc(user) or {}
    serialized["profile_completion"] = calculate_profile_completion(user)
    return {"success": True, "data": serialized}
