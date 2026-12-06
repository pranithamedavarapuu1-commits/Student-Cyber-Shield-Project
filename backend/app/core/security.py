import hashlib
import hmac
import html
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings

_password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
)

PASSWORD_REGEX = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,128}$"
)
MOBILE_REGEX = re.compile(r"^\+?[1-9]\d{9,14}$")


def hash_password(password: str) -> str:
    """Hash a plaintext password with Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def validate_password_strength(password: str) -> Optional[str]:
    """Return an error string if password does not meet complexity rules."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not PASSWORD_REGEX.match(password):
        return (
            "Password must include uppercase, lowercase, a digit, "
            "and a special character."
        )
    return None


def normalize_mobile(mobile: str) -> str:
    """Normalize mobile number by stripping spaces, dashes, and parentheses."""
    cleaned = re.sub(r"[\s\-()]+", "", mobile.strip())
    if cleaned.isdigit() and len(cleaned) == 10:
        cleaned = f"+91{cleaned}"
    return cleaned


def is_valid_mobile(mobile: str) -> bool:
    return bool(MOBILE_REGEX.match(normalize_mobile(mobile)))


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit OTP."""
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp_code(otp: str, target: str, purpose: str) -> str:
    """Compute keyed HMAC-SHA256 hash of OTP bound to target and purpose."""
    settings = get_settings()
    msg = f"{purpose}:{target.lower().strip()}:{otp.strip()}".encode("utf-8")
    key = settings.JWT_SECRET_KEY.encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def verify_otp_hash(otp: str, target: str, purpose: str, stored_hash: str) -> bool:
    """Constant-time OTP hash verification."""
    candidate = hash_otp_code(otp, target, purpose)
    return hmac.compare_digest(candidate, stored_hash)


def sanitize_text(value: Optional[str], max_length: int = 15000) -> str:
    """Strip null bytes and normalize whitespace safely without altering meaning."""
    if not value:
        return ""
    cleaned = value.replace("\x00", "").strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned


def escape_html_text(value: Optional[str]) -> str:
    """Escape HTML characters for safe display or PDF rendering."""
    if not value:
        return ""
    return html.escape(value, quote=True)


def create_jwt_token(
    subject: str,
    role: str,
    token_type: str = "access",
    expires_delta: Optional[timedelta] = None,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    """Create a signed JWT token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if expires_delta is None:
        if token_type == "refresh":
            expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        else:
            expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_jwt_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token."""
    settings = get_settings()
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
