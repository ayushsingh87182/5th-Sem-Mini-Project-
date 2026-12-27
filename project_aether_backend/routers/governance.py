"""Operator feedback and audit trail endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from database import get_db
from models import AuditLog, Feedback
from schemas import AuditEntryOut, AuditResponse, FeedbackRequest, FeedbackResponse
from services.audit_service import record_audit_event

router = APIRouter(prefix="/api", tags=["governance"])


def _iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


@router.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(body: FeedbackRequest, db: Session = Depends(get_db)):
    row = Feedback(
        item_id=body.item_id,
        label=body.label,
        comment=body.comment,
        actor="operator",
        created_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.flush()

    record_audit_event(
        db,
        actor="operator",
        action="FEEDBACK_SUBMITTED",
        payload={"feedback_id": row.id, "item_id": body.item_id, "label": body.label},
    )
    db.commit()
    db.refresh(row)
    return FeedbackResponse(
        ok=True,
        id=row.id,
        item_id=row.item_id,
        label=row.label,
        comment=row.comment,
        message="Feedback recorded.",
    )


@router.get("/audit", response_model=AuditResponse)
def get_audit_logs(db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditLog).order_by(desc(AuditLog.timestamp), desc(AuditLog.id))).all()
    return AuditResponse(
        entries=[
            AuditEntryOut(
                timestamp=_iso_utc(r.timestamp),
                actor=r.actor,
                action=r.action,
                hash=r.hash,
                signature=r.signature,
                verified=r.verified,
            )
            for r in rows
        ]
    )
