# M2 — AI & Machine Learning Module

### MLPS Air-Gapped Predictive Copilot for Secure MPLS Operations

**Module Owner:** Mohammed Farhan  
**Program:** 5th Semester Mini-Project — VTU, Information Science and Engineering  
**Module:** M2 — AI/ML

**Status:** Implementation completed on synthetic telemetry; real M1 data integration and M4 backend integration pending.

---

## 1. Overview

M2 is the AI/ML intelligence module of the MLPS Air-Gapped Predictive Copilot.

Its responsibility is to process MPLS network telemetry, identify abnormal network behaviour, and provide model-generated insights that can eventually be consumed by the project's backend and operator copilot.

The module currently implements two machine learning approaches:

1. **Isolation Forest:** Unsupervised anomaly detection on tabular network telemetry.
2. **LSTM Autoencoder:** Sequence-based anomaly detection using reconstruction errors.

The models are developed and executed locally. Once dependencies, datasets and model files are available on the target machine, inference does not require cloud-based AI services.

---

## 2. Objectives

- Generate and process MPLS-style telemetry.
- Perform exploratory data analysis.
- Detect anomalous network behaviour.
- Learn normal temporal patterns from telemetry sequences.
- Evaluate model performance using appropriate metrics.
- Prepare the AI/ML pipeline for integration with M1 and M4.
- Support deployment in an offline environment.

---

## 3. Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.10 |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Anomaly Detection | Isolation Forest |
| Deep Learning | TensorFlow CPU, Keras |
| Time-Series Modelling | LSTM Autoencoder |
| Visualization | Matplotlib |
| Model Persistence | Joblib, Keras |
| Backend Integration (planned) | Flask / M4 |

---

## 4. Dataset

The initial development and evaluation pipeline uses synthetically generated MPLS telemetry.

| Property | Value |
|---|---|
| Number of routers | 10 |
| Router IDs | R01–R10 |
| Simulation duration | 3 days |
| Sampling interval | 5 seconds |
| Samples per router | 51,840 |
| Total records | 518,400 |
| Number of columns | 9 |

### Telemetry features

- `timestamp`
- `router_id`
- `cpu_utilization`
- `bandwidth_utilization`
- `latency`
- `packet_loss`
- `jitter`
- `ground_truth_anomaly`
- `anomaly_type`

The synthetic dataset includes normal network behaviour and injected anomaly scenarios.

**Important:** Current model results are based on synthetic data. They must not be interpreted as validated performance on a production MPLS network.

---

## 5. Implemented Models

### 5.1 Isolation Forest — Anomaly Detection

Isolation Forest is an unsupervised learning algorithm used to identify observations that differ significantly from normal telemetry patterns.

The model analyses network features and assigns anomaly scores. A calibrated threshold is used to classify observations as normal or anomalous.

#### V2 evaluation results

| Metric | Result |
|---|---:|
| Precision | 70.31% |
| Recall | 100% |
| F1-score | 0.83 |
| Validation False Positive Rate | 0.1008% |
| Test True Positives | 469 |
| Test False Positives | 198 |

Test confusion matrix:

| | Predicted Normal | Predicted Anomaly |
|---|---:|---:|
| Actual Normal | 103,013 | 198 |
| Actual Anomaly | 0 | 469 |

The V2 model uses a separate training, validation and testing workflow. Its anomaly threshold was calibrated using validation data.

**Saved model:** `models/isolation_forest.joblib`

### 5.2 LSTM Autoencoder — Sequence-Based Anomaly Detection

The LSTM Autoencoder learns patterns from sequences of normal telemetry.

It reconstructs input sequences and uses reconstruction errors to identify behaviour that differs from learned normal patterns.

#### Data preparation

| Property | Value |
|---|---:|
| Training sequences | 82,268 |
| Testing sequences | 103,570 |
| Sequence length | 12 |
| Features per timestep | 5 |
| Testing anomaly windows | 535 |
| Testing normal windows | 103,035 |

The pipeline includes feature scaling, sequence generation, model training and evaluation.

**Saved model:** `models/lstm_autoencoder.keras`

The LSTM Autoencoder is currently implemented for anomaly detection. It should not be interpreted as a validated future-failure forecasting model.

---

## 6. Pipeline Workflow

