"""Secure file upload validation, magic-byte inspection, and local storage service."""
from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path
from typing import Dict

from app.core.config import get_settings
from app.core.exceptions import ValidationAppError

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "resume.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned[:120] or "resume.pdf"


def validate_upload(filename: str, content: bytes) -> Dict[str, str]:
    """Validate file extension, size limit, and magic-byte signature to reject malicious files."""
    settings = get_settings()
    if not filename:
        raise ValidationAppError("Filename is required.")
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationAppError(
            "Unsupported file format. Only PDF, DOCX, and TXT resumes are allowed.",
            details={"allowed_extensions": sorted(ALLOWED_EXTENSIONS)},
        )
    if not content:
        raise ValidationAppError("Uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise ValidationAppError(
            f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB."
        )

    # Magic-byte checks prevent spoofed executables renamed to .pdf / .docx
    if ext == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise ValidationAppError("File content does not match a valid PDF signature.")
        mime = "application/pdf"
    elif ext == ".docx":
        if not content.startswith(b"PK\x03\x04"):
            raise ValidationAppError("File content does not match a valid DOCX archive signature.")
        mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        if b"\x00" in content[:1024]:
            raise ValidationAppError("Binary content is not allowed in TXT uploads.")
        mime = "text/plain"

    return {"safe_filename": safe_name, "extension": ext, "content_type": mime}


def store_user_file(user_id: str, safe_filename: str, content: bytes) -> Dict[str, str]:
    """Store uploaded file outside webroot using a UUID storage key and SHA-256 checksum."""
    settings = get_settings()
    user_dir = Path(settings.upload_dir) / re.sub(r"[^A-Za-z0-9_-]", "", user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(safe_filename).suffix.lower()
    stored_name = f"{uuid.uuid4().hex}{ext}"
    target = (user_dir / stored_name).resolve()
    # Prevent path traversal
    if not str(target).startswith(str(user_dir.resolve())):
        raise ValidationAppError("Invalid storage path detected.")
    target.write_bytes(content)
    return {
        "storage_key": f"{user_id}/{stored_name}",
        "sha256": hashlib.sha256(content).hexdigest(),
        "size_bytes": str(len(content)),
    }


def delete_stored_file(storage_key: str) -> None:
    if not storage_key:
        return
    settings = get_settings()
    root = Path(settings.upload_dir).resolve()
    candidate = (root / storage_key).resolve()
    if str(candidate).startswith(str(root)) and candidate.is_file():
        try:
            candidate.unlink()
        except OSError:
            pass
