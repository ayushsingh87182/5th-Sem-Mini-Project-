
from pathlib import Path

import numpy as np
import pandas as pd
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
TRAIN_FILE = DATA_DIR / "lstm_train.npz"
TEST_FILE = DATA_DIR / "lstm_test.npz"

# Load reconstruction errors and test labels
data = np.load(ERROR_FILE)

test_errors = data["errors"]
y_test = data["labels"]

# Load normal training sequences for threshold calibration
train_data = np.load(TRAIN_FILE)
X_train = train_data["X"]

# Load trained model
from tensorflow.keras.models import load_model

model = load_model(
    ROOT / "models" / "lstm_autoencoder.keras"
)

print("Calculating normal training reconstruction errors...")

train_reconstructed = model.predict(
    X_train,
    batch_size=64,
    verbose=1
)

train_errors = np.mean(
    np.abs(X_train - train_reconstructed),
    axis=(1, 2)
)

# Calibrate threshold using normal training errors
threshold = np.percentile(train_errors, 99.9)

# Predict test anomalies
y_pred = (test_errors > threshold).astype(int)

print("\n" + "=" * 55)
print("LSTM AUTOENCODER EVALUATION")
print("=" * 55)

print("Calibrated threshold:", threshold)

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
