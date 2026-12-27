
import json
import ollama

from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[2]

FILE_NAME = str(
    DESKTOP
    / "MPLS_GitHub"
    / "M2-AI-ML"
    / "data"
    / "predictions"
    / "predictive_test.jsonl"
)
MODEL_NAME = "llama3:latest"


def load_records():
    records = []

    with open(FILE_NAME, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def analyse_record(data):
    prompt = f"""
You are an AI network operations assistant.

Analyse this network prediction record:

{json.dumps(data, indent=2)}

Explain in simple English:

1. Which device was checked? Report its device_id exactly.
2. Was an anomaly detected?
3. What fault prediction is available?
4. What is the anomaly score?
5. Which ML models detected it?
6. What information is unavailable?
7. What should the network operator investigate?

Important rules:
- Call it a device, not a router, unless the data explicitly confirms it is a router.
- Never describe anomaly_score as severity or probability.
- Anomaly score is a threshold-relative detector score.
- Do not invent fault types, risk levels, severity or measurements.
- If a field is null, say it is unavailable.
- Use only the supplied record.
- Separate known facts from suggestions.

Important rules:
- Use only the supplied data.
- Do not invent network measurements or causes.
- Do not treat anomaly_score as a probability.
- Do not invent fault risk or severity.
- If a field is null, say it is unavailable.
- Clearly distinguish detected facts from suggestions.
"""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}]
    )

    print("\n--- Llama 3 Network Analysis ---\n")
    print(response["message"]["content"])


def main():
    print("Loading network prediction dataset...")

    try:
        records = load_records()
    except FileNotFoundError:
        print("Dataset file not found:", FILE_NAME)
        return
    except json.JSONDecodeError as error:
        print("Invalid JSON record:", error)
        return

    print("Total records loaded:", len(records))

    while True:
        print("\n===== NETWORK COPILOT =====")
        print("1. Analyse first normal record")
        print("2. Analyse first anomaly record")
        print("3. Analyse first anomaly with predicted fault")
        print("4. Analyse first 3 anomaly records")
        print("5. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            selected = next(
                (r for r in records
                 if r.get("anomaly_detected") is False),
                None
            )

            if selected:
                analyse_record(selected)
            else:
                print("No normal record found.")

        elif choice == "2":
            selected = next(
                (r for r in records
                 if r.get("anomaly_detected") is True),
                None
            )

            if selected:
                analyse_record(selected)
            else:
                print("No anomaly record found.")

        elif choice == "3":
            selected = next(
                (r for r in records
                 if r.get("anomaly_detected") is True
                 and r.get("predicted_fault") is not None),
                None
            )

            if selected:
                analyse_record(selected)
            else:
                print("No anomaly with predicted fault found.")

        elif choice == "4":
            selected = [
                r for r in records
                if r.get("anomaly_detected") is True
            ][:3]

            if selected:
                for index, record in enumerate(selected, start=1):
                    print(f"\n===== ANOMALY {index} OF {len(selected)} =====")
                    analyse_record(record)
            else:
                print("No anomaly records found.")

        elif choice == "5":
            print("Exiting Network Copilot.")
            break

        else:
            print("Invalid choice. Please enter 1 to 5.")


if __name__ == "__main__":
    main()
