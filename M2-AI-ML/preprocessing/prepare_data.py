
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data" / "raw" / "telemetry.csv"
OUTPUT_DIR = ROOT / "data" / "processed"

FEATURES = [
    "cpu_utilization",
    "bandwidth_utilization",
    "latency",
    "packet_loss",
    "jitter"
]

TRAIN_RATIO = 0.80


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading telemetry data...")

    df = pd.read_csv(
        INPUT_FILE,
        parse_dates=["timestamp"]
    )

    df = df.sort_values(
        ["router_id", "timestamp"]
    ).reset_index(drop=True)

    # Calculate chronological position within each router
    positions = df.groupby("router_id").cumcount()

    router_sizes = df.groupby("router_id")[
        "router_id"
    ].transform("size")

    train_limit = (router_sizes * TRAIN_RATIO).astype(int)

    train_mask = positions < train_limit

    # First 80%: training period
    training_period = df[train_mask].copy()

    # Train only on known-normal synthetic observations
    train_df = training_period[
        training_period["ground_truth_anomaly"] == 0
    ][FEATURES].copy()

    # Final 20%: testing period
    test_df = df[~train_mask].copy()

    print("\nSaving prepared datasets...")

    train_path = OUTPUT_DIR / "train.csv"
    test_path = OUTPUT_DIR / "test.csv"

    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)

    print("\n" + "=" * 50)
    print("DATA PREPARATION SUMMARY")
    print("=" * 50)

    print("Original records:", len(df))
    print("Training period records:", len(training_period))
    print("Normal training records:", len(train_df))
    print("Testing records:", len(test_df))

    print("\nTest anomaly distribution:")
    print(test_df["anomaly_type"].value_counts())

    print("\nTraining features:", train_df.columns.tolist())
    print("Testing features available:", FEATURES)

    print("\nSaved files:")
    print(train_path)
    print(test_path)

    print("\nDATA PREPARATION COMPLETED!")


if __name__ == "__main__":
    main()
