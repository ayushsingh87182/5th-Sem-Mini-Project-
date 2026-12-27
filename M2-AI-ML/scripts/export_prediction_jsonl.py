"""Export combined M2 test predictions using the M4-compatible record shape."""

import sys
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.predict_telemetry import _load_artifacts, predict_frame

RAW_FILE = ROOT / "data" / "raw" / "predictive_telemetry.csv"
OUTPUT_FILE = ROOT / "data" / "predictions" / "predictive_test.jsonl"
FEATURES = [
    "cpu_utilization", "bandwidth_utilization", "latency",
    "packet_loss", "jitter",
]
REQUIRED = ["timestamp", "router_id", *FEATURES]
SEQUENCE_LENGTH = 12
TEST_START_RATIO = 0.85


def main():
    telemetry = pd.read_csv(RAW_FILE)
    missing = sorted(set(REQUIRED) - set(telemetry.columns))
    if missing:
        raise ValueError(f"Missing telemetry columns: {missing}")

    test_parts = []
    expected_records = 0
    for _, group in telemetry.sort_values(["router_id", "timestamp"]).groupby("router_id", sort=True):
        split_start = int(len(group) * TEST_START_RATIO)
        test_group = group.iloc[split_start:]
        test_parts.append(test_group[REQUIRED])
        expected_records += max(0, len(test_group) - SEQUENCE_LENGTH + 1)

    test_telemetry = pd.concat(test_parts, ignore_index=True)
    records = predict_frame(
        test_telemetry,
        _load_artifacts(),
        data_source="simulator-generated project dataset",
    )
    if len(records) != expected_records:
        raise ValueError(
            f"Expected {expected_records} prediction records, got {len(records)}. "
            "Refusing to export misaligned predictions."
        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Exported {len(records)} combined M2 records to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
