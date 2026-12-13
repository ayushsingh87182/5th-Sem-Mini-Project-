from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

TEST_FILE = ROOT / "data" / "processed" / "test.csv"
PREDICTION_FILE = (
    ROOT / "data" / "predictions"
    / "isolation_forest_results.csv"
)

test = pd.read_csv(TEST_FILE)
predictions = pd.read_csv(PREDICTION_FILE)

# Combine telemetry and model predictions
df = pd.concat(
    [
        test.reset_index(drop=True),
        predictions[
            ["anomaly_score", "predicted_anomaly"]
        ].reset_index(drop=True)
    ],
    axis=1
)

metrics = [
    "cpu_utilization",
    "bandwidth_utilization",
    "latency",
    "packet_loss",
    "jitter"
]

# Separate false positives
fp = df[
    (df["ground_truth_anomaly"] == 0) &
    (df["predicted_anomaly"] == 1)
]

print("=" * 55)
print("ROUTER-LEVEL BEHAVIOUR ANALYSIS")
print("=" * 55)

print("\n1. NORMAL TELEMETRY AVERAGE BY ROUTER")

normal = df[df["ground_truth_anomaly"] == 0]

print(
    normal.groupby("router_id")[metrics]
    .mean()
    .round(3)
)

print("\n2. FALSE POSITIVE METRICS BY ROUTER")

print(
    fp.groupby("router_id")[metrics]
    .mean()
    .round(3)
)

print("\n3. FALSE POSITIVE ANOMALY SCORES BY ROUTER")

print(
    fp.groupby("router_id")["anomaly_score"]
    .agg(["count", "mean", "min", "max"])
    .round(5)
)

print("\n4. ROUTER-LEVEL FALSE POSITIVE RATE")

fp_counts = fp.groupby("router_id").size()

normal_counts = normal.groupby("router_id").size()

fp_rate = (
    fp_counts.reindex(normal_counts.index, fill_value=0)
    / normal_counts
    * 100
)

print(fp_rate.round(3).astype(str) + "%")

print("\nANALYSIS COMPLETED!")

