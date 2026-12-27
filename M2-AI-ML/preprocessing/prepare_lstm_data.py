
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler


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

TRAIN_RATIO = 0.70
VALIDATION_RATIO = 0.10
SEQUENCE_LENGTH = 12
TRAIN_STRIDE = 5
TEST_STRIDE = 1


def create_sequences(df, scaler, training):
    sequences = []
    labels = []
    metadata = []

    for router_id, group in df.groupby("router_id", sort=True):

        group = group.sort_values("timestamp").reset_index(drop=True)

        values = scaler.transform(
            group[FEATURES]
        ).astype(np.float32)

        anomaly_flags = group["ground_truth_anomaly"].to_numpy()
        fault_types = group["anomaly_type"].to_numpy()
        timestamps = group["timestamp"].to_numpy()

        stride = TRAIN_STRIDE if training else TEST_STRIDE

        for start in range(
            0,
            len(group) - SEQUENCE_LENGTH + 1,
            stride
        ):
            end = start + SEQUENCE_LENGTH

            window_flags = anomaly_flags[start:end]

            # Training uses only completely normal windows
            if training and np.any(window_flags != 0):
                continue

            sequences.append(values[start:end])

            if not training:
                is_anomaly = int(np.any(window_flags != 0))
                labels.append(is_anomaly)

                faults = sorted(set(
                    fault_types[start:end]
                ) - {"normal"})

                fault_type = (
                    "normal" if not faults
                    else ",".join(faults)
                )

                metadata.append({
                    "router_id": router_id,
                    "window_start": timestamps[start],
                    "window_end": timestamps[end - 1],
                    "ground_truth_anomaly": is_anomaly,
                    "anomaly_type": fault_type
                })

    X = np.asarray(sequences, dtype=np.float32)

    if training:
        return X

    return X, np.asarray(labels, dtype=np.int8), pd.DataFrame(metadata)


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading raw telemetry...")

    df = pd.read_csv(
        INPUT_FILE,
        parse_dates=["timestamp"]
    )

    df = df.sort_values(
        ["router_id", "timestamp"]
    ).reset_index(drop=True)

    train_parts = []
    validation_parts = []
    test_parts = []

    for router_id, group in df.groupby("router_id", sort=True):

        group = group.sort_values("timestamp").reset_index(drop=True)

        train_end = int(len(group) * TRAIN_RATIO)
        validation_end = int(len(group) * (TRAIN_RATIO + VALIDATION_RATIO))

        train_parts.append(group.iloc[:train_end].copy())
        validation_parts.append(group.iloc[train_end:validation_end].copy())
        test_parts.append(group.iloc[validation_end:].copy())

    train_df = pd.concat(train_parts, ignore_index=True)
    validation_df = pd.concat(validation_parts, ignore_index=True)
    test_df = pd.concat(test_parts, ignore_index=True)

    # Fit the scaler only on normal observations from the training period.
    normal_train = train_df[
        train_df["ground_truth_anomaly"] == 0
    ]

    print("Fitting feature scaler...")

    scaler = StandardScaler()
    scaler.fit(normal_train[FEATURES])

    print("Creating training sequences...")

    X_train = create_sequences(
        train_df, scaler, training=True
    )

    print("Creating validation sequences from normal telemetry...")

    X_validation = create_sequences(
        validation_df, scaler, training=True
    )

    print("Creating testing sequences...")

    X_test, y_test, metadata = create_sequences(
        test_df, scaler, training=False
    )

    print("\nSaving LSTM datasets...")

    np.savez_compressed(
        OUTPUT_DIR / "lstm_train.npz",
        X=X_train
    )

    np.savez_compressed(
        OUTPUT_DIR / "lstm_validation.npz",
        X=X_validation
    )

    np.savez_compressed(
        OUTPUT_DIR / "lstm_test.npz",
        X=X_test,
        y=y_test
    )

    metadata.to_csv(
        OUTPUT_DIR / "lstm_test_metadata.csv",
        index=False
    )

    joblib.dump(
        scaler,
        OUTPUT_DIR / "lstm_scaler.joblib"
    )

    print("\n" + "=" * 50)
    print("LSTM DATA PREPARATION SUMMARY")
    print("=" * 50)

    print("Training sequences:", len(X_train))
    print("Validation normal sequences:", len(X_validation))
    print("Testing sequences:", len(X_test))
    print("Sequence shape:", X_train.shape[1:])
    print("Training anomaly windows:", 0)
    print("Testing anomaly windows:", int(y_test.sum()))
    print("Testing normal windows:", int((y_test == 0).sum()))

    print("\nSaved files:")
    print("data/processed/lstm_train.npz")
    print("data/processed/lstm_validation.npz")
    print("data/processed/lstm_test.npz")
    print("data/processed/lstm_test_metadata.csv")
    print("data/processed/lstm_scaler.joblib")

    print("\nLSTM DATA PREPARATION COMPLETED!")


if __name__ == "__main__":
    main()
