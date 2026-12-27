"""Offline LLM copilot query endpoint."""
from fastapi import APIRouter, Depends
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from database import get_db
from models import Alert, AutonomyMode, Link, Prediction
from schemas import QueryRequest, QueryResponse
from services.llm_service import answer_query

router = APIRouter(prefix="/api", tags=["copilot"])


@router.post("/query", response_model=QueryResponse)
def query_copilot(body: QueryRequest, db: Session = Depends(get_db)):
    alerts = db.scalars(
        select(Alert).where(Alert.status == "OPEN").order_by(desc(Alert.timestamp)).limit(5)
    ).all()
    links = db.scalars(select(Link).order_by(asc(Link.id))).all()
    latest_predictions = []
    for link in links:
        pred = db.scalar(
            select(Prediction)
            .where(Prediction.link_id == link.id)
            .order_by(desc(Prediction.generated_at), desc(Prediction.id))
            .limit(1)
        )
        if pred is not None:
            latest_predictions.append(
                {
                    "link_id": pred.link_id,
                    "fault_class": pred.fault_class,
                    "p15": pred.p15,
                    "p30": pred.p30,
                    "anomaly_score": pred.anomaly_score,
                }
            )
    state = db.scalar(select(AutonomyMode).order_by(desc(AutonomyMode.id)).limit(1))

    context = {
        "alerts": [
            {
                "id": a.id,
                "link_id": a.link_id,
                "anomaly_type": a.anomaly_type,
                "severity": a.severity,
                "anomaly_score": a.anomaly_score,
            }
            for a in alerts
        ],
        "predictions": latest_predictions,
        "autonomy": {
            "mode": state.mode if state else "RECOMMEND_ONLY",
            "corroborator_verdict": state.corroborator_verdict if state else "UNKNOWN",
            "safety_trip": state.safety_trip if state else False,
        },
    }
    return QueryResponse(**answer_query(body.question, context))
