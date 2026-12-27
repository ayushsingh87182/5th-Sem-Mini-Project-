"""Idempotent database seed script using the topology from mock_data.py."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import random

from sqlalchemy import func, select

from database import SessionLocal, init_db
from models import AuditLog, AutonomyMode, Link, Node, Prediction, TelemetrySample

# Mirrored from project_aether_frontend/api/mock_data.py
NODES = [
    {"id": "pe1", "label": "PE-1", "role": "PE"},
    {"id": "p1", "label": "P-1", "role": "P"},
    {"id": "pe2", "label": "PE-2", "role": "PE"},
    {"id": "ce-branch1", "label": "CE-BRANCH1", "role": "CE"},
    {"id": "ce-branch2", "label": "CE-BRANCH2", "role": "CE"},
    {"id": "ce-hub", "label": "CE-HUB", "role": "CE"},
    {"id": "ce-dc", "label": "CE-DC", "role": "CE"},
]

LINKS = [
    ("pe1-p1", "pe1", "p1"),
    ("p1-pe2", "p1", "pe2"),
    ("pe1-ce-branch1", "pe1", "ce-branch1"),
    ("pe1-ce-branch2", "pe1", "ce-branch2"),
    ("pe2-ce-hub", "pe2", "ce-hub"),
    ("pe2-ce-dc", "pe2", "ce-dc"),
]


def _build_audit_hash(actor: str, action: str, payload: dict, prev_hash: str | None) -> str:
    canonical = json.dumps(
        {"actor": actor, "action": action, "payload": payload, "prev_hash": prev_hash},
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def seed_database() -> dict[str, int]:
    """Create tables if needed and seed baseline records idempotently."""
    init_db()
    now = datetime.now(timezone.utc)
    counts = {
        "nodes_added": 0,
        "links_added": 0,
        "telemetry_added": 0,
        "predictions_added": 0,
        "autonomy_added": 0,
        "audit_added": 0,
    }

    with SessionLocal() as db:
        # 1. Seed nodes
        for node_data in NODES:
            if db.get(Node, node_data["id"]) is None:
                db.add(Node(**node_data))
                counts["nodes_added"] += 1
        db.flush()

        # 2. Seed links (matching mock_data.py baseline utilization calculation)
        for link_id, source_id, target_id in LINKS:
            if db.get(Link, link_id) is None:
                utilization = float(45 + (sum(map(ord, link_id)) % 35))
                db.add(
                    Link(
                        id=link_id,
                        source_node_id=source_id,
                        target_node_id=target_id,
                        health="healthy",
                        utilization_pct=utilization,
                        rerouted=False,
                        qos_throttled=False,
                    )
                )
                counts["links_added"] += 1
        db.flush()

        # 3. Seed baseline telemetry samples (last 60 minutes) if empty
        telemetry_count = db.scalar(select(func.count(TelemetrySample.id))) or 0
        if telemetry_count == 0:
            samples_per_link = 60
            for link_id, _, _ in LINKS:
                rng = random.Random(sum(map(ord, link_id)))
                for i in range(samples_per_link):
                    ts = now - timedelta(minutes=samples_per_link - i)
                    phase = i / 8
                    bw = 420 + 35 * math.sin(phase) + rng.uniform(-12, 12)
                    latency = 18 + 3 * math.sin(phase / 2) + rng.uniform(-1.5, 1.5)
                    loss = max(0.0, 0.15 + rng.uniform(-0.1, 0.15))
                    jitter = max(0.0, 2.5 + rng.uniform(-0.7, 0.7))
                    db.add(
                        TelemetrySample(
                            link_id=link_id,
                            timestamp=ts,
                            bandwidth_mbps=round(bw, 2),
                            latency_ms=round(latency, 2),
                            packet_loss_pct=round(loss, 2),
                            jitter_ms=round(jitter, 2),
                        )
                    )
                    counts["telemetry_added"] += 1

        # 4. Seed baseline healthy predictions if empty
        prediction_count = db.scalar(select(func.count(Prediction.id))) or 0
        if prediction_count == 0:
            for link_id, _, _ in LINKS:
                db.add(
                    Prediction(
                        link_id=link_id,
                        generated_at=now,
                        anomaly_score=0.12,
                        fault_class="normal",
                        confidence=0.88,
                        ttf_seconds=7200,
                        p15=0.08,
                        p30=0.14,
                        risk_level="low",
                        history=[0.06, 0.07, 0.08, 0.07, 0.09, 0.08, 0.08],
                    )
                )
                counts["predictions_added"] += 1

        # 5. Seed initial autonomy state if empty
        autonomy_count = db.scalar(select(func.count(AutonomyMode.id))) or 0
        if autonomy_count == 0:
            db.add(
                AutonomyMode(
                    id=1,
                    mode="RECOMMEND_ONLY",
                    corroborator_verdict="AGREE",
                    safety_trip=False,
                    reason="Predictive and corroborator signals agree.",
                    policy="RECOMMEND_ONLY during uncertain or safety-trip conditions.",
                    updated_by="seed",
                )
            )
            counts["autonomy_added"] += 1

        # 6. Seed initial audit log entry if empty
        audit_count = db.scalar(select(func.count(AuditLog.id))) or 0
        if audit_count == 0:
            payload = {"nodes": len(NODES), "links": len(LINKS)}
            entry_hash = _build_audit_hash("aether-seed", "DB_SEED", payload, None)
            db.add(
                AuditLog(
                    timestamp=now,
                    actor="aether-seed",
                    action="DB_SEED",
                    payload=payload,
                    prev_hash=None,
                    hash=entry_hash,
                    signature="SEED-PLACEHOLDER-SIGNATURE",
                    verified=False,
                )
            )
            counts["audit_added"] += 1

        db.commit()

    return counts


if __name__ == "__main__":
    result = seed_database()
    print("Seed complete:", result)
