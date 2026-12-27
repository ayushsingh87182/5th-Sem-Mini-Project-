"""Alerts, ACP inspection, predictions, attention heatmap, and twin simulation endpoints."""
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from database import get_db
from models import Alert, Link, Prediction, TelemetrySample
from schemas import (
    AlertOut,
    AlertsResponse,
    AttentionResponse,
    PredictionOut,
    PredictionsResponse,
    TwinSimulateRequest,
    TwinSimulateResponse,
)
from services.audit_service import record_audit_event
from services.ml_service import get_attention_matrix, simulate_twin_scenario

router = APIRouter(prefix="/api", tags=["intelligence"])


def _iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


@router.get("/alerts", response_model=AlertsResponse)
def get_alerts(db: Session = Depends(get_db)):
    rows = db.scalars(select(Alert).order_by(desc(Alert.timestamp))).all()
    return AlertsResponse(
        alerts=[
            AlertOut(
                id=a.id,
                timestamp=_iso_utc(a.timestamp),
                link_id=a.link_id,
                anomaly_type=a.anomaly_type,
                severity=a.severity,
                anomaly_score=a.anomaly_score,
                status=a.status,
            )
            for a in rows
        ]
    )


@router.get("/acp/{acp_id}")
def get_acp(acp_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    alert = db.get(Alert, acp_id)
    if alert is None:
        raise HTTPException(status_code=404, detail=f"ACP '{acp_id}' not found.")
    if alert.acp_payload:
        packet = dict(alert.acp_payload)
        packet.setdefault("id", alert.id)
        return packet
    return {
        "id": alert.id,
        "timestamp": _iso_utc(alert.timestamp),
        "link_id": alert.link_id,
        "anomaly_type": alert.anomaly_type,
        "severity": alert.severity,
        "anomaly_score": alert.anomaly_score,
        "status": alert.status,
        "note": "Detailed ACP context has not been populated yet.",
    }


@router.get("/predictions", response_model=PredictionsResponse)
def get_predictions(db: Session = Depends(get_db)):
    links = db.scalars(select(Link).order_by(asc(Link.id))).all()
    items: list[PredictionOut] = []
    for link in links:
        pred = db.scalar(
            select(Prediction)
            .where(Prediction.link_id == link.id)
            .order_by(desc(Prediction.generated_at), desc(Prediction.id))
            .limit(1)
        )
        if pred is not None:
            history = pred.history if isinstance(pred.history, list) else []
            items.append(
                PredictionOut(
                    link_id=pred.link_id,
                    anomaly_score=pred.anomaly_score,
                    fault_class=pred.fault_class,
                    confidence=pred.confidence,
                    ttf_seconds=pred.ttf_seconds,
                    p15=pred.p15,
                    p30=pred.p30,
                    risk_level=pred.risk_level,
                    history=history,
                )
            )
    return PredictionsResponse(predictions=items)


@router.get("/attention/{link_id}", response_model=AttentionResponse)
def get_attention(link_id: str, db: Session = Depends(get_db)):
    link = db.get(Link, link_id)
    if link is None:
        raise HTTPException(status_code=404, detail=f"Link '{link_id}' not found.")
    sample = db.scalar(
        select(TelemetrySample)
        .where(TelemetrySample.link_id == link_id)
        .order_by(desc(TelemetrySample.timestamp), desc(TelemetrySample.id))
        .limit(1)
    )
    latest_metrics = (
        {
            "bandwidth_mbps": sample.bandwidth_mbps,
            "latency_ms": sample.latency_ms,
            "packet_loss_pct": sample.packet_loss_pct,
            "jitter_ms": sample.jitter_ms,
        }
        if sample is not None
        else None
    )
    return AttentionResponse(**get_attention_matrix(link_id, latest_metrics))


@router.post("/twin/simulate", response_model=TwinSimulateResponse)
def twin_simulate(body: TwinSimulateRequest, db: Session = Depends(get_db)):
    link = db.get(Link, body.link_id)
    if link is None:
        raise HTTPException(status_code=404, detail=f"Link '{body.link_id}' not found.")
    sample = db.scalar(
        select(TelemetrySample)
        .where(TelemetrySample.link_id == body.link_id)
        .order_by(desc(TelemetrySample.timestamp), desc(TelemetrySample.id))
        .limit(1)
    )
    baseline = (
        {
            "bandwidth_mbps": sample.bandwidth_mbps,
            "latency_ms": sample.latency_ms,
            "packet_loss_pct": sample.packet_loss_pct,
            "jitter_ms": sample.jitter_ms,
        }
        if sample is not None
        else None
    )
    sim_result = simulate_twin_scenario(body.scenario, body.link_id, baseline)
    record_audit_event(
        db,
        actor="operator",
        action="TWIN_SIMULATE",
        payload={"scenario": body.scenario, "link_id": body.link_id},
    )
    db.commit()
    return TwinSimulateResponse(
        ok=True,
        scenario=body.scenario,
        link_id=body.link_id,
        projected_health=sim_result["projected_health"],
        predicted_metrics=sim_result["predicted_metrics"],
        summary=sim_result["summary"],
        placeholder=True,
    )
