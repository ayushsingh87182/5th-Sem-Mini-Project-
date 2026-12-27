"""Endpoint contract tests covering every route defined in api/client.py."""
from models import Alert, AuditLog, Feedback


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "aether-backend"}


def test_taxonomy(client):
    res = client.get("/api/taxonomy")
    assert res.status_code == 200
    data = res.json()
    assert data["fault_classes"] == [
        "latency_spike",
        "packet_loss",
        "congestion",
        "jitter_storm",
        "link_flap",
        "device_failure",
    ]


def test_topology(client):
    res = client.get("/api/topology")
    assert res.status_code == 200
    data = res.json()
    assert len(data["nodes"]) == 7
    assert len(data["links"]) == 6
    assert {"id", "label", "role"} == set(data["nodes"][0].keys())
    assert {"id", "source", "target", "health", "utilization_pct", "rerouted", "qos_throttled"} == set(
        data["links"][0].keys()
    )


def test_telemetry_latest(client):
    res = client.get("/api/telemetry/latest")
    assert res.status_code == 200
    links = res.json()["links"]
    assert len(links) == 6
    assert {"link_id", "timestamp", "bandwidth_mbps", "latency_ms", "packet_loss_pct", "jitter_ms"} == set(
        links[0].keys()
    )


def test_telemetry_history_chronological_and_validation(client):
    res = client.get("/api/telemetry/history", params={"link_id": "pe1-p1", "minutes": 60})
    assert res.status_code == 200
    data = res.json()
    assert data["link_id"] == "pe1-p1"
    points = data["points"]
    assert len(points) == 10
    timestamps = [p["timestamp"] for p in points]
    assert timestamps == sorted(timestamps)
    assert {"timestamp", "bandwidth_mbps", "latency_ms", "packet_loss_pct", "jitter_ms"} == set(points[0].keys())

    # Unknown link returns empty points list
    empty = client.get("/api/telemetry/history", params={"link_id": "unknown-link", "minutes": 15})
    assert empty.status_code == 200
    assert empty.json()["points"] == []

    # Invalid minutes rejected
    bad = client.get("/api/telemetry/history", params={"link_id": "pe1-p1", "minutes": 0})
    assert bad.status_code == 422


def test_alerts(client):
    res = client.get("/api/alerts")
    assert res.status_code == 200
    alerts = res.json()["alerts"]
    assert len(alerts) == 2
    assert alerts[0]["id"] == "ACP-TEST-001"
    assert {"id", "timestamp", "link_id", "anomaly_type", "severity", "anomaly_score", "status"} == set(
        alerts[0].keys()
    )


def test_acp_detail_and_not_found(client):
    # Full ACP payload
    res = client.get("/api/acp/ACP-TEST-001")
    assert res.status_code == 200
    assert res.json()["id"] == "ACP-TEST-001"
    assert res.json()["summary"] == "Elevated RTT on core link"

    # Fallback packet when acp_payload is NULL
    fallback = client.get("/api/acp/ACP-TEST-002")
    assert fallback.status_code == 200
    assert fallback.json()["id"] == "ACP-TEST-002"
    assert "note" in fallback.json()

    # Missing ACP returns 404
    missing = client.get("/api/acp/ACP-MISSING")
    assert missing.status_code == 404


def test_predictions(client):
    res = client.get("/api/predictions")
    assert res.status_code == 200
    preds = res.json()["predictions"]
    assert len(preds) == 6
    expected_keys = {
        "link_id",
        "anomaly_score",
        "fault_class",
        "confidence",
        "ttf_seconds",
        "p15",
        "p30",
        "risk_level",
        "history",
    }
    assert expected_keys == set(preds[0].keys())
    pe1_p1 = next(p for p in preds if p["link_id"] == "pe1-p1")
    assert pe1_p1["p15"] == 0.87
    assert pe1_p1["risk_level"] == "critical"


def test_attention_matrix_shape_and_not_found(client):
    res = client.get("/api/attention/pe1-p1")
    assert res.status_code == 200
    data = res.json()
    assert data["features"] == ["bandwidth", "latency", "packet_loss", "jitter"]
    assert len(data["matrix"]) > 0
    assert all(len(row) == len(data["features"]) for row in data["matrix"])
    assert all(0.0 <= val <= 1.0 for row in data["matrix"] for val in row)

    assert client.get("/api/attention/nonexistent").status_code == 404


def test_copilot_query_with_and_without_alerts(client, test_db_session):
    res = client.post("/api/query", json={"question": "Explain the most important active anomaly."})
    assert res.status_code == 200
    data = res.json()
    assert "ACP-TEST-001" in data["answer"]
    assert data["acp_id"] == "ACP-TEST-001"
    assert isinstance(data["sources"], list) and data["sources"]
    assert "confidence_note" in data

    # Empty question fails validation
    assert client.post("/api/query", json={"question": ""}).status_code == 422

    # Resolve all alerts and verify prediction-based placeholder branch
    for alert in test_db_session.query(Alert).all():
        alert.status = "RESOLVED"
    test_db_session.commit()

    res2 = client.post("/api/query", json={"question": "Which link has the highest risk?"})
    assert res2.status_code == 200
    assert res2.json()["acp_id"] is None
    assert "pe1-p1" in res2.json()["answer"]


