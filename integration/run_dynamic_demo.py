"""Feed changing local demo telemetry and M2 model predictions into AETHER.

This replays the project's generated dataset. It is useful for UI/integration
demonstrations, but it is not a connection to physical routers.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPOSITORY_ROOT / "project_aether_backend"
DEFAULT_M2_FILE = REPOSITORY_ROOT / "M2-AI-ML" / "data" / "predictions" / "predictive_test.jsonl"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import desc, select  # noqa: E402
from database import SessionLocal  # noqa: E402
from models import Alert, Link, Prediction, RouterPrediction, TelemetrySample  # noqa: E402
from seed import LINKS, seed_database  # noqa: E402


def load_router_replay(path: Path) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if not path.is_file():
        raise FileNotFoundError(
            f"M2 predictions not found: {path}. Run the M2 JSONL exporter first."
        )
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on M2 prediction line {line_number}") from exc
            device_id = str(row.get("device_id", "")).strip()
            if not device_id:
                raise ValueError(f"Missing device_id on M2 prediction line {line_number}")
            grouped[device_id].append(row)
    if not grouped:
        raise ValueError(f"No M2 prediction records found in {path}")
    for rows in grouped.values():
        rows.sort(key=lambda row: row["timestamp"])
    return dict(grouped)


def make_link_sample(link_index: int, cycle: int, rng: random.Random, inject_fault: bool) -> dict[str, float | str]:
    phase = cycle * 0.31 + link_index * 0.9
    utilization = 48.0 + 16.0 * math.sin(phase) + rng.uniform(-4.0, 4.0)
    latency = 18.0 + 3.0 * math.sin(phase / 1.7) + rng.uniform(-1.2, 1.2)
    packet_loss = max(0.0, 0.12 + rng.uniform(-0.1, 0.16))
    jitter = max(0.2, 2.4 + rng.uniform(-0.5, 0.7))

    fault_class = "normal"
    if inject_fault:
        fault_class = "latency_spike"
        utilization = min(98.0, utilization + 23.0)
        latency += 34.0
        packet_loss += 1.5
        jitter += 7.0

    pressure = (
        max(0.0, latency - 22.0) * 0.012
        + min(packet_loss, 4.0) * 0.08
        + max(0.0, utilization - 70.0) * 0.004
        + max(0.0, jitter - 3.0) * 0.01
    )
    p15 = max(0.02, min(0.98, 0.04 + pressure))
    p30 = max(p15, min(0.99, p15 + 0.06))
    anomaly = p15 >= 0.58
    severity = "CRITICAL" if p15 >= 0.82 else "HIGH" if p15 >= 0.58 else "WARNING" if p15 >= 0.35 else "LOW"

    return {
        "utilization_pct": round(utilization, 2),
        "bandwidth_mbps": round(500.0 * utilization / 100.0, 2),
        "latency_ms": round(latency, 2),
        "packet_loss_pct": round(packet_loss, 3),
        "jitter_ms": round(jitter, 2),
        "anomaly_score": round(min(0.99, p15), 4),
        "p15": round(p15, 4),
        "p30": round(p30, 4),
        "fault_class": fault_class if anomaly else "normal",
        "risk_level": severity.lower(),
        "anomaly": anomaly,
        "severity": severity,
    }


def write_cycle(
    cycle: int,
    router_replay: dict[str, list[dict[str, Any]]],
    rng: random.Random,
    interval_seconds: float,
    fault_every_seconds: float,
    fault_duration_seconds: float,
) -> tuple[int, str | None, float]:
    now = datetime.now(timezone.utc)
    period_ticks = max(2, round(fault_every_seconds / interval_seconds))
    fault_ticks = min(period_ticks - 1, max(1, round(fault_duration_seconds / interval_seconds)))
    phase = cycle % period_ticks
    fault_link_index = (cycle // period_ticks) % len(LINKS)
    active_fault_link = LINKS[fault_link_index][0] if phase < fault_ticks else None

    with SessionLocal.begin() as db:
        links = {link.id: link for link in db.scalars(select(Link)).all()}
        if not links:
            raise RuntimeError("No backend links exist. Run project_aether_backend/seed.py first.")

        highest_risk = 0.0
        active_demo_ids: set[str] = set()
        for index, (link_id, _source, _target) in enumerate(LINKS):
            if link_id not in links:
                continue
            metrics = make_link_sample(index, cycle, rng, link_id == active_fault_link)
            highest_risk = max(highest_risk, float(metrics["p15"]))
            link = links[link_id]
            link.utilization_pct = float(metrics["utilization_pct"])
            link.health = "critical" if metrics["p15"] >= 0.82 else "warning" if metrics["anomaly"] else "healthy"
            db.add(
                TelemetrySample(
                    link_id=link_id,
                    timestamp=now,
                    bandwidth_mbps=metrics["bandwidth_mbps"],
                    latency_ms=metrics["latency_ms"],
                    packet_loss_pct=metrics["packet_loss_pct"],
                    jitter_ms=metrics["jitter_ms"],
                )
            )

            prediction = db.scalar(
                select(Prediction)
                .where(Prediction.link_id == link_id)
                .order_by(desc(Prediction.generated_at), desc(Prediction.id))
                .limit(1)
            )
            if prediction is None:
                prediction = Prediction(
                    link_id=link_id,
                    anomaly_score=float(metrics["anomaly_score"]),
                    fault_class=str(metrics["fault_class"]),
                    confidence=0.75,
                    ttf_seconds=None,
                    p15=float(metrics["p15"]),
                    p30=float(metrics["p30"]),
                    risk_level=str(metrics["risk_level"]),
                    history=[],
                )
                db.add(prediction)
            prediction.generated_at = now
            prediction.anomaly_score = float(metrics["anomaly_score"])
            prediction.fault_class = str(metrics["fault_class"])
            prediction.confidence = round(min(0.99, 0.72 + abs(float(metrics["p15"]) - 0.08) * 0.25), 3)
            prediction.ttf_seconds = 300 if metrics["anomaly"] else 1800
            prediction.p15 = float(metrics["p15"])
            prediction.p30 = float(metrics["p30"])
            prediction.risk_level = str(metrics["risk_level"])
            prediction.history = (list(prediction.history or []) + [float(metrics["p15"])])[-12:]

            if metrics["anomaly"]:
                alert_id = f"DEMO-{link_id.upper()}"
                active_demo_ids.add(alert_id)
                alert = db.get(Alert, alert_id)
                payload = {
                    "id": alert_id,
                    "summary": f"Local demo replay detected elevated latency on {link_id}.",
                    "source": "generated demo telemetry",
                    "telemetry": {
                        "latency_ms": metrics["latency_ms"],
                        "packet_loss_pct": metrics["packet_loss_pct"],
                        "jitter_ms": metrics["jitter_ms"],
                        "utilization_pct": metrics["utilization_pct"],
                    },
                }
                if alert is None:
                    db.add(
                        Alert(
                            id=alert_id,
                            timestamp=now,
                            link_id=link_id,
                            anomaly_type=str(metrics["fault_class"]),
                            severity=str(metrics["severity"]),
                            anomaly_score=float(metrics["anomaly_score"]),
                            status="OPEN",
                            acp_payload=payload,
                        )
                    )
                else:
                    alert.timestamp = now
                    alert.anomaly_type = str(metrics["fault_class"])
                    alert.severity = str(metrics["severity"])
                    alert.anomaly_score = float(metrics["anomaly_score"])
                    alert.status = "OPEN"
                    alert.acp_payload = payload

        open_demo_alerts = db.scalars(
            select(Alert).where(Alert.id.like("DEMO-%"), Alert.status == "OPEN")
        ).all()
        for alert in open_demo_alerts:
            if alert.id not in active_demo_ids:
                alert.status = "RESOLVED"

        for device_id, records in router_replay.items():
            record = records[cycle % len(records)]
            router_row = db.scalar(
                select(RouterPrediction)
                .where(RouterPrediction.device_id == device_id)
                .order_by(desc(RouterPrediction.timestamp), desc(RouterPrediction.id))
                .limit(1)
            )
            original_timestamp = str(record.get("timestamp", ""))
            replay_source = "M2 trained model replay · generated project telemetry"
            values = {
                "timestamp": now,
                "anomaly_detected": bool(record.get("anomaly_detected", False)),
                "anomaly_score": float(record.get("anomaly_score", 0.0)),
                "predicted_fault": record.get("predicted_fault"),
                "fault_probability": float(record.get("fault_probability", 0.0)),
                "severity": record.get("severity"),
                "detected_by": record.get("detected_by") or [],
                "message": f"{record.get('message') or 'M2 model inference.'} Replay source timestamp: {original_timestamp}",
                "prediction_horizon_seconds": record.get("prediction_horizon_seconds"),
                "data_source": replay_source,
            }
            if router_row is None:
                db.add(RouterPrediction(device_id=device_id, **values))
            else:
                for key, value in values.items():
                    setattr(router_row, key, value)

    return len(links), active_fault_link, highest_risk


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, default=DEFAULT_M2_FILE)
    parser.add_argument("--interval-seconds", type=float, default=5.0)
    parser.add_argument("--fault-every-seconds", type=float, default=60.0)
    parser.add_argument("--fault-duration-seconds", type=float, default=25.0)
    parser.add_argument("--max-cycles", type=int, default=0, help="0 runs until Ctrl+C; use 1 for a one-cycle smoke check")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.interval_seconds <= 0 or args.fault_every_seconds <= 0 or args.fault_duration_seconds <= 0:
        parser.error("interval and fault timing values must be positive")

    try:
        router_replay = load_router_replay(args.predictions.expanduser().resolve())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    seed_database()
    rng = random.Random(args.seed)
    print("Dynamic local demo feed started.")
    print("Source: generated link telemetry plus replayed M2 model outputs; not physical router data.")
    print("Press Ctrl+C to stop the feed.")
    cycle = 0
    try:
        while args.max_cycles == 0 or cycle < args.max_cycles:
            link_count, fault_link, highest_risk = write_cycle(
                cycle,
                router_replay,
                rng,
                args.interval_seconds,
                args.fault_every_seconds,
                args.fault_duration_seconds,
            )
            fault_text = f"latency demo event on {fault_link}" if fault_link else "no injected link event"
            print(
                f"cycle={cycle + 1} links={link_count} routers={len(router_replay)} "
                f"max_link_risk={highest_risk:.1%} {fault_text}"
            )
            cycle += 1
            if args.max_cycles == 0 or cycle < args.max_cycles:
                time.sleep(args.interval_seconds)
    except KeyboardInterrupt:
        print("\nDynamic local demo feed stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
