"""Resume and ATS schemas."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ResumeAnalyzeRequest(BaseModel):
    target_role: Optional[str] = Field(default=None, max_length=140)
    use_external_llm: bool = False
    external_ai_consent: bool = False


class ResumeCompareRequest(BaseModel):
    resume_id_a: str
    resume_id_b: str


class AtsAnalyzeRequest(BaseModel):
    resume_id: Optional[str] = None
    resume_text: Optional[str] = Field(default=None, max_length=40000)
    job_description: str = Field(..., min_length=30, max_length=30000)
    target_role: Optional[str] = Field(default=None, max_length=140)
    job_id: Optional[str] = None
