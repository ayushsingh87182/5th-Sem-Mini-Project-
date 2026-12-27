
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score
)


ROOT = Path(__file__).resolve().parents[1]

TRAIN_FILE = ROOT / "data" / "processed" / "train.csv"
TEST_FILE = ROOT / "data" / "processed" / "test.csv"

MODEL_FILE = ROOT / "models" / "isolation_forest.joblib"
PREDICTION_FILE = (
    ROOT / "data" / "predictions"
    / "isolation_forest_results.csv"
)

FEATURES = [
    "cpu_utilization",
    "bandwidth_utilization",
    "latency",
    "packet_loss",
    "jitter"
]

TARGET_VALIDATION_FPR = 0.001


def main():

    print("=" * 55)
    print("MLPS - ISOLATION FOREST V2")
    print("=" * 55)

    train_df = pd.read_csv(TRAIN_FILE)
    test_df = pd.read_csv(TEST_FILE)

    # Separate model-fitting and threshold-calibration data
    X_train, X_validation = train_test_split(
        train_df[FEATURES],
        test_size=0.20,
        random_state=42
    )

    X_test = test_df[FEATURES]
    y_test = test_df["ground_truth_anomaly"]

    print("\nDataset sizes:")
    print("Model training:", len(X_train))
    print("Threshold validation:", len(X_validation))
    print("Final testing:", len(X_test))

    # Train Isolation Forest
    model = IsolationForest(
        n_estimators=200,
        max_samples="auto",
        contamination="auto",
        random_state=42,
        n_jobs=-1
    )

    print("\nTraining Isolation Forest...")
    model.fit(X_train)

    # Calibrate threshold on unseen normal validation observations
    print("\nCalibrating threshold...")

    validation_scores = model.decision_function(X_validation)

    threshold = np.percentile(
        validation_scores,
        TARGET_VALIDATION_FPR * 100
    )

    print("Target validation FPR:", TARGET_VALIDATION_FPR)
    print("Calibrated threshold:", round(threshold, 6))

    validation_predictions = (
        validation_scores < threshold
    ).astype(int)

    actual_validation_fpr = validation_predictions.mean()

    print(
        "Observed validation FPR:",
        f"{actual_validation_fpr * 100:.4f}%"
    )

    # Evaluate once on untouched test data
    print("\nEvaluating final test dataset...")

    test_scores = model.decision_function(X_test)

    predictions = (test_scores < threshold).astype(int)

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            target_names=["Normal", "Anomaly"],
            zero_division=0
        )
    )

    print("\nSummary:")
    print(
        "Precision:",
        round(precision_score(y_test, predictions, zero_division=0), 4)
    )

    print(
        "Recall:",
        round(recall_score(y_test, predictions, zero_division=0), 4)
    )

    print(
        "F1 Score:",
        round(f1_score(y_test, predictions, zero_division=0), 4)
    )

    # Save predictions
    results = test_df[
        ["timestamp", "router_id", "anomaly_type", "ground_truth_anomaly"]
    ].copy()

    results["anomaly_score"] = test_scores
    results["predicted_anomaly"] = predictions

    PREDICTION_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    results.to_csv(PREDICTION_FILE, index=False)

    # Save model and threshold
    artifact = {
        "model": model,
        "threshold": float(threshold),
        "features": FEATURES,
        "target_validation_fpr": TARGET_VALIDATION_FPR
    }

    joblib.dump(artifact, MODEL_FILE)

    print("\nModel saved:", MODEL_FILE)
    print("Predictions saved:", PREDICTION_FILE)

    print("\nISOLATION FOREST V2 COMPLETED!")


if __name__ == "__main__":
    main()
