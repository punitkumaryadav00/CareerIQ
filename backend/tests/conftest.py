"""Shared pytest fixtures for CareerIQ backend tests."""
from __future__ import annotations

import os
import pytest

os.environ["ALLOW_LOCAL_MONGO_FALLBACK"] = "true"
os.environ["SEED_DEMO_DATA"] = "true"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-characters-long-careeriq"
os.environ["APP_ENV"] = "test"

from app.core.config import get_settings
from app.database.mongo import db_manager
from app.database.seed import seed_demo_data


@pytest.fixture
def isolated_db():
    """Fresh in-memory MongoDB-compatible database with demo seed data."""
    get_settings.cache_clear()
    db = db_manager.connect(force_local=True, local_persist=False, local_path=None)
    seed_demo_data(db)
    yield db
    db_manager.disconnect()


SAMPLE_RESUME_TEXT = """
Alex Rivera
alex.rivera@example.com | (555) 890-1234
https://github.com/alexrivera | https://linkedin.com/in/alexrivera

Summary
Full Stack Developer and Computer Science graduate with hands-on experience building scalable React, Python, FastAPI, and MongoDB web applications.

Education
Bachelor of Science in Computer Science
State Technical University, 2025

Skills
Python, FastAPI, JavaScript, TypeScript, React, HTML, CSS, SQL, PostgreSQL, MongoDB, Docker, Git, REST APIs, Tailwind CSS, Communication, Problem Solving

Experience
Software Engineering Intern — Campus Innovation Lab (2024 - 2025)
- Built a React and FastAPI portal serving 450+ students and reduced search latency by 38%.
- Designed MongoDB indexing strategies improving query throughput by 2.5x.
- Automated unit testing with pytest in GitHub Actions CI/CD workflows.

Projects
Career Tracker SaaS
- Engineered a full-stack web application using React, TypeScript, Python, and PostgreSQL with JWT authentication.
- Deployed containerized services using Docker for 120+ beta users.

Certifications
AWS Certified Cloud Practitioner
"""
