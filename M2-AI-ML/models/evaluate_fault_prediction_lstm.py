
from pathlib import Path
import json

import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.metrics import (
    confusion_matrix,
    classification_report,
    precision_score,
    recall_score,
    f1_score,
    average_precision_score,
    roc_auc_score,
)


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models"

TEST_FILE = DATA_DIR / "predictive_test.npz"
MODEL_FILE = MODEL_DIR / "fault_prediction_lstm.keras"
THRESHOLD_FILE = MODEL_DIR / "fault_prediction_threshold.json"

OUTPUT_FILE = MODEL_DIR / "fault_prediction_test_results.csv"


def main():

    print("=" * 60)
    print("MLPS - LSTM FAULT PREDICTION EVALUATION")
    print("=" * 60)

    print("\nLoading test dataset...")

    data = np.load(TEST_FILE)

    X_test = data["X"].astype(np.float32)
    y_test = data["y"].astype(np.int8)

    with open(THRESHOLD_FILE, "r") as file:
        threshold_info = json.load(file)

    threshold = float(threshold_info["threshold"])

    print("Test sequences:", len(X_test))
    print("Actual future-fault samples:", int(y_test.sum()))
    print("Threshold:", threshold)

    print("\nLoading trained model...")

    model = tf.keras.models.load_model(MODEL_FILE)

    print("\nGenerating test predictions...")

    probabilities = model.predict(
        X_test,
        batch_size=256,
        verbose=1
    ).ravel()

    predictions = (
        probabilities >= threshold
    ).astype(np.int8)

    # Classification metrics
    precision = precision_score(
        y_test,
        predictions,
        zero_division=0
    )

    recall = recall_score(
        y_test,
        predictions,
        zero_division=0
    )

    f1 = f1_score(
        y_test,
        predictions,
        zero_division=0
    )

    # Ranking metrics need positive examples; ROC-AUC also needs both classes.
    has_positive = bool(np.any(y_test == 1))
    has_negative = bool(np.any(y_test == 0))
    average_precision = (
        average_precision_score(y_test, probabilities)
        if has_positive else float("nan")
    )
    roc_auc = (
        roc_auc_score(y_test, probabilities)
        if has_positive and has_negative else float("nan")
    )

    tn, fp, fn, tp = confusion_matrix(
        y_test,
        predictions,
        labels=[0, 1]
    ).ravel()

    false_positive_rate = (
        fp / (fp + tn)
        if (fp + tn) > 0 else 0
    )

    specificity = (
        tn / (tn + fp)
        if (tn + fp) > 0 else 0
    )

    prevalence = float(np.mean(y_test))

    # Save predictions for further investigation
    results = pd.DataFrame({
        "actual_future_fault": y_test,
        "predicted_probability": probabilities,
        "predicted_future_fault": predictions,
    })

    results.to_csv(OUTPUT_FILE, index=False)

    print("\n" + "=" * 60)
    print("TEST SET RESULTS")
    print("=" * 60)

    print("\nConfusion Matrix:")
    print("                 Predicted Normal | Predicted Fault")
    print(f"Actual Normal:       {tn:8d}     | {fp:8d}")
    print(f"Actual Fault:        {fn:8d}     | {tp:8d}")

    print("\nClassification Metrics:")
    print(f"Precision:           {precision:.4f}")
    print(f"Recall:              {recall:.4f}")
    print(f"F1 Score:            {f1:.4f}")
    if has_positive:
        print(f"Average Precision:   {average_precision:.4f}")
    else:
        print("Average Precision:   unavailable (test set has no positives)")
    if has_positive and has_negative:
        print(f"ROC-AUC:             {roc_auc:.4f}")
    else:
        print("ROC-AUC:             unavailable (test set must contain both classes)")
    print(f"Specificity:         {specificity:.4f}")
    print(f"False Positive Rate: {false_positive_rate:.4%}")

    print("\nPrediction Summary:")
    print("Actual positive samples:", int(y_test.sum()))
    print("Predicted positive samples:", int(predictions.sum()))
    print("False positives:", int(fp))
    print("Missed warning samples:", int(fn))
    print(f"Test positive prevalence: {prevalence:.4%}")

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            target_names=["Normal", "Future Fault"],
            zero_division=0
        )
    )

    print("\nSaved detailed predictions:")
    print(OUTPUT_FILE)

    print("\nEvaluation complete.")


if __name__ == "__main__":
    main()
