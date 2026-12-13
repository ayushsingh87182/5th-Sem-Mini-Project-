
from pathlib import Path

import pandas as pd


# Project paths
ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = ROOT / "data" / "raw" / "telemetry.csv"
OUTPUT_FILE = ROOT / "data" / "processed" / "eda_summary.csv"

# Load dataset
print("Loading telemetry dataset...")

df = pd.read_csv(INPUT_FILE, parse_dates=["timestamp"])

metrics = [
    "cpu_utilization",
    "bandwidth_utilization",
    "latency",
    "packet_loss",
    "jitter"
]

print("\n" + "=" * 55)
print("MLPS - EXPLORATORY DATA ANALYSIS")
print("=" * 55)

# 1. Dataset dimensions
print("\n1. DATASET INFORMATION")
print("Rows:", len(df))
print("Columns:", len(df.columns))
print("Routers:", df["router_id"].nunique())

# 2. Missing values
print("\n2. MISSING VALUES")
print(df.isnull().sum())

# 3. Duplicate records
print("\n3. DUPLICATE CHECK")
duplicates = df.duplicated(
    subset=["timestamp", "router_id"]
).sum()

print("Duplicate router readings:", duplicates)

# 4. Timestamp interval
print("\n4. TIMESTAMP INTERVAL")

time_differences = (
    df.sort_values(["router_id", "timestamp"])
    .groupby("router_id")["timestamp"]
    .diff()
    .dropna()
)

print(time_differences.value_counts().head())

# 5. Records per router
print("\n5. RECORDS PER ROUTER")
print(df["router_id"].value_counts().sort_index())

# 6. Anomaly distribution
print("\n6. ANOMALY DISTRIBUTION")

anomaly_counts = df["anomaly_type"].value_counts()

print(anomaly_counts)

print(
    "\nAnomaly percentage:",
    round(df["ground_truth_anomaly"].mean() * 100, 3),
    "%"
)

# 7. Statistical summary
print("\n7. TELEMETRY STATISTICS")
print(df[metrics].describe().round(2))

# 8. Statistics by anomaly type
print("\n8. METRICS BY ANOMALY TYPE")

print(
    df.groupby("anomaly_type")[metrics]
    .mean()
    .round(2)
)

# 9. Validate metric boundaries
print("\n9. METRIC RANGE VALIDATION")

limits = {
    "cpu_utilization": (0, 100),
    "bandwidth_utilization": (0, 100),
    "latency": (1, 500),
    "packet_loss": (0, 100),
    "jitter": (0, 100)
}

for metric, (minimum, maximum) in limits.items():

    invalid = (
        (df[metric] < minimum) |
        (df[metric] > maximum)
    ).sum()

    print(f"{metric}: {invalid} invalid records")

# 10. Ground-truth consistency
print("\n10. LABEL CONSISTENCY")

expected_labels = (
    df["anomaly_type"] != "normal"
).astype("int8")

label_mismatches = (
    df["ground_truth_anomaly"] != expected_labels
).sum()

print("Label mismatches:", label_mismatches)

# Save anomaly summary
summary = (
    df.groupby("anomaly_type")[metrics]
    .agg(["mean", "min", "max"])
    .round(3)
)

summary.to_csv(OUTPUT_FILE)

print("\nEDA summary saved to:", OUTPUT_FILE)

print("\nEDA COMPLETED SUCCESSFULLY!")
