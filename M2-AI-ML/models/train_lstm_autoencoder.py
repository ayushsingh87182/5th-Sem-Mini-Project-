
from pathlib import Path
import os

import numpy as np
import tensorflow as tf
from tensorflow.keras import Model
from tensorflow.keras.layers import (
    Input,
    LSTM,
    RepeatVector,
    TimeDistributed,
    Dense
)
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models"

TRAIN_FILE = DATA_DIR / "lstm_train.npz"
VALIDATION_FILE = DATA_DIR / "lstm_validation.npz"
TEST_FILE = DATA_DIR / "lstm_test.npz"

MODEL_FILE = MODEL_DIR / "lstm_autoencoder.keras"

SEQUENCE_LENGTH = 12
FEATURE_COUNT = 5

EPOCHS = int(os.getenv("MLPS_LSTM_AE_EPOCHS", "30"))
BATCH_SIZE = int(os.getenv("MLPS_LSTM_AE_BATCH_SIZE", "64"))


def main():

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("MLPS - LSTM AUTOENCODER TRAINING")
    print("=" * 55)

    print("\nLoading training data...")

    train_data = np.load(TRAIN_FILE)
    X_train = train_data["X"]

    validation_data = np.load(VALIDATION_FILE)
    X_validation = validation_data["X"]

    print("Training shape:", X_train.shape)
    print("Validation shape:", X_validation.shape)

    print("\nLoading testing data...")

    test_data = np.load(TEST_FILE)
    X_test = test_data["X"]
    y_test = test_data["y"]

    print("Testing shape:", X_test.shape)

    # Build lightweight LSTM Autoencoder
    print("\nBuilding LSTM Autoencoder...")

    inputs = Input(
        shape=(SEQUENCE_LENGTH, FEATURE_COUNT)
    )

    encoded = LSTM(
        32,
        activation="tanh",
        return_sequences=False
    )(inputs)

    decoded = RepeatVector(SEQUENCE_LENGTH)(encoded)

    decoded = LSTM(
        32,
        activation="tanh",
        return_sequences=True
    )(decoded)

    outputs = TimeDistributed(
        Dense(FEATURE_COUNT)
    )(decoded)

    model = Model(inputs, outputs)

    model.compile(
        optimizer="adam",
        loss="mae"
    )

    model.summary()

    callbacks = [
        EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True
        ),
        ModelCheckpoint(
            MODEL_FILE,
            monitor="val_loss",
            save_best_only=True
        )
    ]

    print("\nStarting training...")

    history = model.fit(
        X_train,
        X_train,
        validation_data=(X_validation, X_validation),
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        shuffle=True,
        callbacks=callbacks,
        verbose=1
    )

    print("\nCalculating reconstruction errors...")

    reconstructed = model.predict(
        X_test,
        batch_size=BATCH_SIZE,
        verbose=1
    )

    reconstruction_errors = np.mean(
        np.abs(X_test - reconstructed),
        axis=(1, 2)
    )

    print("\n" + "=" * 55)
    print("LSTM AUTOENCODER TRAINING SUMMARY")
    print("=" * 55)

    print("Best validation loss:", min(history.history["val_loss"]))
    print("Normal test windows:", int(np.sum(y_test == 0)))
    print("Anomalous test windows:", int(np.sum(y_test == 1)))

    print("\nReconstruction error:")
    print("Mean:", float(np.mean(reconstruction_errors)))
    print("Std:", float(np.std(reconstruction_errors)))
    print("Minimum:", float(np.min(reconstruction_errors)))
    print("Maximum:", float(np.max(reconstruction_errors)))

    np.savez_compressed(
        DATA_DIR / "lstm_reconstruction_errors.npz",
        errors=reconstruction_errors,
        labels=y_test
    )

    print("\nSaved:")
    print("models/lstm_autoencoder.keras")
    print("data/processed/lstm_reconstruction_errors.npz")

    print("\nTRAINING COMPLETED!")


if __name__ == "__main__":
    main()
