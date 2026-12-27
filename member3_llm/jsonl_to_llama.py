import json
import ollama

# Read the first anomaly record from Member 2's JSONL file
data = None

with open("predictive_test.jsonl", "r", encoding="utf-8") as file:
    for line in file:
        record = json.loads(line)

        if record.get("anomaly_detected") is True:
            data = record
            break

if data is None:
    print("No anomaly record found.")
    exit()

# Prepare prompt for Llama 3
prompt = f"""
You are an AI network operations assistant.

Analyse this ML prediction data:

{json.dumps(data, indent=2)}

Explain in simple English:
1. Which router was checked?
2. Was an anomaly detected?
3. Which detection model identified it?
4. What information is unavailable?
5. What should the operator investigate?

Important:
- Use only the supplied data.
- Do not invent faults, risk levels or severity.
- If a field is null, clearly say it is unavailable.
- Anomaly score is not a probability.
"""

# Send data to Llama 3
response = ollama.chat(
    model="llama3:latest",
    messages=[{"role": "user", "content": prompt}]
)

print("\n--- Llama 3 Network Analysis ---\n")
print(response["message"]["content"])