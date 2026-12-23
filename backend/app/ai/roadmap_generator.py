"""Personalized learning roadmap generator using real official documentation URLs."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from app.ai.skills_taxonomy import get_role_template, get_skill_category, get_skill_resource, normalize_skill

SKILL_CURRICULUM: Dict[str, Dict[str, Any]] = {
    "Node.js": {
        "difficulty": "intermediate",
        "hours": 8,
        "subtopics": ["Runtime & event loop fundamentals", "NPM, packages & ES modules", "Async I/O & streams", "Building an HTTP server"],
        "project": "Build a CLI task manager and lightweight HTTP server using core Node.js modules.",
    },
    "Express.js": {
        "difficulty": "intermediate",
        "hours": 8,
        "subtopics": ["Routing & request lifecycle", "Custom middleware & validation", "REST API architecture & error handling", "JWT authentication middleware"],
        "project": "Create a secured REST API for bookmarks with CRUD routes and Zod validation.",
    },
    "Docker": {
        "difficulty": "intermediate",
        "hours": 9,
        "subtopics": ["Images, containers & layers", "Writing optimized multi-stage Dockerfiles", "Docker Compose for multi-service apps", "Volumes, networking & health checks"],
        "project": "Containerize your full-stack app with frontend, backend, and database via Docker Compose.",
    },
    "AWS": {
        "difficulty": "intermediate",
        "hours": 12,
        "subtopics": ["IAM least-privilege roles & policies", "S3 object storage & static hosting", "EC2/ECS container deployment", "RDS/Atlas VPC security & CloudWatch logs"],
        "project": "Deploy a containerized API behind HTTPS with S3 asset uploads and log monitoring.",
    },
    "Kubernetes": {
        "difficulty": "advanced",
        "hours": 14,
        "subtopics": ["Pods, Deployments & ReplicaSets", "Services, Ingress & ConfigMaps", "Secrets, probes & autoscaling", "Helm charts & rollout strategies"],
        "project": "Deploy a 3-tier app locally using kind/minikube with rolling updates and readiness probes.",
    },
    "MongoDB": {
        "difficulty": "beginner",
        "hours": 8,
        "subtopics": ["Document modeling & embedding vs referencing", "CRUD operations & query operators", "Indexes & unique constraints", "Aggregation pipelines & Atlas setup"],
        "project": "Design and index a multi-collection schema with Atlas search and analytics aggregation.",
    },
    "PostgreSQL": {
        "difficulty": "intermediate",
        "hours": 10,
        "subtopics": ["Relational schema design & normalization", "JOINs, CTEs & window functions", "B-Tree & GIN indexing", "Transactions & query EXPLAIN plans"],
        "project": "Build an analytics query suite answering cohort retention and funnel metrics in SQL.",
    },
    "TypeScript": {
        "difficulty": "intermediate",
        "hours": 7,
        "subtopics": ["Basic types, unions & narrowing", "Interfaces, generics & utility types", "Typing async API responses", "Strict tsconfig setup in React/Node"],
        "project": "Migrate a JavaScript utility library or React dashboard slice to strict TypeScript.",
    },
    "React": {
        "difficulty": "intermediate",
        "hours": 12,
        "subtopics": ["Components, props & JSX composition", "State, hooks & effect lifecycles", "Forms, routing & API data fetching", "Performance memoization & testing"],
        "project": "Build a responsive multi-page dashboard with filtering, charts, and dark mode.",
    },
    "FastAPI": {
        "difficulty": "intermediate",
        "hours": 8,
        "subtopics": ["Path/query parameters & Pydantic v2 schemas", "Dependency injection & auth guards", "Async endpoints & background tasks", "OpenAPI docs & pytest integration tests"],
        "project": "Build a production-structured REST API with JWT auth, validation, and health checks.",
    },
    "Machine Learning": {
        "difficulty": "intermediate",
        "hours": 14,
        "subtopics": ["Train/validation/test splits & leakage", "Regression, trees & ensemble baselines", "Feature engineering & scaling", "Precision/recall, ROC-AUC & calibration"],
        "project": "Train, cross-validate, and explain a tabular classifier with error analysis notebooks.",
    },
    "NLP": {
        "difficulty": "intermediate",
        "hours": 12,
        "subtopics": ["Tokenization & normalization pipelines", "TF-IDF & dense vector embeddings", "Cosine similarity & semantic search", "Sequence labeling & transformer fine-tuning"],
        "project": "Build a semantic document search engine comparing TF-IDF vs Sentence Transformers.",
    },
    "Sentence Transformers": {
        "difficulty": "intermediate",
        "hours": 8,
        "subtopics": ["Bi-encoder vs cross-encoder models", "Generating normalized embeddings", "Batch caching & vector storage", "Evaluating Recall@K & MRR"],
        "project": "Index 500 job descriptions with all-MiniLM-L6-v2 and build a semantic ranker.",
    },
    "CI/CD": {
        "difficulty": "intermediate",
        "hours": 7,
        "subtopics": ["Automated lint & test pipelines", "GitHub Actions workflows & secrets", "Container build & registry push", "Zero-downtime deployment verification"],
        "project": "Create a GitHub Actions workflow running tests, builds, and preview deploys on every PR.",
    },
    "System Design": {
        "difficulty": "advanced",
        "hours": 12,
        "subtopics": ["Requirements, SLAs & back-of-envelope sizing", "Load balancing, caching & rate limiting", "Database sharding, replication & queues", "Failure modes & observability"],
        "project": "Author an architecture RFC for a URL shortener or real-time job matcher at 10k RPS.",
    },
}


def generate_learning_roadmap(
    target_role: str,
    missing_skills: Optional[List[str]] = None,
    weekly_hours: int = 10,
    duration_weeks: int = 6,
    experience_level: str = "student",
) -> Dict[str, Any]:
    """Generate a structured week-by-week learning roadmap with verified resources and milestones."""
    role_info = get_role_template(target_role)
    if missing_skills:
        skills_queue = list(dict.fromkeys(normalize_skill(s) for s in missing_skills if s))
    else:
        skills_queue = list(role_info["required"][:duration_weeks])

    if not skills_queue:
        skills_queue = list(role_info["preferred"][:duration_weeks]) or ["System Design", "Unit Testing"]

    # Distribute skills evenly across duration_weeks, reserving final week for capstone project
    learning_weeks = max(1, duration_weeks - 1) if duration_weeks >= 3 else duration_weeks
    week_buckets: List[List[str]] = [[] for _ in range(learning_weeks)]
    for idx, skill in enumerate(skills_queue):
        week_buckets[idx % learning_weeks].append(skill)

    milestones: List[Dict[str, Any]] = []
    for week_idx, week_skills in enumerate(week_buckets, start=1):
        if not week_skills:
            continue
        lessons: List[Dict[str, Any]] = []
        resources: List[Dict[str, str]] = []
        subtopics_all: List[str] = []
        est_hours = 0
        difficulty = "intermediate"
        project_tasks: List[str] = []

        for skill in week_skills:
            template = SKILL_CURRICULUM.get(skill)
            res_title, res_url = get_skill_resource(skill)
            resources.append({"skill": skill, "title": res_title, "url": res_url, "type": "Official Docs"})
            if template:
                est_hours += template["hours"]
                difficulty = template["difficulty"]
                subtopics_all.extend(template["subtopics"])
                project_tasks.append(template["project"])
                for sub in template["subtopics"]:
                    lessons.append({
                        "id": f"lsn-{uuid.uuid4().hex[:8]}",
                        "title": f"{skill}: {sub}",
                        "skill": skill,
                        "estimated_hours": max(1, round(template["hours"] / len(template["subtopics"]), 1)),
                        "completed": False,
                    })
            else:
                base_hours = 6 if experience_level == "experienced" else 8
                est_hours += base_hours
                subs = [
                    f"Core concepts & mental model of {skill}",
                    f"Common patterns, APIs & best practices",
                    f"Hands-on debugging & testing workflow",
                    f"Applying {skill} inside a {role_info['role']} project",
                ]
                subtopics_all.extend(subs)
                project_tasks.append(f"Build a focused mini-project applying {skill} to a realistic {role_info['role']} problem.")
                for sub in subs:
                    lessons.append({
                        "id": f"lsn-{uuid.uuid4().hex[:8]}",
                        "title": f"{skill}: {sub}",
                        "skill": skill,
                        "estimated_hours": round(base_hours / 4, 1),
                        "completed": False,
                    })

        milestones.append({
            "id": f"wk-{week_idx}-{uuid.uuid4().hex[:6]}",
            "week": week_idx,
            "title": f"Week {week_idx}: {', '.join(week_skills)}",
            "objective": f"Build working proficiency in {', '.join(week_skills)} aligned with {role_info['role']} expectations.",
            "skills": week_skills,
            "categories": list(dict.fromkeys(get_skill_category(s) for s in week_skills)),
            "difficulty": difficulty,
            "estimated_hours": min(est_hours, max(weekly_hours, est_hours)),
            "topics": subtopics_all[:8],
            "practical_project": project_tasks[0] if project_tasks else "",
            "resources": resources,
            "lessons": lessons,
            "completed": False,
        })

    # Capstone portfolio week when duration >= 3
    if duration_weeks >= 3:
        cap_week = learning_weeks + 1
        cap_lessons = [
            {"id": f"lsn-{uuid.uuid4().hex[:8]}", "title": f"Architect end-to-end {role_info['role']} capstone project", "skill": "Architecture", "estimated_hours": 3, "completed": False},
            {"id": f"lsn-{uuid.uuid4().hex[:8]}", "title": "Write automated tests, validation & error handling", "skill": "Testing", "estimated_hours": 3, "completed": False},
            {"id": f"lsn-{uuid.uuid4().hex[:8]}", "title": "Deploy publicly & configure CI/CD + README", "skill": "Deployment", "estimated_hours": 3, "completed": False},
            {"id": f"lsn-{uuid.uuid4().hex[:8]}", "title": "Add quantified bullet points to resume & LinkedIn", "skill": "Portfolio", "estimated_hours": 1, "completed": False},
        ]
        milestones.append({
            "id": f"wk-{cap_week}-{uuid.uuid4().hex[:6]}",
            "week": cap_week,
            "title": f"Week {cap_week}: Capstone Project & Deployment",
            "objective": f"Ship a deployed, documented portfolio project combining {', '.join(skills_queue[:4])}.",
            "skills": skills_queue[:4] + ["Portfolio"],
            "categories": ["Capstone"],
            "difficulty": "intermediate" if experience_level == "student" else "advanced",
            "estimated_hours": weekly_hours,
            "topics": ["Architecture & scoping", "Testing & QA", "Cloud deployment", "Resume storytelling"],
            "practical_project": f"Deploy a production-style {role_info['role']} project on GitHub with live demo URL and architecture diagram.",
            "resources": [
                {"skill": "GitHub", "title": "GitHub Quickstart & Portfolio Docs", "url": "https://docs.github.com/en/get-started", "type": "Guide"},
                {"skill": "Deployment", "title": "Render Web Services Docs", "url": "https://render.com/docs", "type": "Hosting"},
            ],
            "lessons": cap_lessons,
            "completed": False,
        })

    return {
        "target_role": role_info["role"],
        "experience_level": experience_level,
        "weekly_hours": weekly_hours,
        "duration_weeks": len(milestones),
        "total_lessons": sum(len(m["lessons"]) for m in milestones),
        "completed_lessons": 0,
        "progress_percent": 0,
        "milestones": milestones,
    }


def recompute_roadmap_progress(roadmap: Dict[str, Any]) -> Dict[str, Any]:
    """Recalculate milestone completion and overall roadmap percentage."""
    total_lessons = 0
    done_lessons = 0
    for milestone in roadmap.get("milestones", []):
        lessons = milestone.get("lessons", [])
        if lessons:
            total_lessons += len(lessons)
            milestone_done = sum(1 for l in lessons if l.get("completed"))
            done_lessons += milestone_done
            milestone["completed"] = milestone_done == len(lessons)
    roadmap["total_lessons"] = total_lessons
    roadmap["completed_lessons"] = done_lessons
    roadmap["progress_percent"] = round((done_lessons / total_lessons) * 100) if total_lessons else 0
    return roadmap
