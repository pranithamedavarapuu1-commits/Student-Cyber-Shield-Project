import base64
import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, Tuple

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

_EPHEMERAL_FALLBACK_MASTER_KEY: bytes | None = None


def _get_master_key() -> bytes:
    """Retrieve 32-byte master key from environment (separate from database)."""
    global _EPHEMERAL_FALLBACK_MASTER_KEY
    settings = get_settings()
    raw = (settings.FILE_ENCRYPTION_MASTER_KEY or "").strip()
    if raw:
        try:
            padded = raw + "=" * (-len(raw) % 4)
            decoded = base64.urlsafe_b64decode(padded.encode("utf-8"))
            if len(decoded) == 32:
                return decoded
        except Exception:
            pass
        return hashlib.sha256(raw.encode("utf-8")).digest()

    # Fallback derived from JWT_SECRET_KEY in dev/test only (never stored in DB)
    if settings.JWT_SECRET_KEY and "insecure" not in settings.JWT_SECRET_KEY:
        return hashlib.sha256(f"scs-master:{settings.JWT_SECRET_KEY}".encode("utf-8")).digest()

    if _EPHEMERAL_FALLBACK_MASTER_KEY is None:
        _EPHEMERAL_FALLBACK_MASTER_KEY = os.urandom(32)
    return _EPHEMERAL_FALLBACK_MASTER_KEY


def _ensure_vault_dir() -> Path:
    settings = get_settings()
    vault = Path(settings.ENCRYPTED_STORAGE_DIR)
    vault.mkdir(parents=True, exist_ok=True)
    return vault


def encrypt_and_store_secure_ai_file(
    user_id: int,
    filename: str,
    plaintext_bytes: bytes,
) -> Dict[str, Any]:
    """Mode A (Secure AI Analysis): AES-256-GCM at rest with per-file DEK wrapped by Master Key.

    Keys are managed separately from the database (Master Key in environment).
    Encrypted ciphertext is persisted in PostgreSQL (database backend) or disk vault.
    """
    settings = get_settings()
    dek = os.urandom(32)
    file_nonce = os.urandom(12)
    aad = f"user:{user_id}:file:{filename}:mode:secure_ai".encode("utf-8")

    aes_file = AESGCM(dek)
    ciphertext = aes_file.encrypt(file_nonce, plaintext_bytes, aad)

    # Wrap DEK with Master Key (AES-256-GCM)
    master_key = _get_master_key()
    wrap_nonce = os.urandom(12)
    aes_wrap = AESGCM(master_key)
    wrapped_dek_bytes = aes_wrap.encrypt(wrap_nonce, dek, f"user:{user_id}:dek".encode("utf-8"))

    if settings.STORAGE_BACKEND == "local_disk":
        vault = _ensure_vault_dir()
        file_id = f"{uuid.uuid4().hex}.enc"
        storage_path = vault / file_id
        storage_path.write_bytes(ciphertext)
        path_str = str(storage_path)
        db_blob = None
    else:
        path_str = f"db://encrypted_vault/{uuid.uuid4().hex}.enc"
        db_blob = ciphertext

    return {
        "storage_path": path_str,
        "encrypted_ciphertext": db_blob,
        "sha256_hash": hashlib.sha256(plaintext_bytes).hexdigest(),
        "encryption_algo": "AES-256-GCM",
        "iv_nonce": base64.b64encode(file_nonce).decode("utf-8"),
        "wrapped_dek": base64.b64encode(wrap_nonce + wrapped_dek_bytes).decode("utf-8"),
    }


def decrypt_secure_ai_file(
    user_id: int,
    filename: str,
    storage_path: str,
    iv_nonce_b64: str,
    wrapped_dek_b64: str | None,
    privacy_mode: str,
    encrypted_ciphertext: bytes | None = None,
) -> bytes:
    """Authorized decryption for Mode A documents only. Mode B cannot be decrypted by server."""
    if privacy_mode == "strict_e2ee" or not wrapped_dek_b64:
        raise PermissionError(
            "Strict End-to-End Encrypted document cannot be decrypted by the server. "
            "Decryption key remains exclusively on the user's device."
        )

    if encrypted_ciphertext is not None:
        ciphertext = encrypted_ciphertext
    else:
        path = Path(storage_path)
        if not path.exists():
            raise FileNotFoundError("Encrypted document blob not found.")
        ciphertext = path.read_bytes()

    file_nonce = base64.b64decode(iv_nonce_b64)
    wrapped_blob = base64.b64decode(wrapped_dek_b64)
    wrap_nonce, wrapped_dek_bytes = wrapped_blob[:12], wrapped_blob[12:]

    master_key = _get_master_key()
    dek = AESGCM(master_key).decrypt(wrap_nonce, wrapped_dek_bytes, f"user:{user_id}:dek".encode("utf-8"))
    aad = f"user:{user_id}:file:{filename}:mode:secure_ai".encode("utf-8")
    return AESGCM(dek).decrypt(file_nonce, ciphertext, aad)


