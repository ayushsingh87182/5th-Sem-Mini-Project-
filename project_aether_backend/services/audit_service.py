"""Audit log helper with hash chaining (signature signing is a placeholder)."""
from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from models import AuditLog


def compute_entry_hash(actor: str, action: str, payload: dict[str, Any], prev_hash: Optional[str]) -> str:
    """Compute a deterministic SHA-256 hash linking to the previous audit entry."""
    canonical = json.dumps(
        {"actor": actor, "action": action, "payload": payload, "prev_hash": prev_hash},
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def sign_hash(entry_hash: str) -> tuple[str, bool]:
    """Placeholder for Ed25519 signing. Returns (signature, verified)."""
    # Replace with real local Ed25519 key signing + verification when keys are configured.
    return f"PLACEHOLDER-SIGNATURE:{entry_hash[:16]}", False


def record_audit_event(
    db: Session,
    actor: str,
    action: str,
    payload: Optional[dict[str, Any]] = None,
) -> AuditLog:
    """Append a hash-chained audit event within the caller's database session."""
    latest = db.scalar(select(AuditLog).order_by(desc(AuditLog.id)).limit(1))
    prev_hash = latest.hash if latest else None
    event_payload = payload or {}
    entry_hash = compute_entry_hash(actor, action, event_payload, prev_hash)
    signature, verified = sign_hash(entry_hash)

    entry = AuditLog(
        timestamp=datetime.now(timezone.utc),
        actor=actor,
        action=action,
        payload=event_payload,
        prev_hash=prev_hash,
        hash=entry_hash,
        signature=signature,
        verified=verified,
    )
    db.add(entry)
    return entry
