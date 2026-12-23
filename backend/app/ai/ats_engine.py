"""Transparent ATS compatibility checker comparing a resume against a job description."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

from app.ai.resume_parser import parse_resume_text
from app.ai.skills_taxonomy import (
    extract_soft_skills,
    extract_technical_skills,
    get_role_template,
)

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "will", "your", "our", "are", "you",
    "have", "has", "been", "being", "about", "more", "than", "into", "over", "under", "also",
    "such", "their", "should", "would", "could", "must", "able", "team", "work", "working",
    "role", "job", "company", "experience", "years", "year", "strong", "using", "skills",
    "knowledge", "including", "plus", "preferred", "required", "build", "building", "help",
    "new", "across", "well", "great", "ideal", "candidate", "looking", "join", "seeking",
    "responsibilities", "requirements", "qualifications", "benefits", "salary", "remote",
    "hybrid", "onsite", "full", "time", "part", "good", "fast", "paced", "environment",
}

ATS_WEIGHTS = {
    "keyword_coverage": 25,
    "technical_skills": 30,
    "relevant_experience": 15,
    "education": 10,
    "job_title_relevance": 10,
    "certifications": 5,
    "formatting_readability": 5,
}


def _extract_jd_keywords(text: str, limit: int = 25) -> List[str]:
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.-]{2,}\b", text.lower())
    freq: Dict[str, int] = {}
    for tok in tokens:
        if tok in STOP_WORDS or tok.isdigit():
            continue
        freq[tok] = freq.get(tok, 0) + 1
    ranked = sorted(freq.items(), key=lambda item: (-item[1], item[0]))
    return [tok for tok, _ in ranked[:limit]]


def _extract_required_years(jd_text: str) -> float:
    matches = re.findall(r"(\d+)\+?\s*(?:-\s*\d+\s*)?(?:years?|yrs?)", jd_text, re.IGNORECASE)
    if not matches:
        return 0.0
    return float(min(15, max(int(m) for m in matches)))


def _detect_education_level(text: str) -> int:
    low = text.lower()
    if re.search(r"\bph\.?d|doctorate\b", low):
        return 4
    if re.search(r"\bmaster(?:'s)?|m\.?s\.?\b|m\.?tech|mba|m\.?sc", low):
        return 3
    if re.search(r"\bbachelor(?:'s)?|b\.?s\.?\b|b\.?tech|b\.?e\.?|b\.?sc|bca", low):
        return 2
    if re.search(r"\bassociate|diploma\b", low):
        return 1
    return 0


def analyze_ats_compatibility(
    resume_text: str,
    job_description: str,
    target_role: Optional[str] = None,
    parsed_resume: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compare resume content against a job description with transparent weighted scoring."""
    parsed = parsed_resume or parse_resume_text(resume_text)
    res_low = resume_text.lower()
    jd_low = job_description.lower()

    # Skills comparison
    jd_tech_skills = extract_technical_skills(job_description)
    if not jd_tech_skills and target_role:
        jd_tech_skills = get_role_template(target_role)["required"]
    jd_soft_skills = extract_soft_skills(job_description)
    res_tech_skills = parsed.get("technical_skills", []) or extract_technical_skills(resume_text)
    res_soft_skills = parsed.get("soft_skills", []) or extract_soft_skills(resume_text)

    jd_skill_set: Set[str] = set(jd_tech_skills)
    res_skill_set: Set[str] = set(res_tech_skills)
    matching_skills = sorted(jd_skill_set & res_skill_set)
    missing_skills = sorted(jd_skill_set - res_skill_set)

    skill_ratio = len(matching_skills) / max(1, len(jd_skill_set)) if jd_skill_set else 0.7
    skill_score = round(skill_ratio * ATS_WEIGHTS["technical_skills"], 1)

    # Keyword comparison
    jd_keywords = _extract_jd_keywords(job_description, limit=25)
    matched_keywords = [kw for kw in jd_keywords if re.search(rf"\b{re.escape(kw)}\b", res_low)]
    missing_keywords = [kw for kw in jd_keywords if kw not in matched_keywords]
    kw_ratio = len(matched_keywords) / max(1, len(jd_keywords))
    kw_score = round(kw_ratio * ATS_WEIGHTS["keyword_coverage"], 1)

    # Experience comparison
    req_years = _extract_required_years(job_description)
    cand_years = float(parsed.get("experience", {}).get("estimated_years", 0.0))
    if req_years <= 0:
        exp_ratio = 1.0 if (cand_years > 0 or parsed.get("internships", {}).get("detected")) else 0.75
    else:
        exp_ratio = min(1.0, cand_years / req_years) if cand_years > 0 else 0.35
    exp_score = round(exp_ratio * ATS_WEIGHTS["relevant_experience"], 1)

    # Education comparison
    req_edu = _detect_education_level(job_description)
    cand_edu = _detect_education_level(resume_text)
    if req_edu == 0:
        edu_ratio = 1.0 if cand_edu > 0 else 0.75
    else:
        edu_ratio = 1.0 if cand_edu >= req_edu else (0.6 if cand_edu == req_edu - 1 and cand_edu > 0 else 0.3)
    edu_score = round(edu_ratio * ATS_WEIGHTS["education"], 1)

    # Job title relevance
    title_target = (target_role or "").strip()
    if title_target:
        title_tokens = [t for t in re.findall(r"[a-z]+", title_target.lower()) if len(t) > 2]
        hits = sum(1 for t in title_tokens if t in res_low)
        title_ratio = hits / max(1, len(title_tokens))
    else:
        jd_first_line = job_description.strip().splitlines()[0][:80].lower()
        title_tokens = [t for t in re.findall(r"[a-z]+", jd_first_line) if t not in STOP_WORDS and len(t) > 2][:5]
        hits = sum(1 for t in title_tokens if t in res_low)
        title_ratio = hits / max(1, len(title_tokens)) if title_tokens else 0.65
    title_score = round(min(1.0, title_ratio) * ATS_WEIGHTS["job_title_relevance"], 1)

    # Certifications
    jd_mentions_cert = any(w in jd_low for w in ("certif", "aws certified", "cka", "cissp", "pmp", "scrum master"))
    cand_certs = parsed.get("certifications", [])
    if jd_mentions_cert:
        cert_score = ATS_WEIGHTS["certifications"] if cand_certs else 1.5
    else:
        cert_score = ATS_WEIGHTS["certifications"] if cand_certs else 3.5

    # Formatting & readability
    metrics = parsed.get("metrics", {})
    fmt_pts = 0.0
    if metrics.get("has_contact_info"):
        fmt_pts += 1.5
    if len(parsed.get("sections_present", [])) >= 4:
        fmt_pts += 2.0
    word_count = int(metrics.get("word_count", 0))
    if 200 <= word_count <= 1100:
        fmt_pts += 1.5
    fmt_score = round(min(5.0, fmt_pts), 1)

    ats_score = round(
        min(100.0, kw_score + skill_score + exp_score + edu_score + title_score + cert_score + fmt_score),
        1,
    )

    suggestions: List[str] = []
    if missing_skills:
        suggestions.append(
            f"Add truthful evidence of high-priority job skills: {', '.join(missing_skills[:7])}."
        )
    if missing_keywords:
        suggestions.append(
            f"Mirror domain terminology naturally where applicable: {', '.join(missing_keywords[:8])}."
        )
    if req_years > 0 and cand_years < req_years:
        suggestions.append(
            f"The role requests ~{req_years:.0f}+ years vs ~{cand_years:.1f} detected on your resume. Highlight impactful projects, internships, or equivalent ownership."
        )
    if title_ratio < 0.7 and title_target:
        suggestions.append(
            f"Align your resume headline/summary with the target role '{title_target}' so reviewers immediately spot fit."
        )
    if jd_mentions_cert and not cand_certs:
        suggestions.append(
            "This job description references certifications. Consider listing any relevant credentials or completing an accredited course."
        )
    if len(parsed.get("sections_present", [])) < 4:
        suggestions.append(
            "Use clean standard section headings (Summary, Skills, Experience, Projects, Education) without complex tables or graphics."
        )
    if not suggestions:
        suggestions.append("Strong keyword and skill alignment. Double-check dates, formatting consistency, and quantified achievements before applying.")

    return {
        "ats_score": ats_score,
        "target_role": target_role or "Target Role",
        "disclaimer": (
            "Analytical estimate only: this score reflects transparent keyword, skill, experience, "
            "and formatting alignment against the provided job description. It does not guarantee "
            "acceptance or scoring parity with any proprietary third-party ATS software."
        ),
        "weights": ATS_WEIGHTS,
        "breakdown": [
            {"criterion": "Technical Skills", "score": skill_score, "max_score": 30, "percentage": round(skill_ratio * 100)},
            {"criterion": "Keyword Coverage", "score": kw_score, "max_score": 25, "percentage": round(kw_ratio * 100)},
            {"criterion": "Relevant Experience", "score": exp_score, "max_score": 15, "percentage": round(exp_ratio * 100)},
            {"criterion": "Education", "score": edu_score, "max_score": 10, "percentage": round(edu_ratio * 100)},
            {"criterion": "Job Title Relevance", "score": title_score, "max_score": 10, "percentage": round(title_ratio * 100)},
            {"criterion": "Certifications", "score": round(cert_score, 1), "max_score": 5, "percentage": round((cert_score / 5) * 100)},
            {"criterion": "Formatting & Readability", "score": fmt_score, "max_score": 5, "percentage": round((fmt_score / 5) * 100)},
        ],
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "soft_skills_matched": sorted(set(jd_soft_skills) & set(res_soft_skills)),
        "soft_skills_missing": sorted(set(jd_soft_skills) - set(res_soft_skills)),
        "experience_analysis": {
            "required_years": req_years,
            "candidate_years": cand_years,
            "meets_requirement": cand_years >= req_years if req_years > 0 else True,
        },
        "skill_comparison_chart": [
            {"category": "Technical Skills", "matched": len(matching_skills), "missing": len(missing_skills)},
            {"category": "Keywords", "matched": len(matched_keywords), "missing": len(missing_keywords)},
            {
                "category": "Soft Skills",
                "matched": len(set(jd_soft_skills) & set(res_soft_skills)),
                "missing": len(set(jd_soft_skills) - set(res_soft_skills)),
            },
        ],
        "recommendations": suggestions,
    }
