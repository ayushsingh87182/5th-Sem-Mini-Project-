"""Topology and telemetry endpoints."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from database import get_db
from models import Link, Node, TelemetrySample
from schemas import (
    LinkOut,
    NodeOut,
    TelemetryHistoryResponse,
    TelemetryLatestItem,
    TelemetryLatestResponse,
    TelemetryPoint,
    TopologyResponse,
)

router = APIRouter(prefix="/api", tags=["telemetry"])


def _iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


@router.get("/topology", response_model=TopologyResponse)
def get_topology(db: Session = Depends(get_db)):
    nodes = db.scalars(select(Node).order_by(asc(Node.id))).all()
    links = db.scalars(select(Link).order_by(asc(Link.id))).all()
    return TopologyResponse(
        nodes=[NodeOut(id=n.id, label=n.label, role=n.role) for n in nodes],
        links=[
            LinkOut(
                id=link.id,
                source=link.source_node_id,
                target=link.target_node_id,
                health=link.health,
                utilization_pct=link.utilization_pct,
                rerouted=link.rerouted,
                qos_throttled=link.qos_throttled,
            )
            for link in links
        ],
    )


@router.get("/telemetry/latest", response_model=TelemetryLatestResponse)
def get_telemetry_latest(db: Session = Depends(get_db)):
    links = db.scalars(select(Link).order_by(asc(Link.id))).all()
    latest_items: list[TelemetryLatestItem] = []
    for link in links:
        sample = db.scalar(
            select(TelemetrySample)
            .where(TelemetrySample.link_id == link.id)
            .order_by(desc(TelemetrySample.timestamp), desc(TelemetrySample.id))
            .limit(1)
        )
        if sample is not None:
            latest_items.append(
                TelemetryLatestItem(
                    link_id=sample.link_id,
                    timestamp=_iso_utc(sample.timestamp),
                    bandwidth_mbps=sample.bandwidth_mbps,
                    latency_ms=sample.latency_ms,
                    packet_loss_pct=sample.packet_loss_pct,
                    jitter_ms=sample.jitter_ms,
                )
            )
    return TelemetryLatestResponse(links=latest_items)


@router.get("/telemetry/history", response_model=TelemetryHistoryResponse)
def get_telemetry_history(
    link_id: str = Query(..., min_length=1),
    minutes: int = Query(60, ge=1, le=10080),
    db: Session = Depends(get_db),
):
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    samples = db.scalars(
        select(TelemetrySample)
        .where(TelemetrySample.link_id == link_id, TelemetrySample.timestamp >= cutoff)
        .order_by(asc(TelemetrySample.timestamp), asc(TelemetrySample.id))
    ).all()
    return TelemetryHistoryResponse(
        link_id=link_id,
        points=[
            TelemetryPoint(
                timestamp=_iso_utc(s.timestamp),
                bandwidth_mbps=s.bandwidth_mbps,
                latency_ms=s.latency_ms,
                packet_loss_pct=s.packet_loss_pct,
                jitter_ms=s.jitter_ms,
            )
            for s in samples
        ],
    )
