"""Transparent weighted resume quality scorer (0–100) with explained criteria."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.ai.skills_taxonomy import get_role_template

# Transparent scoring weights summing to exactly 100 points
RESUME_SCORING_WEIGHTS = {
    "technical_skills": 20,
    "experience": 20,
    "education": 10,
    "projects": 15,
    "structure": 15,
    "impact_verbs": 10,
    "readability": 10,
}


def score_resume(
    parsed: Dict[str, Any],
    raw_text: str,
    target_role: Optional[str] = None,
    user_category: str = "student",
) -> Dict[str, Any]:
    """Compute a transparent, rubric-driven resume score out of 100."""
    role_info = get_role_template(target_role or "Full Stack Developer")
    tech_skills = parsed.get("technical_skills", [])
    soft_skills = parsed.get("soft_skills", [])
    sections_present = set(parsed.get("sections_present", []))
    metrics = parsed.get("metrics", {})
    edu = parsed.get("education", {})
    exp = parsed.get("experience", {})
    internships = parsed.get("internships", {})
    projects = parsed.get("projects", {})
    certs = parsed.get("certifications", [])
    personal = parsed.get("personal_info", {})

    # 1. Technical Skills (20 pts)
    required_set = set(role_info["required"])
    preferred_set = set(role_info["preferred"])
    user_skill_set = set(tech_skills)
    matched_required = sorted(required_set & user_skill_set)
    matched_preferred = sorted(preferred_set & user_skill_set)
    skill_breadth = min(1.0, len(tech_skills) / 10.0)
    role_coverage = len(matched_required) / max(1, len(required_set))
    pref_bonus = min(1.0, len(matched_preferred) / max(1, min(4, len(preferred_set))))
    tech_score = round((0.40 * skill_breadth + 0.45 * role_coverage + 0.15 * pref_bonus) * 20, 1)

    # 2. Experience & Internships (20 pts) - adapts fairly for students vs experienced pros
    years = float(exp.get("estimated_years", 0.0))
    exp_bullets = int(exp.get("bullet_count", 0))
    has_intern = bool(internships.get("detected"))
    if user_category == "student":
        exp_pts = 0.0
        exp_pts += 7.0 if has_intern or "experience" in sections_present else 0.0
        exp_pts += min(6.0, exp_bullets * 1.2)
        exp_pts += 4.0 if projects.get("count_estimate", 0) >= 2 else (2.0 if projects.get("count_estimate", 0) == 1 else 0.0)
        exp_pts += min(3.0, years * 3.0)
    else:
        exp_pts = 0.0
        exp_pts += 6.0 if "experience" in sections_present else 0.0
        exp_pts += min(8.0, years * 2.0)
        exp_pts += min(6.0, exp_bullets * 0.75)
    experience_score = round(min(20.0, exp_pts), 1)

    # 3. Education (10 pts)
    edu_pts = 0.0
    if "education" in sections_present:
        edu_pts += 4.0
    if edu.get("degrees"):
        edu_pts += 3.0
    if edu.get("university"):
        edu_pts += 1.5
    if edu.get("graduation_years"):
        edu_pts += 1.5
    education_score = round(min(10.0, edu_pts), 1)

    # 4. Projects (15 pts)
    proj_count = int(projects.get("count_estimate", 0))
    proj_lines = len(projects.get("raw_lines", []))
    proj_pts = 0.0
    if "projects" in sections_present:
        proj_pts += 5.0
    proj_pts += min(6.0, proj_count * 2.5)
    proj_pts += 2.0 if proj_lines >= 6 else (1.0 if proj_lines >= 3 else 0.0)
    proj_pts += 2.0 if personal.get("github") or any("github" in u.lower() for u in personal.get("links", [])) else 0.0
    project_score = round(min(15.0, proj_pts), 1)

    # 5. Structure & Completeness (15 pts)
    core_sections = ["summary", "education", "skills", "projects", "experience"]
    present_core = [s for s in core_sections if s in sections_present]
    struct_pts = (len(present_core) / len(core_sections)) * 9.0
    if personal.get("email"):
        struct_pts += 2.0
    if personal.get("phone"):
        struct_pts += 1.5
    if personal.get("linkedin"):
        struct_pts += 1.0
    if certs:
        struct_pts += 1.5
    structure_score = round(min(15.0, struct_pts), 1)

    # 6. Quantified Impact & Action Verbs (10 pts)
    quant_count = int(metrics.get("quantified_bullets_count", 0))
    action_verbs = metrics.get("action_verbs_found", [])
    impact_pts = min(5.5, quant_count * 1.4) + min(4.5, len(action_verbs) * 0.75)
    impact_score = round(min(10.0, impact_pts), 1)

    # 7. Grammar, Clarity & Readability (10 pts)
    word_count = int(metrics.get("word_count", 0))
    avg_len = float(metrics.get("avg_sentence_length", 0.0))
    weak_hits = metrics.get("weak_phrases_found", [])
    read_pts = 10.0
    if word_count < 180:
        read_pts -= 4.0
    elif word_count < 280:
        read_pts -= 1.5
    elif word_count > 1200:
        read_pts -= 2.5
    if avg_len > 32:
        read_pts -= 2.0
    elif avg_len > 25:
        read_pts -= 1.0
    read_pts -= min(3.0, len(weak_hits) * 0.8)
    readability_score = round(max(1.0, min(10.0, read_pts)), 1)

    overall_score = round(
        tech_score
        + experience_score
        + education_score
        + project_score
        + structure_score
        + impact_score
        + readability_score,
        1,
    )

    # Missing sections & keywords
    missing_sections = [s.title() for s in ("summary", "education", "experience", "skills", "projects", "certifications") if s not in sections_present]
    raw_low = raw_text.lower()
    missing_skills = sorted(required_set - user_skill_set)
    missing_keywords = [kw for kw in role_info["keywords"] if kw.lower() not in raw_low]

    # Actionable recommendations
    recommendations: List[Dict[str, str]] = []
    if missing_sections:
        recommendations.append({
            "priority": "high" if any(s in missing_sections for s in ("Skills", "Experience", "Projects", "Education")) else "medium",
            "category": "Structure",
            "title": "Add missing core resume sections",
            "detail": f"Include clear headings for: {', '.join(missing_sections)}. Recruiters and parsers scan for standard labels.",
        })
    if missing_skills:
        recommendations.append({
            "priority": "high",
            "category": "Technical Skills",
            "title": f"Strengthen skills for {role_info['role']}",
            "detail": f"Consider gaining or highlighting experience with: {', '.join(missing_skills[:6])}. Only list skills you can defend in an interview.",
        })
    if quant_count < 3:
        recommendations.append({
            "priority": "high",
            "category": "Impact",
            "title": "Quantify project and role outcomes",
            "detail": f"Only {quant_count} bullet(s) contain measurable metrics. Add numbers (%, latency reduction, user count, time saved) to demonstrate real impact.",
        })
    if weak_hits:
        recommendations.append({
            "priority": "medium",
            "category": "Readability",
            "title": "Replace passive clichés with strong action verbs",
            "detail": f"Found passive phrases ({', '.join(weak_hits[:4])}). Replace them with verbs like 'Architected', 'Automated', 'Reduced', or 'Scaled'.",
        })
    if not personal.get("github") and "developer" in role_info["role"].lower():
        recommendations.append({
            "priority": "medium",
            "category": "Projects",
            "title": "Add a GitHub or portfolio link",
            "detail": "Linking deployed projects or clean repositories helps technical reviewers verify your hands-on coding ability.",
        })
    if word_count < 280:
        recommendations.append({
            "priority": "medium",
            "category": "Depth",
            "title": "Expand technical detail in project/experience bullets",
            "detail": f"Current length is ~{word_count} words. Most strong 1-page resumes carry 350–650 words of focused, concrete evidence.",
        })
    if not soft_skills:
        recommendations.append({
            "priority": "low",
            "category": "Communication",
            "title": "Weave in collaboration & ownership signals",
            "detail": "Mention cross-functional teamwork, code reviews, mentoring, or stakeholder demos inside your bullet descriptions.",
        })
    if missing_keywords:
        recommendations.append({
            "priority": "medium",
            "category": "Keywords",
            "title": "Incorporate domain keywords naturally",
            "detail": f"Relevant concepts absent from your resume: {', '.join(missing_keywords[:6])}.",
        })

    breakdown = [
        {
            "criterion": "Technical Skills",
            "score": tech_score,
            "max_score": 20,
            "percentage": round((tech_score / 20) * 100),
            "explanation": f"{len(tech_skills)} technical skills detected; {len(matched_required)}/{len(required_set)} core skills matched for {role_info['role']}.",
        },
        {
            "criterion": "Experience",
            "score": experience_score,
            "max_score": 20,
            "percentage": round((experience_score / 20) * 100),
            "explanation": f"~{years} yrs estimated experience, {exp_bullets} experience bullets, internship detected: {'Yes' if has_intern else 'No'} (rubric adapted for {user_category}).",
        },
        {
            "criterion": "Education",
            "score": education_score,
            "max_score": 10,
            "percentage": round((education_score / 10) * 100),
            "explanation": f"Education section {'found' if 'education' in sections_present else 'missing'}; degrees detected: {', '.join(edu.get('degrees', [])) or 'None detected'}.",
        },
        {
            "criterion": "Projects",
            "score": project_score,
            "max_score": 15,
            "percentage": round((project_score / 15) * 100),
            "explanation": f"~{proj_count} project(s) identified; GitHub/portfolio link {'present' if personal.get('github') else 'not found'}.",
        },
        {
            "criterion": "Structure",
            "score": structure_score,
            "max_score": 15,
            "percentage": round((structure_score / 15) * 100),
            "explanation": f"{len(present_core)}/{len(core_sections)} core sections present; contact completeness checked.",
        },
        {
            "criterion": "Impact & Action Verbs",
            "score": impact_score,
            "max_score": 10,
            "percentage": round((impact_score / 10) * 100),
            "explanation": f"{quant_count} quantified bullet(s) and {len(action_verbs)} distinct strong action verbs identified.",
        },
        {
            "criterion": "Readability",
            "score": readability_score,
            "max_score": 10,
            "percentage": round((readability_score / 10) * 100),
            "explanation": f"{word_count} words, avg sentence length {avg_len} words, {len(weak_hits)} passive cliché phrase(s) flagged.",
        },
    ]

    return {
        "overall_score": overall_score,
        "target_role": role_info["role"],
        "scoring_methodology": {
            "weights": RESUME_SCORING_WEIGHTS,
            "description": "Deterministic weighted rubric totaling 100 points across skills, experience (calibrated to student vs experienced profile), education, projects, structure, quantified impact, and readability.",
        },
        "breakdown": breakdown,
        "grammar_and_readability": {
            "word_count": word_count,
            "avg_sentence_length": avg_len,
            "weak_phrases_found": weak_hits,
            "action_verbs_count": len(action_verbs),
            "quantified_bullets_count": quant_count,
            "suggestions": [
                "Keep bullet points concise (1–2 lines, ~12–22 words) starting with a past-tense action verb."
                if avg_len > 22
                else "Sentence length is concise and scannable.",
                f"Replace passive phrases: {', '.join(weak_hits)}"
                if weak_hits
                else "No overused passive cliché phrases detected.",
                "Ensure tense consistency: past tense for completed roles, present tense for current roles.",
            ],
        },
        "missing_sections": missing_sections,
        "missing_keywords": missing_keywords,
        "matched_skills": matched_required,
        "missing_skills": missing_skills,
        "recommendations": recommendations,
        "skill_categories": _group_skills_by_category(tech_skills),
    }


def _group_skills_by_category(skills: List[str]) -> Dict[str, List[str]]:
    from app.ai.skills_taxonomy import get_skill_category

    grouped: Dict[str, List[str]] = {}
    for s in skills:
        cat = get_skill_category(s)
        grouped.setdefault(cat, []).append(s)
    return grouped
