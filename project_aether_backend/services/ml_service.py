"""Placeholder ML integration functions for teammates to replace with real models."""
from typing import Any, Optional


def get_attention_matrix(link_id: str, latest_metrics: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Return feature names and a (num_windows, num_features) attention matrix.

    Replace this placeholder with real model attention weights (e.g. from the LSTM/transformer).
    Shape matches Plotly in app.py: x=features (4 cols), y=Window 1..N (5 rows).
    """
    features = ["bandwidth", "latency", "packet_loss", "jitter"]
    matrix = [
        [0.20, 0.30, 0.10, 0.20],
        [0.30, 0.40, 0.15, 0.25],
        [0.40, 0.65, 0.25, 0.30],
        [0.35, 0.70, 0.30, 0.40],
        [0.45, 0.60, 0.20, 0.35],
    ]
    return {"features": features, "matrix": matrix}


def evaluate_corroborator(link_id: str, prediction: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Placeholder for the independent corroborator safety check.

    Teammates can replace this to cross-check Isolation Forest + LSTM outputs
    against raw telemetry thresholds or rule-based signals.
    """
    return {
        "verdict": "AGREE",
        "safety_trip": False,
        "reason": "Predictive and corroborator signals agree (placeholder).",
    }


def simulate_twin_scenario(
    scenario: str,
    link_id: str,
    baseline_metrics: Optional[dict[str, float]] = None,
) -> dict[str, Any]:
    """Placeholder digital-twin simulation for POST /api/twin/simulate.

    Replace with real network simulator / digital-twin propagation logic.
    """
    base = baseline_metrics or {
        "bandwidth_mbps": 420.0,
        "latency_ms": 18.0,
        "packet_loss_pct": 0.15,
        "jitter_ms": 2.5,
    }
    projected = dict(base)
    projected_health = "warning"

    if scenario in ("latency_spike", "device_failure"):
        projected["latency_ms"] = round(base["latency_ms"] + 48.0, 2)
    if scenario in ("packet_loss", "link_flap", "device_failure"):
        projected["packet_loss_pct"] = round(base["packet_loss_pct"] + 4.2, 2)
    if scenario in ("congestion", "device_failure"):
        projected["bandwidth_mbps"] = round(base["bandwidth_mbps"] * 0.42, 2)
    if scenario in ("jitter_storm", "link_flap"):
        projected["jitter_ms"] = round(base["jitter_ms"] + 18.0, 2)
    if scenario in ("device_failure", "link_flap"):
        projected_health = "critical"

    return {
        "projected_health": projected_health,
        "predicted_metrics": projected,
        "summary": (
            f"Placeholder twin simulation for '{scenario}' on {link_id}. "
            "Plug in the networking/ML simulator for physics-based impact modeling."
        ),
    }


def get_benchmark_metrics() -> dict[str, Any]:
    """Placeholder evaluation metrics for GET /api/benchmark.

    Replace with metrics persisted from real offline model evaluation runs.
    """
    return {
        "precision": 0.94,
        "recall": 0.89,
        "f1": 0.91,
        "false_alarm_rate": 0.04,
        "mean_time_to_detect_seconds": 8.2,
        "mean_lead_time_minutes": 18.5,
        "inference_latency_ms": 145.0,
        "confusion_matrix": [[82, 4], [7, 61]],
        "baseline_f1": 0.78,
    }
