import json
import ollama

data = None

# Find the first normal network record
with open("predictive_test.jsonl", "r", encoding="utf-8") as file:
    for line in file:
        record = json.loads(line)

        if record.get("anomaly_detected") is False:
            data = record
            break

if data is None:
    print("No normal record found.")
    exit()

prompt = f"""
You are an AI network operations assistant.

Analyse this network prediction data:

{json.dumps(data, indent=2)}

Explain:
1. Which router was checked?
2. Was an anomaly detected?
3. What is the prediction message?
4. Which detection models were involved?

Use only the supplied information. Do not invent details.
"""

response = ollama.chat(
    model="llama3:latest",
    messages=[{"role": "user", "content": prompt}]
)

print("\n--- Llama 3 Normal Network Analysis ---\n")
print(response["message"]["content"])