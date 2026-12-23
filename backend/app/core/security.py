"""Cryptographic security helpers: password hashing, JWT tokens, and RBAC checks.

Uses Argon2id via ``argon2-cffi`` when available, with Python stdlib ``hashlib.scrypt``
(memory-hard KDF recommended by OWASP) as a fallback so password security is never degraded.
Uses ``PyJWT`` when installed, with a strict RFC-7519 HS256 JWT implementation as a fallback.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError

try:
    from argon2 import PasswordHasher  # type: ignore
    from argon2.exceptions import VerifyMismatchError, InvalidHashError  # type: ignore

    _argon2_hasher: Optional[PasswordHasher] = PasswordHasher(
        time_cost=2, memory_cost=65536, parallelism=2
    )
except ImportError:  # pragma: no cover - fallback path
    _argon2_hasher = None

try:
    import jwt as pyjwt  # type: ignore
except ImportError:  # pragma: no cover - fallback path
    pyjwt = None


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id (or scrypt fallback)."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if _argon2_hasher is not None:
        return _argon2_hasher.hash(password)
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return (
        "scrypt$16384$8$1$"
        f"{base64.b64encode(salt).decode('ascii')}$"
        f"{base64.b64encode(derived).decode('ascii')}"
    )


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id or scrypt hash."""
    if not password or not password_hash:
        return False
    if password_hash.startswith("$argon2"):
        if _argon2_hasher is None:
            return False
        try:
            return _argon2_hasher.verify(password_hash, password)
        except (VerifyMismatchError, InvalidHashError):
            return False
    if password_hash.startswith("scrypt$"):
        parts = password_hash.split("$")
        if len(parts) != 6:
            return False
        _, n_str, r_str, p_str, salt_b64, hash_b64 = parts
        try:
            salt = base64.b64decode(salt_b64)
            expected = base64.b64decode(hash_b64)
            derived = hashlib.scrypt(
                password.encode("utf-8"),
                salt=salt,
                n=int(n_str),
                r=int(r_str),
                p=int(p_str),
                dklen=len(expected),
            )
            return hmac.compare_digest(derived, expected)
        except Exception:
            return False
    return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode((segment + padding).encode("ascii"))


def _encode_jwt_hs256(payload: Dict[str, Any], secret: str) -> str:
    if pyjwt is not None:
        return pyjwt.encode(payload, secret, algorithm="HS256")
    header = {"alg": "HS256", "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def _decode_jwt_hs256(token: str, secret: str) -> Dict[str, Any]:
    if pyjwt is not None:
        try:
            return pyjwt.decode(token, secret, algorithms=["HS256"])
        except Exception as exc:
            raise UnauthorizedError(f"Invalid or expired token: {exc}") from exc

    parts = token.split(".")
    if len(parts) != 3:
        raise UnauthorizedError("Malformed token.")
    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        if header.get("alg") != "HS256":
            raise UnauthorizedError("Unsupported token algorithm.")
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            raise UnauthorizedError("Invalid token signature.")
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except UnauthorizedError:
        raise
    except Exception as exc:
        raise UnauthorizedError("Invalid token payload.") from exc

    exp = payload.get("exp")
    if exp is not None:
        now_ts = int(datetime.now(timezone.utc).timestamp())
        if now_ts >= int(exp):
            raise UnauthorizedError("Token has expired.")
    return payload


def create_token_pair(user_id: str, email: str, role: str) -> Tuple[str, str, str, int]:
    """Create access and refresh JWTs. Returns (access_token, refresh_token, refresh_jti, expires_in_sec)."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    access_ttl = timedelta(minutes=settings.access_token_expire_minutes)
    refresh_ttl = timedelta(days=settings.refresh_token_expire_days)
    access_jti = secrets.token_urlsafe(16)
    refresh_jti = secrets.token_urlsafe(16)

    access_payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": "access",
        "jti": access_jti,
        "iat": int(now.timestamp()),
        "exp": int((now + access_ttl).timestamp()),
    }
    refresh_payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": "refresh",
        "jti": refresh_jti,
        "iat": int(now.timestamp()),
        "exp": int((now + refresh_ttl).timestamp()),
    }
    access_token = _encode_jwt_hs256(access_payload, settings.jwt_secret_key)
    refresh_token = _encode_jwt_hs256(refresh_payload, settings.jwt_secret_key)
    return access_token, refresh_token, refresh_jti, int(access_ttl.total_seconds())


def decode_token(token: str, expected_type: Optional[str] = None) -> Dict[str, Any]:
    """Decode and validate a CareerIQ JWT token."""
    settings = get_settings()
    payload = _decode_jwt_hs256(token, settings.jwt_secret_key)
    if expected_type and payload.get("type") != expected_type:
        raise UnauthorizedError(f"Expected {expected_type} token.")
    if not payload.get("sub"):
        raise UnauthorizedError("Token missing subject claim.")
    return payload


def generate_secure_token() -> str:
    """Generate a URL-safe random token for password reset or email verification."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Store SHA-256 hashes of opaque reset/verification/refresh tokens, never plaintext."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_password_hasher_name() -> str:
    return "argon2id" if _argon2_hasher is not None else "scrypt"
