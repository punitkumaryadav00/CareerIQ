"""Skill gap, learning roadmap, interview, and application schemas."""
from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

ApplicationStatus = Literal[
    "Interested",
    "Saved",
    "Applied",
    "Assessment",
    "Interview Scheduled",
    "Selected",
    "Rejected",
]

InterviewType = Literal["Technical", "HR", "Behavioral", "Coding", "Project-Based"]
DifficultyLevel = Literal["beginner", "intermediate", "advanced"]


class SkillGapRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=120)
    resume_id: Optional[str] = None
    additional_skills: List[str] = Field(default_factory=list)
    skill_proficiencies: Dict[str, int] = Field(default_factory=dict)


class RoadmapGenerateRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=120)
    missing_skills: Optional[List[str]] = None
    skill_gap_id: Optional[str] = None
    weekly_hours: int = Field(default=10, ge=2, le=40)
    duration_weeks: int = Field(default=6, ge=2, le=16)
    experience_level: Literal["student", "experienced"] = "student"


class RoadmapProgressUpdateRequest(BaseModel):
    milestone_id: str
    lesson_id: Optional[str] = None
    completed: bool = True


class InterviewStartRequest(BaseModel):
    role: str = Field(..., min_length=2, max_length=120)
    experience_level: Literal["student", "junior", "mid", "senior"] = "junior"
    technology: Optional[str] = Field(default=None, max_length=80)
    interview_type: InterviewType = "Technical"
    difficulty: DifficultyLevel = "intermediate"
    question_count: int = Field(default=5, ge=1, le=10)
    simulation_mode: bool = True
    use_external_llm: bool = False
    external_ai_consent: bool = False


class InterviewAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    answer_text: str = Field(..., min_length=10, max_length=6000)
    use_external_llm: bool = False
    external_ai_consent: bool = False


class ApplicationCreateRequest(BaseModel):
    job_id: Optional[str] = None
    job_title: str = Field(..., min_length=2, max_length=160)
    company_name: str = Field(..., min_length=1, max_length=140)
    location: Optional[str] = Field(default=None, max_length=140)
    status: ApplicationStatus = "Interested"
    applied_date: Optional[str] = Field(default=None, max_length=40)
    interview_date: Optional[str] = Field(default=None, max_length=40)
    salary_expectation: Optional[str] = Field(default=None, max_length=80)
    job_url: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=3000)


class ApplicationUpdateRequest(BaseModel):
    job_title: Optional[str] = Field(default=None, min_length=2, max_length=160)
    company_name: Optional[str] = Field(default=None, min_length=1, max_length=140)
    location: Optional[str] = Field(default=None, max_length=140)
    status: Optional[ApplicationStatus] = None
    applied_date: Optional[str] = Field(default=None, max_length=40)
    interview_date: Optional[str] = Field(default=None, max_length=40)
    salary_expectation: Optional[str] = Field(default=None, max_length=80)
    job_url: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=3000)


class AdminUserUpdateRequest(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[Literal["user", "admin"]] = None


class AdminCategoryCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=300)


class AdminCompanyCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=140)
    industry: Optional[str] = Field(default=None, max_length=100)
    website: Optional[str] = Field(default=None, max_length=300)
    location: Optional[str] = Field(default=None, max_length=140)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_sample: bool = True


class ReportCreateRequest(BaseModel):
    target_type: Literal["job", "resume_analysis", "interview", "platform"] = "platform"
    target_id: Optional[str] = None
    reason: str = Field(..., min_length=5, max_length=1500)


class JobSyncRequest(BaseModel):
    provider: Literal["remotive", "arbeitnow", "adzuna"] = "remotive"
    query: str = Field(default="software engineer", max_length=100)
    limit: int = Field(default=15, ge=1, le=50)
