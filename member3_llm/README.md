# \# Member 3 – Offline LLM and NLP Integration

# 

# \## Project

# Air-Gapped Predictive Copilot for Secure MPLS Operations

# 

# \## Objective

# To integrate a locally running Llama 3 model with ML prediction data and generate simple, understandable network analysis reports.

# 

# \## Technologies Used

# \- Python

# \- Ollama

# \- Llama 3

# \- JSON and JSONL

# 

# \## Implementation

# 1\. Installed Ollama and downloaded the Llama 3 model.

# 2\. Tested local Llama 3 execution.

# 3\. Created Python scripts to read JSON and JSONL prediction data.

# 4\. Connected ML prediction records to the local Llama 3 model.

# 5\. Developed an interactive Network Copilot menu.

# 6\. Added instructions to prevent invented fault information and incorrect interpretation of anomaly scores.

# 

# \## Main Files

# \- `test\_ollama.py` – Tests local Ollama connectivity.

# \- `json\_to\_llama.py` – Analyses a JSON prediction record.

# \- `jsonl\_to\_llama.py` – Analyses an anomaly record from JSONL data.

# \- `jsonl\_normal\_to\_llama.py` – Analyses a normal record.

# \- `network\_copilot.py` – Interactive network analysis program.

# \- `network\_data.json` – Sample JSON prediction record.

# 

# \## Testing Results

# The integration was tested using Member 2's simulator-generated prediction dataset.

# 

# \- Total records: 77,650

# \- Normal records: 75,950

# \- Anomaly records: 1,700

# \- Anomalies with predicted fault information: 393

# 

# Successfully tested:

# 1\. Normal record analysis.

# 2\. Anomaly record analysis.

# 3\. Anomaly with predicted fault analysis.

# 4\. Multiple anomaly record analysis.

# 5\. Improved anomaly interpretation.

# 

# \## Execution Requirements

# \- Python installed

# \- Ollama installed

# \- Llama 3 model downloaded

# \- `ollama` Python package installed

# \- Member 2's `predictive\_test.jsonl` dataset available

# 

# Place `predictive\_test.jsonl` in the same working directory from which `network\_copilot.py` is executed.

# 

# Run:

# 

# ```bash

# python network\_copilot.py

# ```

# 

# \## Important Note

# The dataset used for testing is simulator-generated project data. The integration demonstrates offline processing of ML prediction records. Live network telemetry and complete backend integration are separate project activities.

# 

# The large prediction dataset is not included in this folder.

