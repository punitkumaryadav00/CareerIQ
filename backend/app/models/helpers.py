"""MongoDB document helpers supporting both PyMongo ObjectId and local fallback IDs."""
from __future__ import annotations

import secrets
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

try:
    from bson import ObjectId as BsonObjectId  # type: ignore
except ImportError:  # pragma: no cover - fallback when pymongo is not installed
    BsonObjectId = None


def generate_object_id() -> str:
    """Generate a valid 24-hex-char MongoDB ObjectId string."""
    if BsonObjectId is not None:
        return str(BsonObjectId())
    ts_hex = f"{int(time.time()):08x}"
    rand_hex = secrets.token_hex(8)
    return ts_hex + rand_hex


def is_valid_object_id(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 24:
        return False
    try:
        int(value, 16)
        return True
    except ValueError:
        return False


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def serialize_doc(doc: Dict[str, Any] | None) -> Dict[str, Any] | None:
    """Convert MongoDB document `_id` and nested ObjectIds/datetimes into JSON-safe values."""
    if doc is None:
        return None
    result: Dict[str, Any] = {}
    for key, value in doc.items():
        if key == "_id":
            result["id"] = str(value)
        elif key in {"password_hash", "token_hash"}:
            continue
        else:
            result[key] = _serialize_value(value)
    return result


def serialize_docs(docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [item for d in docs if (item := serialize_doc(d)) is not None]


def _serialize_value(value: Any) -> Any:
    if BsonObjectId is not None and isinstance(value, BsonObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _serialize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_serialize_value(v) for v in value]
    return value


def calculate_profile_completion(user: Dict[str, Any]) -> int:
    """Compute transparent profile completion percentage from real populated fields."""
    checks = [
        bool(user.get("full_name")),
        bool(user.get("email")),
        bool(user.get("phone")),
        bool(user.get("user_category")),
        bool(user.get("education") or user.get("degree")),
        bool(user.get("university")),
        bool(user.get("graduation_year")),
        bool(user.get("technical_skills")),
        bool(user.get("soft_skills")),
        bool(user.get("preferred_job_roles")),
        bool(user.get("preferred_locations")),
        bool(user.get("work_mode_preference")),
        bool(user.get("work_experience") or user.get("projects")),
        bool(user.get("certifications") or user.get("expected_salary")),
    ]
    return round((sum(checks) / len(checks)) * 100)
