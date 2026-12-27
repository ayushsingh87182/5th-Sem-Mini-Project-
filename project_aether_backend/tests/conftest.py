"""Shared pytest fixtures using an isolated temporary SQLite database."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import random
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import Base, get_db
import main
from models import Alert, AuditLog, AutonomyMode, Link, Node, Prediction, Recommendation, TelemetrySample
from seed import LINKS, NODES


def _seed_test_db(db_session) -> None:
    now = datetime.now(timezone.utc)

    for node_data in NODES:
        db_session.add(Node(**node_data))
    db_session.flush()

    for link_id, source_id, target_id in LINKS:
        db_session.add(
            Link(
                id=link_id,
                source_node_id=source_id,
                target_node_id=target_id,
                health="healthy",
                utilization_pct=float(45 + (sum(map(ord, link_id)) % 35)),
                rerouted=False,
                qos_throttled=False,
            )
        )
    db_session.flush()

    for link_id, _, _ in LINKS:
        rng = random.Random(sum(map(ord, link_id)))
        for i in range(10):
            ts = now - timedelta(minutes=10 - i)
            phase = i / 8
            db_session.add(
                TelemetrySample(
                    link_id=link_id,
                    timestamp=ts,
                    bandwidth_mbps=round(420 + 35 * math.sin(phase) + rng.uniform(-5, 5), 2),
                    latency_ms=round(18 + 3 * math.sin(phase / 2) + rng.uniform(-1, 1), 2),
                    packet_loss_pct=round(max(0.0, 0.15 + rng.uniform(-0.05, 0.1)), 2),
                    jitter_ms=round(max(0.0, 2.5 + rng.uniform(-0.3, 0.3)), 2),
                )
            )
        db_session.add(
            Prediction(
                link_id=link_id,
                generated_at=now,
                anomaly_score=0.12 if link_id != "pe1-p1" else 0.91,
                fault_class="normal" if link_id != "pe1-p1" else "latency_spike",
                confidence=0.88 if link_id != "pe1-p1" else 0.94,
                ttf_seconds=7200 if link_id != "pe1-p1" else 245,
                p15=0.08 if link_id != "pe1-p1" else 0.87,
                p30=0.14 if link_id != "pe1-p1" else 0.96,
                risk_level="low" if link_id != "pe1-p1" else "critical",
                history=[0.06, 0.07, 0.08, 0.07, 0.09, 0.08, 0.08],
            )
        )

    db_session.add(
        AutonomyMode(
            id=1,
            mode="RECOMMEND_ONLY",
            corroborator_verdict="AGREE",
            safety_trip=False,
            reason="Predictive and corroborator signals agree.",
            policy="RECOMMEND_ONLY during uncertain or safety-trip conditions.",
            updated_by="test-seed",
        )
    )

    db_session.add(
        Alert(
            id="ACP-TEST-001",
            timestamp=now,
            link_id="pe1-p1",
            anomaly_type="latency_spike",
            severity="HIGH",
            anomaly_score=0.91,
            status="OPEN",
            acp_payload={"id": "ACP-TEST-001", "summary": "Elevated RTT on core link"},
        )
    )
    db_session.add(
        Alert(
            id="ACP-TEST-002",
            timestamp=now - timedelta(minutes=2),
            link_id="p1-pe2",
            anomaly_type="packet_loss",
            severity="WARNING",
            anomaly_score=0.62,
            status="OPEN",
            acp_payload=None,
        )
    )

    db_session.add(
        Recommendation(
            id="REC-TEST-001",
            alert_id="ACP-TEST-001",
            link_id="pe1-p1",
            action="Reroute pe1-p1 traffic via backup LSP",
            confidence=0.92,
            status="PENDING",
            created_at=now,
        )
    )
    db_session.add(
        Recommendation(
            id="REC-TEST-002",
            alert_id="ACP-TEST-002",
            link_id="p1-pe2",
            action="Apply QoS shaping on p1-pe2",
            confidence=0.78,
            status="PENDING",
            created_at=now - timedelta(minutes=1),
        )
    )

    seed_payload = {"nodes": len(NODES), "links": len(LINKS)}
    seed_hash = hashlib.sha256(
        json.dumps(
            {"actor": "test-seed", "action": "DB_SEED", "payload": seed_payload, "prev_hash": None},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    db_session.add(
        AuditLog(
            timestamp=now - timedelta(minutes=5),
            actor="test-seed",
            action="DB_SEED",
            payload=seed_payload,
            prev_hash=None,
            hash=seed_hash,
            signature="SEED-PLACEHOLDER-SIGNATURE",
            verified=False,
        )
    )
    db_session.commit()


@pytest.fixture()
def test_db_session(tmp_path):
    """Create a fresh SQLite database and SQLAlchemy session for each test."""
    db_file = tmp_path / "test_aether.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(Engine, "connect")
    def _fk_pragma(dbapi_connection, connection_record):
        if dbapi_connection.__class__.__module__.startswith("sqlite3"):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with TestingSessionLocal() as session:
        _seed_test_db(session)
        yield session

    test_engine.dispose()


@pytest.fixture()
def client(test_db_session, monkeypatch):
    """Return a FastAPI TestClient wired to the isolated test session."""
    # Avoid creating/touching the workspace aether.db during lifespan startup
    monkeypatch.setattr(main, "init_db", lambda: None)

    def _override_get_db():
        yield test_db_session

    main.app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()
