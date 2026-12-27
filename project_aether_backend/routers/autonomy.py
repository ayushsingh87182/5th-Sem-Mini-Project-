"""Autonomy mode, corroborator state, and recommendation endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from database import get_db
from models import AutonomyMode, Recommendation
from schemas import (
    AutonomyModeRequest,
    AutonomyStateResponse,
    RecommendationDecisionRequest,
    RecommendationDecisionResponse,
    RecommendationOut,
    RecommendationsResponse,
)
from services.audit_service import record_audit_event

router = APIRouter(prefix="/api", tags=["autonomy"])


def _iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _get_or_create_autonomy_state(db: Session) -> AutonomyMode:
    state = db.scalar(select(AutonomyMode).order_by(desc(AutonomyMode.id)).limit(1))
    if state is None:
        state = AutonomyMode(
            id=1,
            mode="RECOMMEND_ONLY",
            corroborator_verdict="AGREE",
            safety_trip=False,
            reason="Predictive and corroborator signals agree.",
            policy="RECOMMEND_ONLY during uncertain or safety-trip conditions.",
            updated_by="system",
        )
        db.add(state)
        db.commit()
        db.refresh(state)
    return state


@router.get("/autonomy/state", response_model=AutonomyStateResponse)
def get_autonomy_state(db: Session = Depends(get_db)):
    state = _get_or_create_autonomy_state(db)
    return AutonomyStateResponse(
        mode=state.mode,
        corroborator_verdict=state.corroborator_verdict,
        safety_trip=state.safety_trip,
        reason=state.reason,
        policy=state.policy,
    )


@router.post("/autonomy/mode", response_model=AutonomyStateResponse)
def set_autonomy_mode(body: AutonomyModeRequest, db: Session = Depends(get_db)):
    state = _get_or_create_autonomy_state(db)
    previous_mode = state.mode
    state.mode = body.mode
    state.updated_by = "operator"
    state.updated_at = datetime.now(timezone.utc)

    record_audit_event(
        db,
        actor="operator",
        action="MODE_SET",
        payload={"previous_mode": previous_mode, "mode": body.mode},
    )
    db.commit()
    db.refresh(state)
    return AutonomyStateResponse(
        mode=state.mode,
        corroborator_verdict=state.corroborator_verdict,
        safety_trip=state.safety_trip,
        reason=state.reason,
        policy=state.policy,
    )


@router.get("/recommendations", response_model=RecommendationsResponse)
def list_recommendations(
    include_decided: bool = Query(False),
    db: Session = Depends(get_db),
):
    stmt = select(Recommendation).order_by(desc(Recommendation.created_at))
    if not include_decided:
        stmt = stmt.where(Recommendation.status == "PENDING")
    rows = db.scalars(stmt).all()
    return RecommendationsResponse(
        recommendations=[
            RecommendationOut(
                id=r.id,
                action=r.action,
                confidence=r.confidence,
                link_id=r.link_id,
                alert_id=r.alert_id,
                status=r.status,
                created_at=_iso_utc(r.created_at),
            )
            for r in rows
        ]
    )


@router.post("/recommendations/{item_id}/decision", response_model=RecommendationDecisionResponse)
def decide_recommendation(
    item_id: str,
    body: RecommendationDecisionRequest,
    db: Session = Depends(get_db),
):
    rec = db.get(Recommendation, item_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Recommendation '{item_id}' not found.")

    rec.status = "APPROVED" if body.decision == "approve" else "REJECTED"
    rec.decision_by = "operator"
    rec.decided_at = datetime.now(timezone.utc)

    record_audit_event(
        db,
        actor="operator",
        action="RECOMMENDATION_DECISION",
        payload={"recommendation_id": rec.id, "decision": body.decision, "status": rec.status},
    )
    db.commit()
    return RecommendationDecisionResponse(
        ok=True,
        id=rec.id,
        decision=body.decision,
        status=rec.status,
        message=f"Recommendation {body.decision}d.",
    )
