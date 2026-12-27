
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

FILE = ROOT / "data" / "raw" / "predictive_telemetry.csv"

HORIZON = 300 // 5

df = pd.read_csv(FILE)

print("=" * 60)
print("PREDICTIVE DATASET VALIDATION")
print("=" * 60)

# Basic checks
assert len(df) == 518400, "Unexpected dataset size"
assert df["router_id"].nunique() == 10, "Expected 10 routers"

assert not df.isnull().any().any(), "Missing values found"

assert set(df["future_fault_within_5m"].unique()).issubset({0, 1})

# Validate each router independently
for router_id, group in df.groupby("router_id"):

    group = group.sort_values("timestamp").reset_index(drop=True)

    assert len(group) == 51840, f"Incorrect row count for {router_id}"

    actual_labels = group["future_fault_within_5m"].to_numpy()

    fault_active = group["fault_active"].to_numpy()

    # Find the beginning of every fault
    fault_starts = np.where(
        (fault_active == 1)
        & (np.r_[0, fault_active[:-1]] == 0)
    )[0]

    expected_labels = np.zeros(len(group), dtype=np.int8)

    for start in fault_starts:

        warning_start = start - HORIZON

        if warning_start < 0:
            raise AssertionError("Fault has insufficient history")

        expected_labels[warning_start:start] = 1

    assert np.array_equal(
        actual_labels,
        expected_labels
    ), f"Future labels incorrect for {router_id}"

    # A future-fault warning must not overlap an active fault
    assert not np.any(
        (actual_labels == 1) & (fault_active == 1)
    ), f"Warning overlaps active fault for {router_id}"

    # Warning phase should agree with future-fault labels
    assert np.array_equal(
        group["warning_phase"].to_numpy(),
        actual_labels
    ), f"Warning phase mismatch for {router_id}"

    print(
        f"{router_id}: PASS | "
        f"Fault events: {len(fault_starts)} | "
        f"Positive labels: {actual_labels.sum()}"
    )

print("\nAll validation checks passed!")

print("\nFinal dataset summary:")
print("Rows:", len(df))
print("Routers:", df["router_id"].nunique())
print("Positive labels:", int(df["future_fault_within_5m"].sum()))
print("Active fault samples:", int(df["fault_active"].sum()))
