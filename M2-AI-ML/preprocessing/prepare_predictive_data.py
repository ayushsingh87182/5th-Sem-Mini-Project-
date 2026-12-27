
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data" / "raw" / "predictive_telemetry.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models"

FEATURES = [
    "cpu_utilization",
    "bandwidth_utilization",
    "latency",
    "packet_loss",
    "jitter",
]

TARGET = "future_fault_within_5m"

SEQUENCE_LENGTH = 12

TRAIN_RATIO = 0.70
VALIDATION_RATIO = 0.15


def create_sequences(features, labels, sequence_length=SEQUENCE_LENGTH):

    if len(features) < sequence_length:
        raise ValueError("Not enough rows to create sequences")

    windows = np.lib.stride_tricks.sliding_window_view(
        features,
        window_shape=sequence_length,
        axis=0
    )

    # Convert (samples, features, timesteps)
    # into (samples, timesteps, features)
    X = windows.transpose(0, 2, 1).copy()

    y = labels[sequence_length - 1:].copy()

    return X.astype(np.float32), y.astype(np.int8)


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading predictive telemetry...")

    df = pd.read_csv(INPUT_FILE)

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

    df = df.sort_values(
        ["router_id", "timestamp"]
    ).reset_index(drop=True)

    # Verify required columns
    required = FEATURES + [TARGET, "router_id", "timestamp"]

    missing = set(required) - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if df[required].isnull().any().any():
        raise ValueError("Missing values detected")

    # Chronological split within each router
    train_parts = []
    validation_parts = []
    test_parts = []

    for router_id, group in df.groupby("router_id", sort=True):

        group = group.reset_index(drop=True)

        n = len(group)

        train_end = int(n * TRAIN_RATIO)

        validation_end = int(
            n * (TRAIN_RATIO + VALIDATION_RATIO)
        )

        train_parts.append(group.iloc[:train_end])

        validation_parts.append(
            group.iloc[train_end:validation_end]
        )

        test_parts.append(group.iloc[validation_end:])

    train_df = pd.concat(train_parts, ignore_index=True)

    validation_df = pd.concat(
        validation_parts,
        ignore_index=True
    )

    test_df = pd.concat(test_parts, ignore_index=True)

    print("\nChronological split:")
    print("Training rows:", len(train_df))
    print("Validation rows:", len(validation_df))
    print("Testing rows:", len(test_df))

    # Fit scaler ONLY on training telemetry
    print("\nFitting feature scaler...")

    scaler = StandardScaler()

    scaler.fit(train_df[FEATURES])

    joblib.dump(
        scaler,
        MODEL_DIR / "predictive_scaler.joblib"
    )

    datasets = {
        "train": train_df,
        "validation": validation_df,
        "test": test_df,
    }

    prepared = {}

    for split_name, split_df in datasets.items():

        print(f"\nPreparing {split_name} sequences...")

        X_parts = []
        y_parts = []

        for router_id, group in split_df.groupby(
            "router_id",
            sort=True
        ):

            group = group.reset_index(drop=True)

            values = scaler.transform(
                group[FEATURES]
            ).astype(np.float32)

            labels = group[TARGET].to_numpy(dtype=np.int8)

            X, y = create_sequences(values, labels)

            X_parts.append(X)
            y_parts.append(y)

        X_final = np.concatenate(X_parts, axis=0)

        y_final = np.concatenate(y_parts, axis=0)

        prepared[split_name] = (X_final, y_final)

        print("Sequences:", len(X_final))
        print("Positive labels:", int(y_final.sum()))
        print("Negative labels:", int((y_final == 0).sum()))

    # Save independent datasets
    for split_name, (X, y) in prepared.items():

        output_file = OUTPUT_DIR / f"predictive_{split_name}.npz"

        np.savez(
            output_file,
            X=X,
            y=y
        )

        print(f"Saved: {output_file}")

    print("\n" + "=" * 55)
    print("PREDICTIVE DATA PREPARATION COMPLETE")
    print("=" * 55)

    print("Sequence shape:", prepared["train"][0].shape[1:])
    print("Scaler: models/predictive_scaler.joblib")


if __name__ == "__main__":
    main()
