
import json
import ollama

# Read network data from the JSON file
with open("network_data.json", "r") as file:
    data = json.load(file)

# Prepare the prompt for Llama 3
prompt = f"""
You are an AI network operations assistant.

Analyse the following ML prediction data:

{json.dumps(data, indent=2)}

Explain in simple English:

1. Which router has an issue?
2. What anomaly or fault was detected?
3. What is the fault risk and severity?
4. Which ML models detected it?
5. What should the network operator investigate?

Important:
- Use only the information provided.
- Do not invent network measurements or causes.
- Clearly distinguish detected facts from possible explanations.
- Do not change the ML prediction.
"""

# Send the data to Llama 3
response = ollama.chat(
    model="llama3:latest",
    messages=[
        {"role": "user", "content": prompt}
    ]
)

# Display Llama 3's explanation
print("\n--- Llama 3 Network Analysis ---\n")
print(response["message"]["content"])