def store_strict_e2ee_ciphertext(
    user_id: int,
    ciphertext_bytes: bytes,
    iv_nonce_b64: str,
) -> Dict[str, Any]:
    """Mode B (Strict E2EE): Store client-encrypted ciphertext only. Server has ZERO keys."""
    settings = get_settings()
    if settings.STORAGE_BACKEND == "local_disk":
        vault = _ensure_vault_dir()
        file_id = f"e2ee_{uuid.uuid4().hex}.enc"
        storage_path = vault / file_id
        storage_path.write_bytes(ciphertext_bytes)
        path_str = str(storage_path)
        db_blob = None
    else:
        path_str = f"db://encrypted_vault/e2ee_{uuid.uuid4().hex}.enc"
        db_blob = ciphertext_bytes

    return {
        "storage_path": path_str,
        "encrypted_ciphertext": db_blob,
        "sha256_hash": hashlib.sha256(ciphertext_bytes).hexdigest(),
        "encryption_algo": "AES-256-GCM+X25519/HKDF-SHA256",
        "iv_nonce": iv_nonce_b64,
    }


def read_encrypted_blob_raw(storage_path: str, encrypted_ciphertext: bytes | None = None) -> bytes:
    if encrypted_ciphertext is not None:
        return encrypted_ciphertext
    path = Path(storage_path)
    if not path.exists():
        raise FileNotFoundError("Encrypted document blob not found.")
    return path.read_bytes()


def secure_delete_file(storage_path: str) -> None:
    """Overwrite encrypted blob with zeros before removing from disk."""
    path = Path(storage_path)
    if path.exists() and path.is_file():
        try:
            size = path.stat().st_size
            with path.open("r+b") as f:
                f.write(b"\x00" * size)
                f.flush()
                os.fsync(f.fileno())
        finally:
            path.unlink(missing_ok=True)


def encrypt_report_json(user_id: int, report_id: int, payload: Dict[str, Any]) -> Dict[str, str]:
    """Encrypt generated report JSON at rest with AES-256-GCM + wrapped DEK."""
    raw_json = json.dumps(payload, default=str).encode("utf-8")
    dek = os.urandom(32)
    nonce = os.urandom(12)
    aad = f"user:{user_id}:report:{report_id}".encode("utf-8")
    ciphertext = AESGCM(dek).encrypt(nonce, raw_json, aad)

    master_key = _get_master_key()
    wrap_nonce = os.urandom(12)
    wrapped_dek = AESGCM(master_key).encrypt(wrap_nonce, dek, f"user:{user_id}:report-dek".encode("utf-8"))

    return {
        "encryption_algo": "AES-256-GCM",
        "iv_nonce": base64.b64encode(nonce).decode("utf-8"),
        "wrapped_dek": base64.b64encode(wrap_nonce + wrapped_dek).decode("utf-8"),
        "ciphertext_b64": base64.b64encode(ciphertext).decode("utf-8"),
    }


def decrypt_report_json(
    user_id: int,
    report_id: int,
    iv_nonce_b64: str,
    wrapped_dek_b64: str,
    ciphertext_b64: str,
) -> Dict[str, Any]:
    nonce = base64.b64decode(iv_nonce_b64)
    ciphertext = base64.b64decode(ciphertext_b64)
    wrapped_blob = base64.b64decode(wrapped_dek_b64)
    wrap_nonce, wrapped_dek = wrapped_blob[:12], wrapped_blob[12:]

    master_key = _get_master_key()
    dek = AESGCM(master_key).decrypt(wrap_nonce, wrapped_dek, f"user:{user_id}:report-dek".encode("utf-8"))
    aad = f"user:{user_id}:report:{report_id}".encode("utf-8")
    plaintext = AESGCM(dek).decrypt(nonce, ciphertext, aad)
    return json.loads(plaintext.decode("utf-8"))
