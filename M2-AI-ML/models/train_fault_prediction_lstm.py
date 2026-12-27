
from pathlib import Path
import json
import random

import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.metrics import (
    precision_recall_curve,
    precision_score,
    recall_score,
    f1_score,
)


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models"

TRAIN_FILE = DATA_DIR / "predictive_train.npz"
VALIDATION_FILE = DATA_DIR / "predictive_validation.npz"

MODEL_FILE = MODEL_DIR / "fault_prediction_lstm.keras"
THRESHOLD_FILE = MODEL_DIR / "fault_prediction_threshold.json"
HISTORY_FILE = MODEL_DIR / "fault_prediction_training_history.csv"

RANDOM_SEED = 42
EPOCHS = 30
BATCH_SIZE = 256


def load_dataset(file_path):

    data = np.load(file_path)

    X = data["X"].astype(np.float32)
    y = data["y"].astype(np.int8)

    return X, y


def main():

    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)
    tf.random.set_seed(RANDOM_SEED)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("MLPS - SUPERVISED LSTM FAULT PREDICTION")
    print("=" * 60)

    print("\nLoading prepared datasets...")

    X_train, y_train = load_dataset(TRAIN_FILE)
    X_val, y_val = load_dataset(VALIDATION_FILE)

    if np.unique(y_val).size < 2:
        raise ValueError(
            "Validation data must contain both classes to select a fault "
            "probability threshold. Check event placement and split dates."
        )

    print("Training shape:", X_train.shape)
    print("Validation shape:", X_val.shape)

    positive_count = int(np.sum(y_train == 1))
    negative_count = int(np.sum(y_train == 0))

    if positive_count == 0 or negative_count == 0:
        raise ValueError(
            "Predictive training requires both positive and negative labels; "
            f"found positive={positive_count}, negative={negative_count}."
        )

    print("\nTraining class distribution:")
    print("Normal:", negative_count)
    print("Future fault:", positive_count)

    # Handle class imbalance.
    # Give both classes approximately equal total weight.
    total = len(y_train)

    class_weights = {
        0: total / (2 * negative_count),
        1: total / (2 * positive_count),
    }

    print("\nClass weights:", class_weights)

    print("\nBuilding LSTM classifier...")

    model = tf.keras.Sequential([
        tf.keras.layers.Input(
            shape=(X_train.shape[1], X_train.shape[2])
        ),

        tf.keras.layers.LSTM(
            64,
            return_sequences=False
        ),

        tf.keras.layers.Dropout(0.2),

        tf.keras.layers.Dense(
            32,
            activation="relu"
        ),

        tf.keras.layers.Dropout(0.2),

        tf.keras.layers.Dense(
            1,
            activation="sigmoid"
        )
    ])

    model.compile(
        optimizer=tf.keras.optimizers.Adam(
            learning_rate=0.001
        ),

        loss="binary_crossentropy",

        metrics=[
            tf.keras.metrics.AUC(
                curve="PR",
                name="pr_auc"
            ),

            tf.keras.metrics.Precision(name="precision"),

            tf.keras.metrics.Recall(name="recall"),
        ]
    )

    model.summary()

    callbacks = [

        tf.keras.callbacks.EarlyStopping(
            monitor="val_pr_auc",
            mode="max",
            patience=5,
            restore_best_weights=True,
            verbose=1
        ),

        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(MODEL_FILE),
            monitor="val_pr_auc",
            mode="max",
            save_best_only=True,
            verbose=1
        ),

        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_pr_auc",
            mode="max",
            factor=0.5,
            patience=2,
            min_lr=0.00001,
            verbose=1
        )
    ]

    print("\nStarting training...")

    history = model.fit(
        X_train,
        y_train,

        validation_data=(X_val, y_val),

        epochs=EPOCHS,
        batch_size=BATCH_SIZE,

        class_weight=class_weights,

        callbacks=callbacks,

        verbose=1
    )

    # Save training history
    pd.DataFrame(history.history).to_csv(
        HISTORY_FILE,
        index=False
    )

    # Load the best saved model
    model = tf.keras.models.load_model(MODEL_FILE)

    print("\nSelecting threshold using validation data...")

    val_probabilities = model.predict(
        X_val,
        batch_size=BATCH_SIZE,
        verbose=1
    ).ravel()

    precision, recall, thresholds = precision_recall_curve(
        y_val,
        val_probabilities
    )

    if len(thresholds) == 0:
        raise ValueError("Validation predictions did not produce threshold candidates")

    # Select the threshold with the best validation F1.
    f1_scores = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-8)
    )

    best_index = int(np.argmax(f1_scores))

    best_threshold = float(thresholds[best_index])

    val_predictions = (
        val_probabilities >= best_threshold
    ).astype(np.int8)

    val_precision = precision_score(
        y_val,
        val_predictions,
        zero_division=0
    )

    val_recall = recall_score(
        y_val,
        val_predictions,
        zero_division=0
    )

    val_f1 = f1_score(
        y_val,
        val_predictions,
        zero_division=0
    )

    threshold_info = {
        "prediction_horizon_seconds": 300,
        "sequence_length": 12,
        "threshold": best_threshold,
        "validation_precision": float(val_precision),
        "validation_recall": float(val_recall),
        "validation_f1": float(val_f1),
        "threshold_selection": "maximum validation F1"
    }

    with open(THRESHOLD_FILE, "w") as file:
        json.dump(threshold_info, file, indent=4)

    print("\n" + "=" * 60)
    print("LSTM FAULT PREDICTION TRAINING COMPLETE")
    print("=" * 60)

    print("Selected threshold:", round(best_threshold, 6))
    print("Validation precision:", round(val_precision, 4))
    print("Validation recall:", round(val_recall, 4))
    print("Validation F1:", round(val_f1, 4))

    print("\nSaved files:")
    print(MODEL_FILE)
    print(THRESHOLD_FILE)
    print(HISTORY_FILE)


if __name__ == "__main__":
    main()