def test_autonomy_state_and_mode_update(client):
    state_res = client.get("/api/autonomy/state")
    assert state_res.status_code == 200
    assert state_res.json()["mode"] == "RECOMMEND_ONLY"
    assert {"mode", "corroborator_verdict", "safety_trip", "reason", "policy"} == set(state_res.json().keys())

    set_res = client.post("/api/autonomy/mode", json={"mode": "AUTO_EXECUTE"})
    assert set_res.status_code == 200
    assert set_res.json()["mode"] == "AUTO_EXECUTE"

    # Persisted on subsequent GET
    assert client.get("/api/autonomy/state").json()["mode"] == "AUTO_EXECUTE"

    # Invalid mode rejected
    assert client.post("/api/autonomy/mode", json={"mode": "FULL_YOLO"}).status_code == 422

    # Audit log recorded
    actions = [e["action"] for e in client.get("/api/audit").json()["entries"]]
    assert "MODE_SET" in actions


def test_recommendations_and_decisions(client):
    list_res = client.get("/api/recommendations")
    assert list_res.status_code == 200
    recs = list_res.json()["recommendations"]
    assert len(recs) == 2
    assert {"id", "action", "confidence"} <= set(recs[0].keys())

    # Approve REC-TEST-001
    approve = client.post("/api/recommendations/REC-TEST-001/decision", json={"decision": "approve"})
    assert approve.status_code == 200
    assert approve.json()["status"] == "APPROVED"

    # Reject REC-TEST-002
    reject = client.post("/api/recommendations/REC-TEST-002/decision", json={"decision": "reject"})
    assert reject.status_code == 200
    assert reject.json()["status"] == "REJECTED"

    # Pending list is now empty; include_decided returns both
    assert client.get("/api/recommendations").json()["recommendations"] == []
    assert len(client.get("/api/recommendations", params={"include_decided": True}).json()["recommendations"]) == 2

    # Validation & 404
    assert client.post("/api/recommendations/REC-MISSING/decision", json={"decision": "approve"}).status_code == 404
    assert client.post("/api/recommendations/REC-TEST-001/decision", json={"decision": "maybe"}).status_code == 422


def test_feedback(client, test_db_session):
    res = client.post(
        "/api/feedback",
        json={"item_id": "ACP-TEST-001", "label": "true_positive", "comment": "Confirmed on router CLI"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["item_id"] == "ACP-TEST-001"
    assert test_db_session.query(Feedback).count() == 1

    # Audit trail updated
    actions = [e["action"] for e in client.get("/api/audit").json()["entries"]]
    assert "FEEDBACK_SUBMITTED" in actions


def test_audit_ordering_and_hash_chain(client, test_db_session):
    client.post("/api/autonomy/mode", json={"mode": "AUTO_EXECUTE"})
    client.post("/api/feedback", json={"item_id": "ACP-TEST-001", "label": "true_positive", "comment": ""})

    res = client.get("/api/audit")
    assert res.status_code == 200
    entries = res.json()["entries"]
    assert len(entries) == 3
    assert entries[0]["action"] == "FEEDBACK_SUBMITTED"
    assert {"timestamp", "actor", "action", "hash", "signature", "verified"} == set(entries[0].keys())

    # Verify DB hash chain links cleanly oldest -> newest
    rows = test_db_session.query(AuditLog).order_by(AuditLog.id.asc()).all()
    assert rows[0].prev_hash is None
    for prev, curr in zip(rows, rows[1:]):
        assert curr.prev_hash == prev.hash


def test_twin_simulate(client):
    res = client.post("/api/twin/simulate", json={"scenario": "latency_spike", "link_id": "pe1-p1"})
    assert res.status_code == 200
    data = res.json()
    assert data["ok"] is True
    assert data["scenario"] == "latency_spike"
    assert data["link_id"] == "pe1-p1"
    assert data["projected_health"] in ("warning", "critical")
    assert "latency_ms" in data["predicted_metrics"]

    # Unknown link returns 404
    assert client.post("/api/twin/simulate", json={"scenario": "latency_spike", "link_id": "no-link"}).status_code == 404


def test_benchmark(client):
    res = client.get("/api/benchmark")
    assert res.status_code == 200
    expected = {
        "precision",
        "recall",
        "f1",
        "false_alarm_rate",
        "mean_time_to_detect_seconds",
        "mean_lead_time_minutes",
        "inference_latency_ms",
        "confusion_matrix",
        "baseline_f1",
    }
    assert expected == set(res.json().keys())
