"""Job, company, category, and matching schemas."""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

WorkModeJob = Literal["remote", "hybrid", "onsite"]
JobType = Literal["full-time", "part-time", "internship", "contract"]


class JobCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    company_name: str = Field(..., min_length=2, max_length=140)
    location: str = Field(..., min_length=2, max_length=140)
    work_mode: WorkModeJob = "remote"
    job_type: JobType = "full-time"
    category: str = Field(default="Software Engineering", max_length=80)
    description: str = Field(..., min_length=30, max_length=15000)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    min_experience_years: float = Field(default=0, ge=0, le=30)
    max_experience_years: Optional[float] = Field(default=None, ge=0, le=40)
    education_requirement: Optional[str] = Field(default="Bachelor's degree in CS or related field", max_length=200)
    salary_min: Optional[int] = Field(default=None, ge=0, le=2000000)
    salary_max: Optional[int] = Field(default=None, ge=0, le=2000000)
    currency: str = Field(default="USD", max_length=8)
    apply_url: Optional[str] = Field(default=None, max_length=500)
    is_sample: bool = True
    is_active: bool = True


class JobUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=160)
    company_name: Optional[str] = Field(default=None, min_length=2, max_length=140)
    location: Optional[str] = Field(default=None, min_length=2, max_length=140)
    work_mode: Optional[WorkModeJob] = None
    job_type: Optional[JobType] = None
    category: Optional[str] = Field(default=None, max_length=80)
    description: Optional[str] = Field(default=None, min_length=30, max_length=15000)
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    min_experience_years: Optional[float] = Field(default=None, ge=0, le=30)
    max_experience_years: Optional[float] = Field(default=None, ge=0, le=40)
    education_requirement: Optional[str] = Field(default=None, max_length=200)
    salary_min: Optional[int] = Field(default=None, ge=0, le=2000000)
    salary_max: Optional[int] = Field(default=None, ge=0, le=2000000)
    apply_url: Optional[str] = Field(default=None, max_length=500)
    is_active: Optional[bool] = None
    is_sample: Optional[bool] = None


class MatchWeightsOverride(BaseModel):
    semantic: float = Field(default=0.35, ge=0, le=1)
    skills: float = Field(default=0.30, ge=0, le=1)
    experience: float = Field(default=0.15, ge=0, le=1)
    education: float = Field(default=0.10, ge=0, le=1)
    preferences: float = Field(default=0.10, ge=0, le=1)


class MatchAnalyzeRequest(BaseModel):
    resume_id: Optional[str] = None
    job_id: Optional[str] = None
    weights: Optional[MatchWeightsOverride] = None
    top_k: int = Field(default=20, ge=1, le=50)
