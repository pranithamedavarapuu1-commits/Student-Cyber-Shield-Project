from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.tables import AuditLog


def record_audit_log(
    db: Session,
    action: str,
    user_id: Optional[int] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    status_str: str = "success",
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Write a non-sensitive security audit log entry."""
    entry = AuditLog(
        user_id=user_id,
        action=action,
        ip_address=ip_address,
        user_agent=(user_agent[:255] if user_agent else None),
        status=status_str,
        details=details or {},
    )
    db.add(entry)
    db.flush()
    return entry
