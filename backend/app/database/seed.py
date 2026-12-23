"""Realistic, clearly labeled demonstration seed data for CareerIQ.

Every seeded job and company is explicitly flagged with `is_sample=True` and
`source="sample-demo"` with no invented external live application URLs.
"""
from __future__ import annotations

import logging
from typing import Any

from app.core.config import get_settings
from app.core.security import hash_password
from app.database import collections as col
from app.models.helpers import utc_now_iso

logger = logging.getLogger(__name__)

SAMPLE_CATEGORIES = [
    ("Software Engineering", "Full-stack, backend, frontend, and systems roles"),
    ("AI & Machine Learning", "NLP, ML engineering, LLMs, and applied AI roles"),
    ("Data & Analytics", "Data science, BI, analytics, and data engineering roles"),
    ("Cloud & DevOps", "SRE, cloud infrastructure, Kubernetes, and CI/CD roles"),
    ("Security", "Cybersecurity, AppSec, and security operations roles"),
    ("Product & Design", "Product management, UI/UX design, and research roles"),
    ("Mobile & QA", "React Native, Flutter, iOS/Android, and test automation roles"),
]

SAMPLE_COMPANIES = [
    {"name": "Northstar Cloud (Demo)", "industry": "Cloud Software", "location": "Remote / San Francisco, CA", "description": "Demonstration company record used for showcasing CareerIQ matching.", "is_sample": True},
    {"name": "Meridian Data Systems (Demo)", "industry": "Data Infrastructure", "location": "New York, NY", "description": "Demonstration company record for analytics & data science listings.", "is_sample": True},
    {"name": "Veridian AI Labs (Demo)", "industry": "Applied AI", "location": "Remote / Seattle, WA", "description": "Demonstration company record for ML & NLP job matching demos.", "is_sample": True},
    {"name": "Helios FinTech (Demo)", "industry": "Financial Technology", "location": "Austin, TX", "description": "Demonstration company record for full-stack & security roles.", "is_sample": True},
    {"name": "Cascade Commerce (Demo)", "industry": "E-Commerce Platform", "location": "Bengaluru / Remote", "description": "Demonstration company record for early-career & student opportunities.", "is_sample": True},
    {"name": "Orbit DevTools (Demo)", "industry": "Developer Tools", "location": "Remote / London, UK", "description": "Demonstration company record for DevOps, frontend, and platform engineering.", "is_sample": True},
]

