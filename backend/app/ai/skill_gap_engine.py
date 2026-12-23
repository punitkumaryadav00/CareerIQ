"""AI skill gap analyzer comparing existing skills against a target career role."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from app.ai.skills_taxonomy import (
    get_role_template,
    get_skill_category,
    get_skill_resource,
    normalize_skill,
)

# Adjacent skill bridges that indicate partial readiness
SKILL_BRIDGES: Dict[str, List[str]] = {
    "TypeScript": ["JavaScript"],
    "Next.js": ["React", "JavaScript"],
    "Express.js": ["Node.js", "JavaScript", "REST APIs"],
    "Node.js": ["JavaScript"],
    "FastAPI": ["Python", "REST APIs"],
    "Django": ["Python", "SQL"],
    "Flask": ["Python"],
    "PostgreSQL": ["SQL", "MySQL"],
    "MySQL": ["SQL", "PostgreSQL"],
    "Kubernetes": ["Docker", "Linux"],
    "Terraform": ["AWS", "GCP", "Azure", "Linux"],
    "GCP": ["AWS", "Azure"],
    "Azure": ["AWS", "GCP"],
    "PyTorch": ["Machine Learning", "Python", "NumPy"],
    "TensorFlow": ["Machine Learning", "Python", "NumPy"],
    "LLMs": ["NLP", "Python", "Deep Learning"],
    "Sentence Transformers": ["NLP", "Python", "Machine Learning"],
    "GraphQL": ["REST APIs"],
    "Tailwind CSS": ["CSS", "HTML"],
    "Redux": ["React"],
    "React Native": ["React", "JavaScript"],
    "End-to-End Testing": ["Unit Testing", "JavaScript", "Python"],
}


def analyze_skill_gaps(
    target_role: str,
    user_skills: List[str],
    proficiencies: Optional[Dict[str, int]] = None,
) -> Dict[str, Any]:
    """Analyze existing, partially matching, and missing skills with prioritized recommendations."""
    role_info = get_role_template(target_role)
    prof_map = {normalize_skill(k): max(0, min(100, int(v))) for k, v in (proficiencies or {}).items()}
    norm_user_skills: List[str] = list(dict.fromkeys(normalize_skill(s) for s in user_skills if s and normalize_skill(s)))
    user_set: Set[str] = set(norm_user_skills)

    required = role_info["required"]
    preferred = role_info["preferred"]

    existing_skills: List[Dict[str, Any]] = []
    partial_skills: List[Dict[str, Any]] = []
    missing_skills: List[Dict[str, Any]] = []

    def _evaluate(skill: str, importance: str) -> None:
        category = get_skill_category(skill)
        res_title, res_url = get_skill_resource(skill)
        if skill in user_set:
            prof = prof_map.get(skill, 75 if importance == "required" else 65)
            if prof < 50:
                partial_skills.append({
                    "skill": skill,
                    "category": category,
                    "importance": importance,
                    "proficiency": prof,
                    "reason": f"Listed on profile with developing proficiency ({prof}%). Deepen with hands-on projects.",
                    "priority": "high" if importance == "required" else "medium",
                    "resource": {"title": res_title, "url": res_url},
                })
            else:
                existing_skills.append({
                    "skill": skill,
                    "category": category,
                    "importance": importance,
                    "proficiency": prof,
                })
            return

        bridges = [b for b in SKILL_BRIDGES.get(skill, []) if b in user_set]
        if bridges:
            partial_skills.append({
                "skill": skill,
                "category": category,
                "importance": importance,
                "proficiency": 35,
                "reason": f"Transferable foundation detected via {', '.join(bridges)}.",
                "priority": "high" if importance == "required" else "medium",
                "resource": {"title": res_title, "url": res_url},
            })
        else:
            missing_skills.append({
                "skill": skill,
                "category": category,
                "importance": importance,
                "proficiency": 0,
                "priority": "critical" if importance == "required" else "recommended",
                "reason": "Core requirement for the target role." if importance == "required" else "Valuable differentiator for competitive applications.",
                "resource": {"title": res_title, "url": res_url},
            })

    for skill in required:
        _evaluate(skill, "required")
    for skill in preferred:
        if skill not in required:
            _evaluate(skill, "preferred")

    # Sort learning priority: critical required -> high partial -> recommended preferred
    priority_order = {"critical": 0, "high": 1, "medium": 2, "recommended": 3}
    learning_priority = sorted(
        missing_skills + partial_skills,
        key=lambda item: (priority_order.get(item.get("priority", "recommended"), 9), item["skill"]),
    )

    # Readiness score: weighted required (80%) + preferred (20%)
    req_points = 0.0
    for s in required:
        if any(e["skill"] == s for e in existing_skills):
            req_points += 1.0
        elif any(p["skill"] == s for p in partial_skills):
            req_points += 0.45
    pref_points = 0.0
    for s in preferred:
        if any(e["skill"] == s for e in existing_skills):
            pref_points += 1.0
        elif any(p["skill"] == s for p in partial_skills):
            pref_points += 0.45

    req_cov = req_points / max(1, len(required))
    pref_cov = pref_points / max(1, len(preferred)) if preferred else req_cov
    coverage_score = round((0.80 * req_cov + 0.20 * pref_cov) * 100, 1)

    # Category coverage chart data
    cat_stats: Dict[str, Dict[str, Any]] = {}
    for s in required + preferred:
        cat = get_skill_category(s)
        entry = cat_stats.setdefault(cat, {"category": cat, "existing": 0, "partial": 0, "missing": 0, "total": 0})
        entry["total"] += 1
        if any(e["skill"] == s for e in existing_skills):
            entry["existing"] += 1
        elif any(p["skill"] == s for p in partial_skills):
            entry["partial"] += 1
        else:
            entry["missing"] += 1

    return {
        "target_role": role_info["role"],
        "readiness_score": coverage_score,
        "required_coverage_percent": round(req_cov * 100, 1),
        "preferred_coverage_percent": round(pref_cov * 100, 1),
        "total_role_skills": len(required) + len(preferred),
        "existing_skills": existing_skills,
        "partial_skills": partial_skills,
        "missing_skills": missing_skills,
        "learning_priority": learning_priority,
        "category_coverage": list(cat_stats.values()),
    }
