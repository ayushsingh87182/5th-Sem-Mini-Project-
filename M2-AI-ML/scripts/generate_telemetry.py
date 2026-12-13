
from pathlib import Path

import numpy as np
import pandas as pd


# ---------------- PROJECT CONFIGURATION ----------------

NUM_ROUTERS = 10
DAYS = 3
INTERVAL_SECONDS = 5

START_TIME = "2026-12-01 00:00:00"
RANDOM_SEED = 42

# Five abnormal events per router
ANOMALIES_PER_ROUTER = 5

# -------------------------------------------------------


def generate_router_data(router_number, timestamps, rng):
    """Generate telemetry for one router."""

    n = len(timestamps)

    router_id = f"R{router_number:02d}"

    # Time-based network usage patterns
    seconds = np.arange(n) * INTERVAL_SECONDS
    daily_cycle = np.sin(2 * np.pi * seconds / 86400)

    router_offset = rng.uniform(-3, 3)

    # Normal network behaviour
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

    # Ground-truth labels for model evaluation
    anomaly_type = np.full(n, "normal", dtype=object)

    event_types = [
        "cpu_spike",
        "congestion",
        "packet_loss",
        "combined"
    ]

    # Inject abnormal network events
    for _ in range(ANOMALIES_PER_ROUTER):

        duration = int(rng.integers(12, 121))

        start = int(rng.integers(0, n - duration))
        end = start + duration

        event = rng.choice(event_types)

        anomaly_type[start:end] = event

        if event == "cpu_spike":

            cpu[start:end] += rng.uniform(30, 50)

        elif event == "congestion":

            bandwidth[start:end] += rng.uniform(25, 40)
            latency[start:end] += rng.uniform(40, 100)
            jitter[start:end] += rng.uniform(10, 25)
            packet_loss[start:end] += rng.uniform(1, 4)

        elif event == "packet_loss":

            packet_loss[start:end] += rng.uniform(3, 8)
            jitter[start:end] += rng.uniform(8, 18)
            latency[start:end] += rng.uniform(10, 40)

        elif event == "combined":

            cpu[start:end] += rng.uniform(25, 45)
            bandwidth[start:end] += rng.uniform(20, 35)
            latency[start:end] += rng.uniform(40, 90)
            jitter[start:end] += rng.uniform(10, 20)
            packet_loss[start:end] += rng.uniform(2, 6)

    # Keep metrics within realistic boundaries
    cpu = np.clip(cpu, 0, 100)
    bandwidth = np.clip(bandwidth, 0, 100)
    latency = np.clip(latency, 1, 500)
    jitter = np.clip(jitter, 0, 100)
    packet_loss = np.clip(packet_loss, 0, 100)

    # Create the telemetry DataFrame
    df = pd.DataFrame({
        "timestamp": timestamps,
        "router_id": router_id,
        "cpu_utilization": cpu.astype("float32"),
        "bandwidth_utilization": bandwidth.astype("float32"),
        "latency": latency.astype("float32"),
        "packet_loss": packet_loss.astype("float32"),
        "jitter": jitter.astype("float32"),
        "ground_truth_anomaly": (
            anomaly_type != "normal"
        ).astype("int8"),
        "anomaly_type": anomaly_type
    })

    return df


def main():

    project_root = Path(__file__).resolve().parents[1]

    output_dir = project_root / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "telemetry.csv"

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

    print("=" * 55)
    print("MLPS - SYNTHETIC TELEMETRY GENERATOR")
    print("=" * 55)

    print(f"Routers: {NUM_ROUTERS}")
    print(f"Duration: {DAYS} days")
    print(f"Sampling interval: {INTERVAL_SECONDS} seconds")
    print(f"Samples per router: {total_samples:,}")
    print(f"Expected total rows: {total_samples * NUM_ROUTERS:,}")

    # Generate one router at a time to reduce RAM usage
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

    print("\nDataset generation completed!")
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    main()