SAMPLE_JOBS = [
    {
        "title": "Junior Full Stack Developer [Sample Demo]",
        "company_name": "Cascade Commerce (Demo)",
        "location": "Remote",
        "work_mode": "remote",
        "job_type": "full-time",
        "category": "Software Engineering",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Build modern web applications using React, TypeScript, "
            "Node.js, Express.js, and MongoDB. Collaborate with product and design teams to deliver "
            "responsive interfaces, clean REST APIs, automated unit tests, and Docker-based deployments. "
            "Ideal for fresh graduates and early-career engineers with strong portfolio projects."
        ),
        "required_skills": ["HTML", "CSS", "JavaScript", "React", "Node.js", "Express.js", "MongoDB", "REST APIs", "Git"],
        "preferred_skills": ["TypeScript", "Docker", "Tailwind CSS", "AWS", "Unit Testing"],
        "min_experience_years": 0,
        "max_experience_years": 2,
        "education_requirement": "Bachelor's degree in Computer Science or equivalent",
        "salary_min": 65000,
        "salary_max": 90000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Python Backend Engineer (FastAPI) [Sample Demo]",
        "company_name": "Northstar Cloud (Demo)",
        "location": "San Francisco, CA / Remote",
        "work_mode": "remote",
        "job_type": "full-time",
        "category": "Software Engineering",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Design and scale high-throughput REST APIs using Python, "
            "FastAPI, PostgreSQL, MongoDB, and Redis. Own JWT authentication, RBAC security, query "
            "indexing, Docker containerization, and CI/CD pipelines. Strong foundation in unit testing "
            "with pytest and Linux production debugging expected."
        ),
        "required_skills": ["Python", "FastAPI", "SQL", "PostgreSQL", "REST APIs", "Docker", "Git", "JWT", "Unit Testing"],
        "preferred_skills": ["MongoDB", "Redis", "AWS", "CI/CD", "Linux", "System Design"],
        "min_experience_years": 2,
        "max_experience_years": 5,
        "education_requirement": "Bachelor's degree in Computer Science or related field",
        "salary_min": 110000,
        "salary_max": 145000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Applied NLP / ML Engineer [Sample Demo]",
        "company_name": "Veridian AI Labs (Demo)",
        "location": "Remote",
        "work_mode": "remote",
        "job_type": "full-time",
        "category": "AI & Machine Learning",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Build semantic search and recommendation systems using "
            "Python, Sentence Transformers, PyTorch, Scikit-learn, and vector embeddings. Optimize "
            "inference latency, evaluate retrieval quality, and serve production models via FastAPI "
            "and Docker. Experience with NLP pipelines, RAG, and LLM APIs is a strong plus."
        ),
        "required_skills": ["Python", "Machine Learning", "NLP", "Sentence Transformers", "Scikit-learn", "PyTorch", "Docker", "Git"],
        "preferred_skills": ["LLMs", "FastAPI", "Deep Learning", "AWS", "MongoDB"],
        "min_experience_years": 1,
        "max_experience_years": 4,
        "education_requirement": "Bachelor's or Master's in CS, AI, Data Science, or related field",
        "salary_min": 120000,
        "salary_max": 165000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Frontend React Engineer [Sample Demo]",
        "company_name": "Orbit DevTools (Demo)",
        "location": "London, UK / Hybrid",
        "work_mode": "hybrid",
        "job_type": "full-time",
        "category": "Software Engineering",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Craft fast, accessible SaaS dashboards using React, "
            "TypeScript, Vite, Tailwind CSS, and modern state management. Work closely with design "
            "on Figma specs, interactive data visualizations, animations, and end-to-end Playwright testing."
        ),
        "required_skills": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Tailwind CSS", "Responsive Design", "Git"],
        "preferred_skills": ["Vite", "Next.js", "Redux", "Figma", "End-to-End Testing", "REST APIs"],
        "min_experience_years": 1,
        "max_experience_years": 4,
        "education_requirement": "Bachelor's degree or equivalent practical experience",
        "salary_min": 85000,
        "salary_max": 120000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Data Analyst Intern [Sample Demo]",
        "company_name": "Meridian Data Systems (Demo)",
        "location": "New York, NY",
        "work_mode": "hybrid",
        "job_type": "internship",
        "category": "Data & Analytics",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Ideal for students and recent graduates passionate about "
            "turning product data into insights. Write SQL queries, analyze datasets with Python and "
            "Pandas, apply basic statistics, and present crisp dashboards to stakeholders."
        ),
        "required_skills": ["SQL", "Excel", "Python", "Pandas", "Statistics", "Data Visualization"],
        "preferred_skills": ["NumPy", "PostgreSQL", "Git"],
        "min_experience_years": 0,
        "max_experience_years": 1,
        "education_requirement": "Pursuing Bachelor's in Data Science, CS, Economics, or related",
        "salary_min": 42000,
        "salary_max": 55000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Cloud & DevOps Engineer [Sample Demo]",
        "company_name": "Northstar Cloud (Demo)",
        "location": "Remote",
        "work_mode": "remote",
        "job_type": "full-time",
        "category": "Cloud & DevOps",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Automate reliable multi-environment deployments across AWS "
            "using Terraform, Docker, Kubernetes, GitHub Actions CI/CD, Linux administration, Nginx, "
            "and Prometheus/Grafana observability. Improve uptime, security posture, and developer speed."
        ),
        "required_skills": ["AWS", "Docker", "Kubernetes", "Terraform", "CI/CD", "Linux", "Git", "Bash"],
        "preferred_skills": ["Python", "Nginx", "Prometheus", "GCP", "Cybersecurity"],
        "min_experience_years": 3,
        "max_experience_years": 7,
        "education_requirement": "Bachelor's degree in CS, Engineering, or equivalent experience",
        "salary_min": 125000,
        "salary_max": 160000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Data Scientist — Experimentation & ML [Sample Demo]",
        "company_name": "Meridian Data Systems (Demo)",
        "location": "New York, NY / Remote",
        "work_mode": "remote",
        "job_type": "full-time",
        "category": "Data & Analytics",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Partner with product teams to design A/B experiments, "
            "engineer predictive features, train Scikit-learn models, and communicate insights through "
            "clear visualizations. Requires fluency in Python, SQL, Pandas, NumPy, and statistics."
        ),
        "required_skills": ["Python", "SQL", "Statistics", "Pandas", "NumPy", "Machine Learning", "Scikit-learn", "Data Visualization"],
        "preferred_skills": ["Deep Learning", "PyTorch", "Apache Spark", "Docker", "GCP"],
        "min_experience_years": 2,
        "max_experience_years": 5,
        "education_requirement": "Bachelor's or Master's in Statistics, CS, or Data Science",
        "salary_min": 115000,
        "salary_max": 150000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Application Security Engineer [Sample Demo]",
        "company_name": "Helios FinTech (Demo)",
        "location": "Austin, TX",
        "work_mode": "onsite",
        "job_type": "full-time",
        "category": "Security",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Secure modern API and cloud workloads through threat modeling, "
            "OWASP reviews, JWT/OAuth architecture audits, network security hardening, and automated CI/CD "
            "security scanning. Experience with Linux, Python scripting, and cloud IAM required."
        ),
        "required_skills": ["Cybersecurity", "Network Security", "Linux", "Python", "JWT", "CI/CD"],
        "preferred_skills": ["AWS", "Docker", "Kubernetes", "Bash", "Go"],
        "min_experience_years": 2,
        "max_experience_years": 6,
        "education_requirement": "Bachelor's degree in Cybersecurity, CS, or equivalent",
        "salary_min": 118000,
        "salary_max": 155000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Full Stack Software Engineer [Sample Demo]",
        "company_name": "Helios FinTech (Demo)",
        "location": "Austin, TX / Hybrid",
        "work_mode": "hybrid",
        "job_type": "full-time",
        "category": "Software Engineering",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Build customer-facing financial intelligence dashboards and "
            "secure backend APIs using TypeScript, React, Python, FastAPI, PostgreSQL, and AWS. "
            "Contribute to architecture reviews, Redis caching, automated testing, and system reliability."
        ),
        "required_skills": ["TypeScript", "React", "Python", "FastAPI", "PostgreSQL", "REST APIs", "Git", "Docker"],
        "preferred_skills": ["AWS", "Redis", "Tailwind CSS", "CI/CD", "System Design", "JWT"],
        "min_experience_years": 2,
        "max_experience_years": 5,
        "education_requirement": "Bachelor's degree in Computer Science or equivalent",
        "salary_min": 112000,
        "salary_max": 148000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "Software Engineering Intern — Web & AI [Sample Demo]",
        "company_name": "Veridian AI Labs (Demo)",
        "location": "Remote",
        "work_mode": "remote",
        "job_type": "internship",
        "category": "AI & Machine Learning",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Hands-on internship for university students learning to ship "
            "full-stack AI web features using Python, React, JavaScript, FastAPI, Git, and NLP APIs. "
            "Work alongside mentors on data pipelines, evaluation metrics, and responsive UI components."
        ),
        "required_skills": ["Python", "JavaScript", "React", "Git", "REST APIs"],
        "preferred_skills": ["FastAPI", "TypeScript", "NLP", "Machine Learning", "MongoDB"],
        "min_experience_years": 0,
        "max_experience_years": 1,
        "education_requirement": "Currently enrolled in BS/MS Computer Science or related",
        "salary_min": 36000,
        "salary_max": 50000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "QA Automation Engineer [Sample Demo]",
        "company_name": "Orbit DevTools (Demo)",
        "location": "Remote",
        "work_mode": "remote",
        "job_type": "full-time",
        "category": "Mobile & QA",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Build resilient automated test suites with Playwright, pytest, "
            "and CI/CD workflows. Validate REST API contracts, SQL data integrity, regression coverage, "
            "and release quality across web dashboards."
        ),
        "required_skills": ["Python", "JavaScript", "Unit Testing", "End-to-End Testing", "REST APIs", "Git", "CI/CD", "SQL"],
        "preferred_skills": ["TypeScript", "Docker", "Linux", "Agile"],
        "min_experience_years": 1,
        "max_experience_years": 4,
        "education_requirement": "Bachelor's degree in CS or equivalent testing experience",
        "salary_min": 80000,
        "salary_max": 110000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
    {
        "title": "UI/UX Product Designer [Sample Demo]",
        "company_name": "Cascade Commerce (Demo)",
        "location": "Remote",
        "work_mode": "remote",
        "job_type": "full-time",
        "category": "Product & Design",
        "description": (
            "SAMPLE DEMONSTRATION LISTING: Shape design systems, interactive prototypes, and accessible "
            "workflows in Figma for modern SaaS tools. Partner closely with frontend engineers using "
            "HTML, CSS, and responsive design fundamentals."
        ),
        "required_skills": ["Figma", "Responsive Design", "HTML", "CSS"],
        "preferred_skills": ["JavaScript", "React", "Tailwind CSS", "Agile", "Product Strategy"],
        "min_experience_years": 1,
        "max_experience_years": 4,
        "education_requirement": "Bachelor's degree in Design, HCI, or strong portfolio",
        "salary_min": 85000,
        "salary_max": 118000,
        "currency": "USD",
        "apply_url": None,
        "is_sample": True,
        "source": "sample-demo",
    },
]


