"""Export chronological test predictions using the M4-compatible record shape.

This exporter preserves the distinction between future fault predictions and
current anomaly detection. Anomaly fields remain null because the available
Isolation Forest output is from a different evaluation split and cannot be
joined to these predictions by timestamp.
"""

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "predictive_telemetry.csv"
PREDICTION_FILE = ROOT / "models" / "fault_prediction_test_results.csv"
THRESHOLD_FILE = ROOT / "models" / "fault_prediction_threshold.json"
OUTPUT_FILE = ROOT / "data" / "predictions" / "predictive_test.jsonl"
SEQUENCE_LENGTH = 12
TEST_START_RATIO = 0.85
HORIZON_SECONDS = 300


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def main():
    raw = read_csv(RAW_FILE)
    predictions = read_csv(PREDICTION_FILE)
    with THRESHOLD_FILE.open("r", encoding="utf-8") as stream:
        threshold = float(json.load(stream)["threshold"])

    routers = {}
    for row in raw:
        routers.setdefault(row["router_id"], []).append(row)

    aligned_rows = []
    for router_id in sorted(routers):
        rows = routers[router_id]
        split_start = int(len(rows) * TEST_START_RATIO)
        test_rows = rows[split_start:]
        endpoints = test_rows[SEQUENCE_LENGTH - 1:]
        aligned_rows.extend((router_id, row) for row in endpoints)

    if len(aligned_rows) != len(predictions):
        raise ValueError(
            f"Alignment mismatch: {len(aligned_rows)} test endpoints but "
            f"{len(predictions)} prediction rows. Refusing to export."
        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8", newline="\n") as stream:
        for (router_id, telemetry), result in zip(aligned_rows, predictions):
            probability = float(result["predicted_probability"])
            predicted = bool(int(result["predicted_future_fault"]))
            record = {
                "device_id": router_id,
                "timestamp": telemetry["timestamp"],
                "anomaly_detected": None,
                "anomaly_score": None,
                "predicted_fault": (
                    "Potential network fault within the next 5 minutes"
                    if predicted else None
                ),
                "fault_risk": None,
                "fault_probability": probability,
                "severity": None,
                "detected_by": ["Supervised LSTM fault predictor"],
                "message": (
                    "Future fault warning produced by the predictive model."
                    if predicted else
                    "No future fault warning produced by the predictive model."
                ),
                "prediction_horizon_seconds": HORIZON_SECONDS,
                "prediction_threshold": threshold,
                "data_source": "synthetic telemetry",
            }
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Exported {len(predictions)} records to {OUTPUT_FILE}")
    print("Current anomaly fields are null because timestamp-aligned anomaly scores are unavailable.")


if __name__ == "__main__":
    main()
