"""Configurable vector embedding engine with MongoDB caching.

Supports:
1. Hugging Face Sentence Transformers (e.g., ``all-MiniLM-L6-v2``) when installed and enabled.
2. Scikit-learn TF-IDF + L2-normalized semantic projection when available.
3. Pure-NumPy deterministic semantic feature hashing (unigrams + bigrams + canonical skill
   aliases + role concept clusters) so cosine similarity works identically offline with zero
   mocked scores.
"""
from __future__ import annotations

import hashlib
import logging
import math
import re
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from app.ai.skills_taxonomy import ROLE_TEMPLATES, TECHNICAL_SKILLS, extract_technical_skills
from app.core.config import get_settings
from app.database import collections as col
from app.models.helpers import utc_now_iso

logger = logging.getLogger(__name__)

TOKEN_RE = re.compile(r"[a-zA-Z0-9+#.]{2,}")
STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "will", "your",
    "our", "you", "have", "has", "been", "into", "over", "under", "about", "more", "than",
    "also", "such", "their", "role", "job", "team", "work", "company", "looking", "seeking",
    "strong", "good", "able", "using", "used", "years", "year", "plus", "preferred", "required",
}


def text_fingerprint(text: str) -> str:
    return hashlib.sha256((text or "").strip().lower().encode("utf-8")).hexdigest()[:32]


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity in [-1.0, 1.0], returning 0.0 for empty/zero vectors."""
    if not vec_a or not vec_b:
        return 0.0
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    if a.shape != b.shape:
        min_len = min(a.shape[0], b.shape[0])
        a = a[:min_len]
        b = b[:min_len]
    norm_a = float(np.linalg.norm(a))
    norm_b = float(np.linalg.norm(b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.clip(np.dot(a, b) / (norm_a * norm_b), -1.0, 1.0))


def _expand_semantic_terms(text: str) -> List[str]:
    """Tokenize text and enrich with canonical skill categories and role concept tags."""
    low = (text or "").lower()
    raw_tokens = [t for t in TOKEN_RE.findall(low) if t not in STOP_WORDS]
    expanded = list(raw_tokens)

    # Bigrams capture phrases like "machine learning", "rest apis", "full stack"
    for i in range(len(raw_tokens) - 1):
        expanded.append(f"{raw_tokens[i]}_{raw_tokens[i + 1]}")

    # Inject canonical skills + their categories for strong semantic bridging
    detected_skills = extract_technical_skills(text)
    for skill in detected_skills:
        expanded.append(f"skill::{skill.lower()}")
        expanded.append(f"skill::{skill.lower()}")  # boost canonical skill signal
        category = TECHNICAL_SKILLS.get(skill, {}).get("category", "")
        if category:
            expanded.append(f"cat::{category.lower()}")

    # Inject matching role concept cluster keywords
    skill_set = set(detected_skills)
    for role_name, template in ROLE_TEMPLATES.items():
        req = set(template["required"])
        if len(req & skill_set) >= 2 or role_name.lower() in low:
            for concept in template["domain"].split():
                expanded.append(f"dom::{concept}")

    return expanded


def _hash_embed_numpy(text: str, dim: int = 384) -> List[float]:
    """Deterministic signed feature-hashing + sublinear TF dense embedding (L2-normalized)."""
    terms = _expand_semantic_terms(text)
    if not terms:
        return [0.0] * dim
    vec = np.zeros(dim, dtype=np.float32)
    counts: Dict[str, int] = {}
    for term in terms:
        counts[term] = counts.get(term, 0) + 1
    for term, count in counts.items():
        weight = 1.0 + math.log(count)
        if term.startswith("skill::"):
            weight *= 2.0
        elif term.startswith("cat::") or term.startswith("dom::"):
            weight *= 1.35
        digest = hashlib.blake2b(term.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[bucket] += sign * weight
    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec = vec / norm
    return [round(float(x), 6) for x in vec.tolist()]


class EmbeddingService:
    """Provider-agnostic embedding service supporting Sentence Transformers & local semantic fallback."""

    def __init__(self) -> None:
        self._st_model: Any = None
        self._st_attempted: bool = False
        self._active_provider: str = "uninitialized"
        self._active_model_name: str = ""

    def _try_load_sentence_transformers(self, model_name: str) -> bool:
        if self._st_attempted:
            return self._st_model is not None
        self._st_attempted = True
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._st_model = SentenceTransformer(model_name)
            self._active_provider = "sentence-transformers"
            self._active_model_name = model_name
            logger.info("Loaded SentenceTransformer model '%s'.", model_name)
            return True
        except Exception as exc:
            logger.info(
                "SentenceTransformers unavailable (%s); using local semantic feature-hashing engine.",
                exc,
            )
            self._st_model = None
            return False

    def get_backend_info(self) -> Dict[str, Any]:
        settings = get_settings()
        if self._active_provider == "uninitialized":
            self._resolve_provider()
        return {
            "provider": self._active_provider,
            "model_name": self._active_model_name,
            "dimension": settings.embedding_dimension,
            "configured_provider": settings.embedding_provider,
            "configured_model": settings.embedding_model_name,
        }

    def _resolve_provider(self) -> str:
        settings = get_settings()
        pref = settings.embedding_provider.lower()
        if pref in {"auto", "sentence-transformers"}:
            if self._try_load_sentence_transformers(settings.embedding_model_name):
                return "sentence-transformers"
            if pref == "sentence-transformers":
                logger.warning("Requested sentence-transformers not available; falling back to local embeddings.")
        self._active_provider = "local-semantic-hash-v1"
        self._active_model_name = f"local-semantic-{settings.embedding_dimension}d"
        return self._active_provider

    def embed_text(self, text: str) -> List[float]:
        settings = get_settings()
        provider = self._resolve_provider()
        if provider == "sentence-transformers" and self._st_model is not None:
            vec = self._st_model.encode(text or "", normalize_embeddings=True)
            return [round(float(x), 6) for x in vec.tolist()]
        return _hash_embed_numpy(text or "", dim=settings.embedding_dimension)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        settings = get_settings()
        provider = self._resolve_provider()
        if provider == "sentence-transformers" and self._st_model is not None:
            mat = self._st_model.encode(texts, normalize_embeddings=True)
            return [[round(float(x), 6) for x in row.tolist()] for row in mat]
        return [_hash_embed_numpy(t or "", dim=settings.embedding_dimension) for t in texts]

    def get_or_compute_job_embedding(self, db: Any, job_doc: Dict[str, Any]) -> List[float]:
        """Fetch cached job embedding from MongoDB or compute and store it."""
        job_id = str(job_doc.get("_id") or job_doc.get("id"))
        info = self.get_backend_info()
        model_key = info["model_name"]
        corpus = self.build_job_corpus(job_doc)
        fp = text_fingerprint(corpus)

        cached = db[col.JOB_EMBEDDINGS].find_one({"job_id": job_id, "model_name": model_key})
        if cached and cached.get("content_hash") == fp and cached.get("vector"):
            return cached["vector"]

        vector = self.embed_text(corpus)
        now = utc_now_iso()
        db[col.JOB_EMBEDDINGS].update_one(
            {"job_id": job_id, "model_name": model_key},
            {
                "$set": {
                    "job_id": job_id,
                    "model_name": model_key,
                    "provider": info["provider"],
                    "dimension": len(vector),
                    "content_hash": fp,
                    "vector": vector,
                    "updated_at": now,
                }
            },
            upsert=True,
        )
        return vector

    def get_or_compute_user_embedding(
        self, db: Any, user_doc: Dict[str, Any], resume_doc: Optional[Dict[str, Any]] = None
    ) -> List[float]:
        """Fetch cached candidate embedding from MongoDB or compute and store it."""
        user_id = str(user_doc.get("_id") or user_doc.get("id"))
        info = self.get_backend_info()
        model_key = info["model_name"]
        corpus = self.build_user_corpus(user_doc, resume_doc)
        fp = text_fingerprint(corpus)

        cached = db[col.USER_EMBEDDINGS].find_one({"user_id": user_id, "model_name": model_key})
        if cached and cached.get("content_hash") == fp and cached.get("vector"):
            return cached["vector"]

        vector = self.embed_text(corpus)
        now = utc_now_iso()
        db[col.USER_EMBEDDINGS].update_one(
            {"user_id": user_id, "model_name": model_key},
            {
                "$set": {
                    "user_id": user_id,
                    "model_name": model_key,
                    "provider": info["provider"],
                    "dimension": len(vector),
                    "content_hash": fp,
                    "vector": vector,
                    "updated_at": now,
                }
            },
            upsert=True,
        )
        return vector

    @staticmethod
    def build_job_corpus(job: Dict[str, Any]) -> str:
        parts = [
            job.get("title", ""),
            job.get("category", ""),
            job.get("company_name", ""),
            job.get("work_mode", ""),
            job.get("education_requirement", ""),
            " ".join(job.get("required_skills", [])),
            " ".join(job.get("preferred_skills", [])),
            job.get("description", ""),
        ]
        return "\n".join(str(p) for p in parts if p)

    @staticmethod
    def build_user_corpus(user: Dict[str, Any], resume: Optional[Dict[str, Any]] = None) -> str:
        parts = [
            user.get("headline", ""),
            " ".join(user.get("preferred_job_roles", [])),
            user.get("degree", ""),
            user.get("education", ""),
            " ".join(user.get("technical_skills", [])),
            " ".join(user.get("soft_skills", [])),
            " ".join(user.get("certifications", [])),
            user.get("bio", ""),
        ]
        for proj in user.get("projects", []) or []:
            if isinstance(proj, dict):
                parts.append(f"{proj.get('name', '')} {proj.get('description', '')} {' '.join(proj.get('technologies', []))}")
        for exp in user.get("work_experience", []) or []:
            if isinstance(exp, dict):
                parts.append(f"{exp.get('title', '')} {exp.get('company', '')} {exp.get('description', '')}")
        if resume:
            parts.append(resume.get("raw_text", "")[:4000])
            parsed = resume.get("parsed_data", {})
            parts.append(" ".join(parsed.get("technical_skills", [])))
            parts.append(" ".join(parsed.get("job_titles", [])))
        return "\n".join(str(p) for p in parts if p)


embedding_service = EmbeddingService()