```text
Synthetic MPLS Telemetry
          |
          v
Exploratory Data Analysis
          |
          v
Data Preprocessing
          |
          +-------------------------+
          |                         |
          v                         v
    Isolation Forest          LSTM Data Preparation
          |                         |
          v                         v
    Anomaly Detection         LSTM Autoencoder
          |                         |
          v                         v
    IF Evaluation             LSTM Evaluation
          |                         |
          +------------+------------+
                       |
                       v
              Model Outputs
                       |
                       v
          Future M4 Backend Integration
```

---

## 7. Project Structure

```text
M2-AI-ML/
|
|-- README.md
|-- requirements.txt
|-- .gitignore
|
|-- data/
|   |-- raw/
|   |   |-- telemetry.csv
|   |
|   |-- processed/
|   |   |-- train.csv
|   |   |-- test.csv
|   |   |-- lstm_train.npz
|   |   |-- lstm_test.npz
|   |   |-- lstm_test_metadata.csv
|   |   |-- lstm_scaler.joblib
|   |   |-- eda_summary.csv
|   |   |-- lstm_evaluation_results.csv
|   |
|   |-- predictions/
|
|-- models/
|   |-- train_isolation_forest.py
|   |-- train_lstm_autoencoder.py
|   |-- evaluate_lstm_autoencoder.py
|   |-- isolation_forest.joblib
|   |-- lstm_autoencoder.keras
|
|-- preprocessing/
|   |-- prepare_data.py
|   |-- prepare_lstm_data.py
|
|-- scripts/
    |-- generate_telemetry.py
    |-- explore_data.py
    |-- analyze_predictions.py
    |-- analyze_router_behavior.py
```

---

## 8. Setup Instructions

### Requirements

- Python 3.10
- pip
- Dependencies listed in `requirements.txt`

### Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 9. Running the Pipeline

Run these commands from the `M2-AI-ML` directory.

### Step 1: Generate synthetic telemetry

```powershell
python scripts\generate_telemetry.py
```

### Step 2: Explore the dataset

```powershell
python scripts\explore_data.py
```

### Step 3: Prepare data for Isolation Forest

```powershell
python preprocessing\prepare_data.py
```

### Step 4: Train Isolation Forest

```powershell
python models\train_isolation_forest.py
```

### Step 5: Prepare LSTM sequences

```powershell
python preprocessing\prepare_lstm_data.py
```

### Step 6: Train the LSTM Autoencoder

```powershell
python models\train_lstm_autoencoder.py
```

### Step 7: Evaluate the LSTM Autoencoder

```powershell
python models\evaluate_lstm_autoencoder.py
```

**Note:** Running the complete pipeline again may regenerate data and overwrite previously generated model artifacts and evaluation outputs.

---

## 10. Current Development Status

| Component | Status |
|---|---|
| Synthetic telemetry generation | Completed |
| Exploratory data analysis | Completed |
| Data preprocessing | Completed |
| Isolation Forest V1 | Completed |
| Isolation Forest V2 and threshold calibration | Completed |
| LSTM sequence preparation | Completed |
| LSTM Autoencoder training | Completed |
| LSTM Autoencoder evaluation pipeline | Implemented |
| M1 real telemetry integration | Pending |
| M4 backend/API integration | Pending |
| End-to-end testing with real telemetry | Pending |

---

## 11. Integration Plan

### M1 — Networking Module

M2 currently uses synthetic telemetry. Once M1 provides real telemetry, the following steps will be required:

1. Inspect the real telemetry schema.
2. Map M1 fields to the features expected by M2.
3. Handle missing values and differences in sampling intervals.
4. Update preprocessing and sequence generation as required.
5. Retrain and recalibrate the models using suitable real telemetry.
6. Evaluate performance on representative real-world scenarios.

### M4 — Backend Module

M2 will provide model predictions in a structured format suitable for backend consumption.

The final integration contract will be agreed with M4. Field names, data types and response structure must be validated before claiming API integration is complete.

---

## 12. Important Limitations

- Current evaluation uses synthetic telemetry rather than live network data.
- Synthetic-data performance does not guarantee real-world performance.
- The Isolation Forest threshold may require recalibration on real telemetry.
- The LSTM Autoencoder requires validation against representative real network sequences.
- Backend integration and end-to-end testing are not yet complete.

---

## 13. Author

**Mohammed Farhan**  
M2 — AI & Machine Learning  
Information Science and Engineering  
Acharya Institute of Technology  
Visvesvaraya Technological University (VTU)
