"""Run the trained M2 anomaly and five-minute fault prediction models.

Input is a CSV with one row per router observation. Output is JSON Lines with
one record per router endpoint after the 12-sample history is available.
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    "cpu_utilization", "bandwidth_utilization", "latency",
    "packet_loss", "jitter",
]
SEQUENCE_LENGTH = 12
REQUIRED = ["timestamp", "router_id", *FEATURES]


def _sigmoid(value):
    value = float(np.clip(value, -60.0, 60.0))
    return 1.0 / (1.0 + np.exp(-value))


def _load_artifacts():
    import tensorflow as tf

    if_artifact = joblib.load(ROOT / "models" / "isolation_forest.joblib")
    ae_scaler = joblib.load(ROOT / "data" / "processed" / "lstm_scaler.joblib")
    future_scaler = joblib.load(ROOT / "models" / "predictive_scaler.joblib")

    with (ROOT / "models" / "lstm_anomaly_threshold.json").open(encoding="utf-8") as stream:
        ae_threshold = float(json.load(stream)["threshold"])
    with (ROOT / "models" / "fault_prediction_threshold.json").open(encoding="utf-8") as stream:
        future_info = json.load(stream)

    if_threshold = float(if_artifact["threshold"])
    if_model = if_artifact["model"]
    ae_model = tf.keras.models.load_model(ROOT / "models" / "lstm_autoencoder.keras")
    future_model = tf.keras.models.load_model(ROOT / "models" / "fault_prediction_lstm.keras")
    return if_model, if_threshold, ae_model, ae_scaler, ae_threshold, future_model, future_scaler, future_info


def _make_sequences(values):
    windows = np.lib.stride_tricks.sliding_window_view(
        values, window_shape=SEQUENCE_LENGTH, axis=0
    )
    return windows.transpose(0, 2, 1).copy().astype(np.float32)


def predict_frame(frame, artifacts, data_source="caller-provided telemetry"):
    missing = sorted(set(REQUIRED) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required telemetry columns: {missing}")

    data = frame[REQUIRED].copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="coerce")
    if data["timestamp"].isna().any():
        raise ValueError("timestamp contains invalid or missing values")
    if data["router_id"].isna().any() or (data["router_id"].astype(str).str.strip() == "").any():
        raise ValueError("router_id must be present on every row")
    data[FEATURES] = data[FEATURES].apply(pd.to_numeric, errors="coerce")
    values_all = data[FEATURES].to_numpy(dtype=np.float64)
    if not np.isfinite(values_all).all():
        raise ValueError("Telemetry features must be finite numeric values")

    (if_model, if_threshold, ae_model, ae_scaler, ae_threshold,
     future_model, future_scaler, future_info) = artifacts
    prediction_threshold = float(future_info["threshold"])
    results = []

    for router_id, group in data.sort_values(["router_id", "timestamp"]).groupby("router_id", sort=True):
        group = group.reset_index(drop=True)
        if group["timestamp"].duplicated().any():
            raise ValueError(f"Duplicate timestamps found for router {router_id}")
        raw = group[FEATURES].to_numpy(dtype=np.float32)
        raw_frame = pd.DataFrame(raw, columns=FEATURES)
        if_scores = if_model.decision_function(raw_frame)
        windows = _make_sequences(raw)
        if len(windows) == 0:
            continue

        flattened_windows = pd.DataFrame(
            windows.reshape(-1, len(FEATURES)), columns=FEATURES
        )
        ae_windows = ae_scaler.transform(flattened_windows).reshape(windows.shape).astype(np.float32)
        ae_reconstructed = ae_model.predict(ae_windows, batch_size=256, verbose=0)
        ae_errors = np.mean(np.abs(ae_windows - ae_reconstructed), axis=(1, 2))

        future_windows = future_scaler.transform(flattened_windows).reshape(windows.shape).astype(np.float32)
        future_probabilities = future_model.predict(future_windows, batch_size=256, verbose=0).ravel()

        for endpoint in range(SEQUENCE_LENGTH - 1, len(group)):
            window_index = endpoint - SEQUENCE_LENGTH + 1
            if_anomaly = bool(if_scores[endpoint] < if_threshold)
            ae_anomaly = bool(ae_errors[window_index] > ae_threshold)
            anomaly_detected = if_anomaly or ae_anomaly

            # A threshold-relative score in [0, 1], with 0.5 at the
            # corresponding detector threshold. This is not a probability.
            if_margin = (if_threshold - float(if_scores[endpoint])) / max(abs(if_threshold), 1e-6)
            if_score = 0.5 + 0.5 * np.tanh(if_margin)
            ae_ratio = float(ae_errors[window_index]) / max(ae_threshold, 1e-8)
            ae_score = ae_ratio / (1.0 + ae_ratio)
            anomaly_score = float(max(if_score, ae_score))

            fault_probability = float(future_probabilities[window_index])
            fault_predicted = fault_probability >= prediction_threshold
            detectors = []
            if if_anomaly:
                detectors.append("Isolation Forest")
            if ae_anomaly:
                detectors.append("LSTM Autoencoder")
            if fault_predicted:
                detectors.append("Supervised LSTM fault predictor")

            results.append({
                "device_id": str(router_id),
                "timestamp": group.loc[endpoint, "timestamp"].isoformat(),
                "anomaly_detected": anomaly_detected,
                "anomaly_score": anomaly_score,
                "predicted_fault": (
                    "Potential network fault within the next 5 minutes"
                    if fault_predicted else None
                ),
                "fault_risk": None,
                "fault_probability": fault_probability,
                "severity": None,
                "detected_by": detectors,
                "message": (
                    "Current abnormal telemetry detected."
                    if anomaly_detected else
                    "No current anomaly detected."
                ) + (
                    " A future fault warning was also produced."
                    if fault_predicted else ""
                ),
                "prediction_horizon_seconds": int(future_info.get("prediction_horizon_seconds", 300)),
                "anomaly_score_semantics": "threshold-relative detector score; not a probability",
                "data_source": data_source,
            })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path, help="CSV telemetry input")
    parser.add_argument("output_jsonl", type=Path, help="JSON Lines output path")
    parser.add_argument(
        "--data-source", default="caller-provided telemetry",
        help="Provenance label written to each output record",
    )
    args = parser.parse_args()

    frame = pd.read_csv(args.input_csv)
    records = predict_frame(frame, _load_artifacts(), data_source=args.data_source)
    args.output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with args.output_jsonl.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Wrote {len(records)} prediction records to {args.output_jsonl}")


if __name__ == "__main__":
    main()