def seed_demo_data(db: Any) -> None:
    """Seed clearly labeled sample companies, jobs, categories, and optional demo accounts idempotently."""
    settings = get_settings()
    if not settings.seed_demo_data:
        return

    now = utc_now_iso()

    # Categories
    for name, desc in SAMPLE_CATEGORIES:
        slug = name.lower().replace(" & ", "-").replace(" ", "-")
        if not db[col.JOB_CATEGORIES].find_one({"slug": slug}):
            db[col.JOB_CATEGORIES].insert_one({
                "name": name,
                "slug": slug,
                "description": desc,
                "is_active": True,
                "created_at": now,
            })

    # Sample Companies
    company_map = {}
    for comp in SAMPLE_COMPANIES:
        existing = db[col.COMPANIES].find_one({"name": comp["name"]})
        if existing:
            company_map[comp["name"]] = str(existing["_id"])
        else:
            res = db[col.COMPANIES].insert_one({**comp, "created_at": now, "updated_at": now})
            company_map[comp["name"]] = str(res.inserted_id)

    # Sample Jobs (only insert when jobs collection is empty so admin edits aren't overwritten)
    if db[col.JOBS].count_documents({}) == 0:
        for job in SAMPLE_JOBS:
            db[col.JOBS].insert_one({
                **job,
                "company_id": company_map.get(job["company_name"]),
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            })
        logger.info("Seeded %d clearly labeled sample demo jobs.", len(SAMPLE_JOBS))

    # Demo Admin account (reads password from env/defaults in dev only)
    admin_email = settings.demo_admin_email.strip().lower()
    if not db[col.USERS].find_one({"email": admin_email}):
        db[col.USERS].insert_one({
            "full_name": "CareerIQ Administrator",
            "email": admin_email,
            "password_hash": hash_password(settings.demo_admin_password),
            "role": "admin",
            "user_category": "experienced",
            "is_active": True,
            "email_verified": True,
            "headline": "Platform Administrator",
            "bio": "Default administrator account for managing CareerIQ jobs, users, and ingestion.",
            "technical_skills": ["Python", "FastAPI", "MongoDB", "Docker", "AWS"],
            "soft_skills": ["Leadership", "Communication"],
            "preferred_job_roles": [],
            "preferred_locations": ["Remote"],
            "work_mode_preference": "remote",
            "work_experience": [],
            "projects": [],
            "certifications": [],
            "external_ai_consent": False,
            "is_demo_account": True,
            "created_at": now,
            "updated_at": now,
        })
        logger.info("Seeded demo admin account: %s", admin_email)

    # Demo Candidate account (Student / Fresher profile)
    demo_email = settings.demo_user_email.strip().lower()
    if not db[col.USERS].find_one({"email": demo_email}):
        res = db[col.USERS].insert_one({
            "full_name": "Alex Morgan (Demo)",
            "email": demo_email,
            "password_hash": hash_password(settings.demo_user_password),
            "role": "user",
            "user_category": "student",
            "is_active": True,
            "email_verified": True,
            "phone": "+1 (555) 234-5678",
            "headline": "Final-Year CS Student | Full Stack & Applied AI Enthusiast",
            "bio": "Computer Science senior passionate about React, Python APIs, semantic search, and clean product engineering.",
            "education": "B.S. in Computer Science",
            "degree": "Bachelor of Science",
            "university": "State Technical University",
            "graduation_year": 2027,
            "years_of_experience": 0.5,
            "technical_skills": ["HTML", "CSS", "JavaScript", "React", "Python", "SQL", "Git", "Tailwind CSS"],
            "soft_skills": ["Communication", "Problem Solving", "Collaboration"],
            "certifications": ["AWS Cloud Practitioner Essentials (In Progress)"],
            "work_experience": [
                {
                    "title": "Software Engineering Intern",
                    "company": "Campus Innovation Lab (Demo)",
                    "location": "Remote",
                    "start_date": "May 2026",
                    "end_date": "Aug 2026",
                    "is_current": False,
                    "description": "Built a React analytics portal and Python API reducing student advising lookup time by 35%.",
                }
            ],
            "projects": [
                {
                    "name": "StudySync Task & Notes Platform",
                    "description": "Full-stack collaborative study planner with React, Python, and SQL persistence serving 120+ classmates.",
                    "technologies": ["React", "JavaScript", "Python", "SQL"],
                    "url": "https://github.com/example/studysync",
                }
            ],
            "preferred_job_roles": ["Full Stack Developer", "Frontend Developer", "Python Developer"],
            "preferred_locations": ["Remote", "San Francisco, CA"],
            "expected_salary": 75000,
            "work_mode_preference": "remote",
            "external_ai_consent": False,
            "is_demo_account": True,
            "created_at": now,
            "updated_at": now,
        })
        db[col.NOTIFICATIONS].insert_one({
            "user_id": str(res.inserted_id),
            "title": "Demo Account Ready",
            "message": "Explore Resume Analysis, ATS Checker, Semantic Job Matching, Skill Gaps, Roadmaps, and Interview Prep with live backend data.",
            "type": "success",
            "is_read": False,
            "created_at": now,
        })
        logger.info("Seeded demo user account: %s", demo_email)
