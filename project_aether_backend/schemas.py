"""Pydantic request and response schemas aligned with project_aether_frontend/api/client.py."""
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

FAULT_CLASSES = [
    "latency_spike",
    "packet_loss",
    "congestion",
    "jitter_storm",
    "link_flap",
    "device_failure",
]

AutonomyModeValue = Literal["RECOMMEND_ONLY", "AUTO_EXECUTE"]
DecisionValue = Literal["approve", "reject"]


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "aether-backend"


class TaxonomyResponse(BaseModel):
    fault_classes: list[str]


class NodeOut(BaseModel):
    id: str
    label: str
    role: str


class LinkOut(BaseModel):
    id: str
    source: str
    target: str
    health: str
    utilization_pct: float
    rerouted: bool
    qos_throttled: bool


class TopologyResponse(BaseModel):
    nodes: list[NodeOut]
    links: list[LinkOut]


class TelemetryPoint(BaseModel):
    timestamp: str
    bandwidth_mbps: float
    latency_ms: float
    packet_loss_pct: float
    jitter_ms: float


class TelemetryLatestItem(TelemetryPoint):
    link_id: str


class TelemetryLatestResponse(BaseModel):
    links: list[TelemetryLatestItem]


class TelemetryHistoryResponse(BaseModel):
    link_id: str
    points: list[TelemetryPoint]


class AlertOut(BaseModel):
    id: str
    timestamp: str
    link_id: str
    anomaly_type: str
    severity: str
    anomaly_score: float
    status: str


class AlertsResponse(BaseModel):
    alerts: list[AlertOut]


class PredictionOut(BaseModel):
    link_id: str
    anomaly_score: float
    fault_class: str
    confidence: float
    ttf_seconds: Optional[int]
    p15: float
    p30: float
    risk_level: str
    history: list[float]


class PredictionsResponse(BaseModel):
    predictions: list[PredictionOut]


class AttentionResponse(BaseModel):
    features: list[str]
    matrix: list[list[float]]


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1)


class QueryResponse(BaseModel):
    answer: str
    sources: list[str]
    acp_id: Optional[str] = None
    confidence_note: str


class AutonomyStateResponse(BaseModel):
    mode: str
    corroborator_verdict: str
    safety_trip: bool
    reason: str
    policy: str


class AutonomyModeRequest(BaseModel):
    mode: AutonomyModeValue


class RecommendationOut(BaseModel):
    id: str
    action: str
    confidence: float
    link_id: Optional[str] = None
    alert_id: Optional[str] = None
    status: str = "PENDING"
    created_at: Optional[str] = None


class RecommendationsResponse(BaseModel):
    recommendations: list[RecommendationOut]


class RecommendationDecisionRequest(BaseModel):
    decision: DecisionValue


class RecommendationDecisionResponse(BaseModel):
    ok: bool = True
    id: str
    decision: str
    status: str
    message: str


class FeedbackRequest(BaseModel):
    item_id: str = Field(..., min_length=1)
    label: str = Field(..., min_length=1)
    comment: str = ""


class FeedbackResponse(BaseModel):
    ok: bool = True
    id: int
    item_id: str
    label: str
    comment: str
    message: str


class AuditEntryOut(BaseModel):
    timestamp: str
    actor: str
    action: str
    hash: str
    signature: str
    verified: bool


class AuditResponse(BaseModel):
    entries: list[AuditEntryOut]


class TwinSimulateRequest(BaseModel):
    scenario: str = Field(..., min_length=1)
    link_id: str = Field(..., min_length=1)


class TwinSimulateResponse(BaseModel):
    ok: bool = True
    scenario: str
    link_id: str
    projected_health: str
    predicted_metrics: dict[str, Any]
    summary: str
    placeholder: bool = True


class BenchmarkResponse(BaseModel):
    precision: float
    recall: float
    f1: float
    false_alarm_rate: float
    mean_time_to_detect_seconds: float
    mean_lead_time_minutes: float
    inference_latency_ms: float
    confusion_matrix: list[list[int]]
    baseline_f1: float
