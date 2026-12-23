"""Health check and AI capability metadata routes."""
from __future__ import annotations

from fastapi import APIRouter

from app.ai.embeddings import embedding_service
from app.ai.llm_provider import llm_provider
from app.ai.skills_taxonomy import list_supported_roles
from app.core.config import get_settings
from app.core.security import get_password_hasher_name
from app.database.mongo import db_manager

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    settings = get_settings()
    return {
        "success": True,
        "data": {
            "status": "ok",
            "app": settings.app_name,
            "environment": settings.app_env,
            "database": db_manager.health(),
            "embeddings": embedding_service.get_backend_info(),
            "llm": llm_provider.status(),
            "password_hasher": get_password_hasher_name(),
            "supported_roles_count": len(list_supported_roles()),
        },
    }
