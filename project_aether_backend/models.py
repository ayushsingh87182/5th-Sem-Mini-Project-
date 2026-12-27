"""SQLAlchemy ORM models for the Project AETHER backend."""
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Node(Base):
    """MPLS network node (PE, P, or CE)."""

    __tablename__ = "nodes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    label: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    outgoing_links: Mapped[list["Link"]] = relationship(
        back_populates="source_node", foreign_keys="Link.source_node_id"
    )
    incoming_links: Mapped[list["Link"]] = relationship(
        back_populates="target_node", foreign_keys="Link.target_node_id"
    )


class Link(Base):
    """Directed/logical MPLS link between two nodes."""

    __tablename__ = "links"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    source_node_id: Mapped[str] = mapped_column(ForeignKey("nodes.id", ondelete="RESTRICT"), nullable=False)
    target_node_id: Mapped[str] = mapped_column(ForeignKey("nodes.id", ondelete="RESTRICT"), nullable=False)
    health: Mapped[str] = mapped_column(String(32), default="healthy", nullable=False)
    utilization_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rerouted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    qos_throttled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    source_node: Mapped["Node"] = relationship(back_populates="outgoing_links", foreign_keys=[source_node_id])
    target_node: Mapped["Node"] = relationship(back_populates="incoming_links", foreign_keys=[target_node_id])
    telemetry_samples: Mapped[list["TelemetrySample"]] = relationship(back_populates="link")
    predictions: Mapped[list["Prediction"]] = relationship(back_populates="link")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="link")
    recommendations: Mapped[list["Recommendation"]] = relationship(back_populates="link")


class TelemetrySample(Base):
    """Time-series telemetry metrics for an MPLS link."""

    __tablename__ = "telemetry_samples"
    __table_args__ = (Index("ix_telemetry_link_timestamp", "link_id", "timestamp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    link_id: Mapped[str] = mapped_column(ForeignKey("links.id", ondelete="CASCADE"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    bandwidth_mbps: Mapped[float] = mapped_column(Float, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    packet_loss_pct: Mapped[float] = mapped_column(Float, nullable=False)
    jitter_ms: Mapped[float] = mapped_column(Float, nullable=False)

    link: Mapped["Link"] = relationship(back_populates="telemetry_samples")


class Prediction(Base):
    """AI anomaly/fault forecast snapshot for a link."""

    __tablename__ = "predictions"
    __table_args__ = (Index("ix_predictions_link_generated", "link_id", "generated_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    link_id: Mapped[str] = mapped_column(ForeignKey("links.id", ondelete="CASCADE"), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    fault_class: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    ttf_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    p15: Mapped[float] = mapped_column(Float, nullable=False)
    p30: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    history: Mapped[Optional[list[float]]] = mapped_column(JSON, nullable=True)

    link: Mapped["Link"] = relationship(back_populates="predictions")


class Alert(Base):
    """Detected anomaly alert and optional Anomaly Context Packet (ACP)."""

    __tablename__ = "alerts"
    __table_args__ = (Index("ix_alerts_status_timestamp", "status", "timestamp"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    link_id: Mapped[str] = mapped_column(ForeignKey("links.id", ondelete="CASCADE"), nullable=False, index=True)
    anomaly_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="OPEN", nullable=False)
    acp_payload: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    link: Mapped["Link"] = relationship(back_populates="alerts")
    recommendations: Mapped[list["Recommendation"]] = relationship(back_populates="alert")


class Recommendation(Base):
    """Recommended remediation action awaiting or recording operator decision."""

    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    alert_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("alerts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    link_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("links.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False, index=True)
    decision_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    alert: Mapped[Optional["Alert"]] = relationship(back_populates="recommendations")
    link: Mapped[Optional["Link"]] = relationship(back_populates="recommendations")


class Feedback(Base):
    """Operator feedback on an alert or recommendation."""

    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(64), nullable=False)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    actor: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AuditLog(Base):
    """Append-only audit trail entry for operator actions and system events."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(128), nullable=False)
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    payload: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    prev_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    hash: Mapped[str] = mapped_column(String(64), nullable=False)
    signature: Mapped[str] = mapped_column(Text, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class AutonomyMode(Base):
    """Current autonomy mode and corroborator safety-trip state."""

    __tablename__ = "autonomy_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mode: Mapped[str] = mapped_column(String(32), default="RECOMMEND_ONLY", nullable=False)
    corroborator_verdict: Mapped[str] = mapped_column(String(32), default="AGREE", nullable=False)
    safety_trip: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="Predictive and corroborator signals agree.", nullable=False)
    policy: Mapped[str] = mapped_column(
        Text, default="RECOMMEND_ONLY during uncertain or safety-trip conditions.", nullable=False
    )
    updated_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
