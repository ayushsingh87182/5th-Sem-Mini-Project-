from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

FILE = (
    ROOT / "data" / "predictions"
    / "isolation_forest_results.csv"
)

df = pd.read_csv(FILE)

print("=" * 55)
print("MLPS - FALSE POSITIVE ANALYSIS")
print("=" * 55)

# 1. Overall prediction distribution
print("\n1. PREDICTION DISTRIBUTION")

print(
    df["predicted_anomaly"]
    .value_counts()
    .rename(index={0: "Predicted Normal", 1: "Predicted Anomaly"})
)

# 2. False positives
false_positives = df[
    (df["ground_truth_anomaly"] == 0) &
    (df["predicted_anomaly"] == 1)
]

print("\n2. FALSE POSITIVE COUNT")
print(len(false_positives))

# 3. False positives by router
print("\n3. FALSE POSITIVES BY ROUTER")

print(
    false_positives["router_id"]
    .value_counts()
    .sort_index()
)

# 4. Genuine anomalies by type
true_positives = df[
    (df["ground_truth_anomaly"] == 1) &
    (df["predicted_anomaly"] == 1)
]

print("\n4. DETECTED ANOMALIES BY TYPE")

print(true_positives["anomaly_type"].value_counts())

# 5. Average anomaly score by actual class
print("\n5. ANOMALY SCORE DISTRIBUTION")

print(
    df.groupby("ground_truth_anomaly")["anomaly_score"]
    .describe()
    .round(5)
)

# 6. False positives by router and metric context
print("\n6. FALSE POSITIVE ANOMALY TYPES")

print(false_positives["anomaly_type"].value_counts())

print("\nANALYSIS COMPLETED!")
