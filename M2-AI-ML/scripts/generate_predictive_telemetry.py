
from pathlib import Path

import numpy as np
import pandas as pd


# ---------------- PROJECT CONFIGURATION ----------------

NUM_ROUTERS = 10
DAYS = 3
INTERVAL_SECONDS = 5

START_TIME = "2026-12-01 00:00:00"
RANDOM_SEED = 42

EVENTS_PER_ROUTER = 5

PREDICTION_HORIZON_SECONDS = 300
WARNING_SAMPLES = PREDICTION_HORIZON_SECONDS // INTERVAL_SECONDS

FEATURES = [
    "cpu_utilization",
    "bandwidth_utilization",
    "latency",
    "packet_loss",
    "jitter",
]

EVENT_TYPES = [
    "cpu_spike",
    "congestion",
    "packet_loss",
    "combined",
]


def generate_router_data(router_number, timestamps, rng):

    n = len(timestamps)
    router_id = f"R{router_number:02d}"

    # Generate normal network behaviour
    seconds = np.arange(n) * INTERVAL_SECONDS
    daily_cycle = np.sin(2 * np.pi * seconds / 86400)

    router_offset = rng.uniform(-3, 3)

    cpu = (
        30
        + 8 * daily_cycle
        + router_offset
        + rng.normal(0, 3, n)
    )

    bandwidth = (
        45
        + 15 * daily_cycle
        + rng.normal(0, 5, n)
    )

    latency = (
        12
        + 0.25 * bandwidth
        + rng.normal(0, 2, n)
    )

    jitter = (
        2
        + 0.04 * bandwidth
        + rng.normal(0, 0.8, n)
    )

    packet_loss = np.abs(rng.normal(0.08, 0.04, n))

    # Ground-truth fields
    fault_active = np.zeros(n, dtype=np.int8)
    warning_phase = np.zeros(n, dtype=np.int8)

    anomaly_type = np.full(n, "normal", dtype=object)

    future_fault = np.zeros(n, dtype=np.int8)

    
    
    # Schedule fault events across all three chronological splits.
    # Keep each five-minute warning window entirely inside its split.

    events = []

    event_positions = [0.15, 0.35, 0.55, 0.77, 0.92]

    for event_number, position in enumerate(event_positions):

        duration = int(rng.integers(12, 121))

        start = int(n * position)
        warning_start = start - WARNING_SAMPLES
        end = start + duration

        event_type = rng.choice(EVENT_TYPES)

        events.append({
            "start": start,
            "end": end,
            "warning_start": warning_start,
            "event_type": event_type,
            "duration": duration,
        })



    # Inject gradual degradation and actual faults
    for event in events:

        start = event["start"]
        end = event["end"]
        warning_start = event["warning_start"]
        event_type = event["event_type"]

        # Gradual warning signal over the previous five minutes
        ramp = np.linspace(
            0.0,
            1.0,
            WARNING_SAMPLES,
            endpoint=False
        )

        warning_phase[warning_start:start] = 1

        if event_type == "cpu_spike":

            cpu[warning_start:start] += 15 * ramp

        elif event_type == "congestion":

            bandwidth[warning_start:start] += 12 * ramp
            latency[warning_start:start] += 25 * ramp
            jitter[warning_start:start] += 5 * ramp
            packet_loss[warning_start:start] += 0.5 * ramp

        elif event_type == "packet_loss":

            packet_loss[warning_start:start] += 1.5 * ramp
            jitter[warning_start:start] += 5 * ramp
            latency[warning_start:start] += 8 * ramp

        elif event_type == "combined":

            cpu[warning_start:start] += 12 * ramp
            bandwidth[warning_start:start] += 10 * ramp
            latency[warning_start:start] += 20 * ramp
            jitter[warning_start:start] += 5 * ramp
            packet_loss[warning_start:start] += 1.0 * ramp

        # Actual fault period
        fault_active[start:end] = 1
        anomaly_type[start:end] = event_type

        # Future fault label: fault starts within the next five minutes
        future_fault[warning_start:start] = 1

        if event_type == "cpu_spike":

            cpu[start:end] += rng.uniform(30, 50)

        elif event_type == "congestion":

            bandwidth[start:end] += rng.uniform(25, 40)
            latency[start:end] += rng.uniform(40, 100)
            jitter[start:end] += rng.uniform(10, 25)
            packet_loss[start:end] += rng.uniform(1, 4)

        elif event_type == "packet_loss":

            packet_loss[start:end] += rng.uniform(3, 8)
            jitter[start:end] += rng.uniform(8, 18)
            latency[start:end] += rng.uniform(10, 40)

        elif event_type == "combined":

            cpu[start:end] += rng.uniform(25, 45)
            bandwidth[start:end] += rng.uniform(20, 35)
            latency[start:end] += rng.uniform(40, 90)
            jitter[start:end] += rng.uniform(10, 20)
            packet_loss[start:end] += rng.uniform(2, 6)

    # Keep metrics within valid ranges
    cpu = np.clip(cpu, 0, 100)
    bandwidth = np.clip(bandwidth, 0, 100)
    latency = np.clip(latency, 1, 500)
    jitter = np.clip(jitter, 0, 100)
    packet_loss = np.clip(packet_loss, 0, 100)

    return pd.DataFrame({
        "timestamp": timestamps,
        "router_id": router_id,
        "cpu_utilization": cpu.astype("float32"),
        "bandwidth_utilization": bandwidth.astype("float32"),
        "latency": latency.astype("float32"),
        "packet_loss": packet_loss.astype("float32"),
        "jitter": jitter.astype("float32"),
        "fault_active": fault_active,
        "warning_phase": warning_phase,
        "fault_type": anomaly_type,
        "future_fault_within_5m": future_fault,
    })


def main():

    project_root = Path(__file__).resolve().parents[1]

    output_dir = project_root / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "predictive_telemetry.csv"

    rng = np.random.default_rng(RANDOM_SEED)

    total_samples = (
        DAYS * 24 * 60 * 60 // INTERVAL_SECONDS
    )

    timestamps = pd.date_range(
        start=START_TIME,
        periods=total_samples,
        freq=f"{INTERVAL_SECONDS}s",
        tz="UTC"
    )

    print("=" * 60)
    print("MLPS - PREDICTIVE TELEMETRY GENERATOR")
    print("=" * 60)

    print(f"Routers: {NUM_ROUTERS}")
    print(f"Duration: {DAYS} days")
    print(f"Sampling interval: {INTERVAL_SECONDS} seconds")
    print(f"Prediction horizon: {PREDICTION_HORIZON_SECONDS} seconds")
    print(f"Events per router: {EVENTS_PER_ROUTER}")

    for router_number in range(1, NUM_ROUTERS + 1):

        df = generate_router_data(
            router_number,
            timestamps,
            rng
        )

        df.to_csv(
            output_file,
            mode="w" if router_number == 1 else "a",
            header=(router_number == 1),
            index=False,
            float_format="%.4f"
        )

        print(
            f"Generated {router_number}/{NUM_ROUTERS}: "
            f"R{router_number:02d}"
        )

        del df

    print("\nPredictive dataset generated successfully!")
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    main()
