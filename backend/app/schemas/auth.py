"""Authentication and user profile schemas."""
from __future__ import annotations

import re
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

UserCategory = Literal["student", "experienced"]
WorkMode = Literal["remote", "hybrid", "onsite", "any"]
UserRole = Literal["user", "admin"]


class WorkExperienceItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    company: str = Field(..., min_length=1, max_length=120)
    location: Optional[str] = Field(default=None, max_length=120)
    start_date: str = Field(..., max_length=40)
    end_date: Optional[str] = Field(default="Present", max_length=40)
    is_current: bool = False
    description: Optional[str] = Field(default=None, max_length=2000)


class ProjectItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1500)
    technologies: List[str] = Field(default_factory=list)
    url: Optional[str] = Field(default=None, max_length=300)


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=8, max_length=128)
    user_category: UserCategory = "student"

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not EMAIL_RE.match(cleaned):
            raise ValueError("Please provide a valid email address.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Password must contain at least one letter and one digit.")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not EMAIL_RE.match(cleaned):
            raise ValueError("Please provide a valid email address.")
        return cleaned


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Password must contain at least one letter and one digit.")
        return v


class VerifyEmailRequest(BaseModel):
    token: str = Field(..., min_length=10)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    profile_picture: Optional[str] = Field(default=None, max_length=500)
    user_category: Optional[UserCategory] = None
    headline: Optional[str] = Field(default=None, max_length=180)
    bio: Optional[str] = Field(default=None, max_length=1500)
    education: Optional[str] = Field(default=None, max_length=200)
    university: Optional[str] = Field(default=None, max_length=200)
    graduation_year: Optional[int] = Field(default=None, ge=1960, le=2036)
    degree: Optional[str] = Field(default=None, max_length=160)
    years_of_experience: Optional[float] = Field(default=None, ge=0, le=60)
    work_experience: Optional[List[WorkExperienceItem]] = None
    technical_skills: Optional[List[str]] = None
    soft_skills: Optional[List[str]] = None
    certifications: Optional[List[str]] = None
    projects: Optional[List[ProjectItem]] = None
    preferred_job_roles: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    expected_salary: Optional[int] = Field(default=None, ge=0, le=2000000)
    work_mode_preference: Optional[WorkMode] = None
    external_ai_consent: Optional[bool] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict
