
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

RAW_FILE = ROOT / "data" / "raw" / "predictive_telemetry.csv"
PREDICTION_FILE = ROOT / "models" / "fault_prediction_test_results.csv"

OUTPUT_FILE = ROOT / "models" / "fault_event_evaluation.csv"

INTERVAL_SECONDS = 5
HORIZON_SECONDS = 300
SEQUENCE_LENGTH = 12

TRAIN_RATIO = 0.70
VALIDATION_RATIO = 0.15


def main():

    print("=" * 65)
    print("MLPS - EVENT-LEVEL FAULT PREDICTION EVALUATION")
    print("=" * 65)

    df = pd.read_csv(RAW_FILE)
    predictions = pd.read_csv(PREDICTION_FILE)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True
    )

    df = df.sort_values(
        ["router_id", "timestamp"]
    ).reset_index(drop=True)

    prediction_offset = 0
    event_results = []

    for router_id, group in df.groupby("router_id", sort=True):

        group = group.reset_index(drop=True)

        n = len(group)

        validation_end = int(
            n * (TRAIN_RATIO + VALIDATION_RATIO)
        )

        test_group = group.iloc[validation_end:].reset_index(drop=True)

        # Each test sequence corresponds to an endpoint
        # after the first SEQUENCE_LENGTH - 1 rows.
        usable_rows = len(test_group) - SEQUENCE_LENGTH + 1

        router_predictions = predictions.iloc[
            prediction_offset:
            prediction_offset + usable_rows
        ].reset_index(drop=True)

        prediction_offset += usable_rows

        if len(router_predictions) != usable_rows:
            raise ValueError(
                f"Prediction alignment error for {router_id}"
            )

        # Align each prediction with its sequence endpoint.
        aligned = test_group.iloc[
            SEQUENCE_LENGTH - 1:
        ].copy().reset_index(drop=True)

        aligned["predicted"] = router_predictions[
            "predicted_future_fault"
        ].to_numpy()

        aligned["probability"] = router_predictions[
            "predicted_probability"
        ].to_numpy()

        # Find actual fault start positions in the full router timeline.
        fault_active = group["fault_active"].to_numpy()

        fault_starts = np.where(
            (fault_active == 1)
            & (np.r_[0, fault_active[:-1]] == 0)
        )[0]

        test_start = validation_end

        # Only evaluate faults whose onset is in the test period.
        test_fault_starts = [
            start for start in fault_starts
            if start >= test_start
        ]

        for event_number, start in enumerate(
            test_fault_starts,
            start=1
        ):

            warning_start = start - (
                HORIZON_SECONDS // INTERVAL_SECONDS
            )

            if warning_start < test_start:
                raise ValueError(
                    f"Warning window crosses test boundary: {router_id}"
                )

            # Find predictions whose sequence endpoints
            # fall inside the actual five-minute warning window.
            event_predictions = aligned[
                (aligned.index + test_start + SEQUENCE_LENGTH - 1 >= warning_start)
                & (aligned.index + test_start + SEQUENCE_LENGTH - 1 < start)
            ]

            positive_predictions = event_predictions[
                event_predictions["predicted"] == 1
            ]

            detected = len(positive_predictions) > 0

            if detected:

                first_warning = positive_predictions.iloc[0]

                warning_timestamp = first_warning["timestamp"]

                fault_timestamp = group.iloc[start]["timestamp"]

                lead_time = (
                    fault_timestamp - warning_timestamp
                ).total_seconds()

            else:

                warning_timestamp = pd.NaT
                lead_time = np.nan

            event_results.append({
                "router_id": router_id,
                "event_number": event_number,
                "fault_timestamp": group.iloc[start]["timestamp"],
                "detected": detected,
                "first_warning_timestamp": warning_timestamp,
                "warning_lead_time_seconds": lead_time,
                "warning_lead_time_minutes": (
                    lead_time / 60 if detected else np.nan
                ),
                "fault_type": group.iloc[start]["fault_type"],
            })

    if prediction_offset != len(predictions):
        raise ValueError(
            "Not all prediction rows were used. "
            "Check preprocessing and prediction ordering."
        )

    results = pd.DataFrame(event_results, columns=[
        "router_id", "event_number", "fault_timestamp", "detected",
        "first_warning_timestamp", "warning_lead_time_seconds",
        "warning_lead_time_minutes", "fault_type",
    ])

    results.to_csv(OUTPUT_FILE, index=False)

    total_events = len(results)
    detected_events = int(results["detected"].sum())
    missed_events = total_events - detected_events

    event_recall = (
        detected_events / total_events
        if total_events else 0
    )

    detected = results[results["detected"]]

    print("\nEVENT-LEVEL RESULTS")
    print("-" * 65)

    print("Total test fault events:", total_events)
    print("Detected fault events:", detected_events)
    print("Missed fault events:", missed_events)

    print(
        "Event detection rate:",
        f"{event_recall:.2%}" if total_events
        else "unavailable (no fault events in test period)"
    )

    if not detected.empty:

        print(
            "Average warning lead time:",
            f"{detected['warning_lead_time_minutes'].mean():.2f} minutes"
        )

        print(
            "Median warning lead time:",
            f"{detected['warning_lead_time_minutes'].median():.2f} minutes"
        )

        print(
            "Minimum warning lead time:",
            f"{detected['warning_lead_time_minutes'].min():.2f} minutes"
        )

    print("\nIndividual event results:")
    print(
        results[
            [
                "router_id",
                "event_number",
                "fault_type",
                "detected",
                "warning_lead_time_minutes",
            ]
        ].to_string(index=False)
    )

    print("\nSaved detailed results:")
    print(OUTPUT_FILE)

    print("\nEvent-level evaluation complete.")


if __name__ == "__main__":
    main()
