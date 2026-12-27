
from pathlib import Path

import numpy as np
import pandas as pd
import json
from sklearn.metrics import (
    confusion_matrix,
    classification_report,
    precision_score,
    recall_score,
    f1_score
)

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "processed"

ERROR_FILE = DATA_DIR / "lstm_reconstruction_errors.npz"
VALIDATION_FILE = DATA_DIR / "lstm_validation.npz"
TEST_FILE = DATA_DIR / "lstm_test.npz"
MODEL_DIR = ROOT / "models"
THRESHOLD_FILE = MODEL_DIR / "lstm_anomaly_threshold.json"

# Load reconstruction errors and test labels
data = np.load(ERROR_FILE)

test_errors = data["errors"]
y_test = data["labels"]

# Load held-out normal validation sequences for threshold calibration
validation_data = np.load(VALIDATION_FILE)
X_validation = validation_data["X"]

# Load trained model
from tensorflow.keras.models import load_model

model = load_model(
    ROOT / "models" / "lstm_autoencoder.keras"
)

print("Calculating held-out normal validation reconstruction errors...")

validation_reconstructed = model.predict(
    X_validation,
    batch_size=64,
    verbose=1
)

validation_errors = np.mean(
    np.abs(X_validation - validation_reconstructed),
    axis=(1, 2)
)

# Calibrate threshold using a later, held-out normal validation period.
threshold = float(np.percentile(validation_errors, 99.9))
with THRESHOLD_FILE.open("w", encoding="utf-8") as stream:
    json.dump({
        "threshold": threshold,
        "validation_percentile": 99.9,
        "calibration": "held-out normal chronological validation sequences",
        "sequence_length": 12,
    }, stream, indent=2)

# Predict test anomalies
y_pred = (test_errors > threshold).astype(int)

print("\n" + "=" * 55)
print("LSTM AUTOENCODER EVALUATION")
print("=" * 55)

print("Calibrated threshold:", threshold)
print("Saved threshold:", THRESHOLD_FILE)

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

print("\nClassification Report:")
print(classification_report(
    y_test,
    y_pred,
    target_names=["Normal", "Anomaly"],
    zero_division=0
))

print("Precision:", precision_score(y_test, y_pred, zero_division=0))
print("Recall:", recall_score(y_test, y_pred, zero_division=0))
print("F1 Score:", f1_score(y_test, y_pred, zero_division=0))

print("\nPredicted anomalies:", int(y_pred.sum()))
print("Actual anomalies:", int(y_test.sum()))

results = pd.DataFrame({
    "actual": y_test,
    "predicted": y_pred,
    "reconstruction_error": test_errors
})

results.to_csv(
    DATA_DIR / "lstm_evaluation_results.csv",
    index=False
)

print("\nSaved: data/processed/lstm_evaluation_results.csv")
