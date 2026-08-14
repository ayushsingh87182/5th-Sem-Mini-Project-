# 🧠 M2 — AI & Machine Learning Module

### Air-Gapped Predictive Copilot for Secure MPLS Operations
**Module Owner:** Mohammed Farhan
**Program:** 5th Semester Mini-Project — VTU, Information Science Engineering
**Status:** 📋 Planning Phase

---

## 📖 Overview

This module forms the **intelligence core** of the Air-Gapped Predictive Copilot — a fully offline AI system designed for secure, air-gapped environments (defence, space, and government networks) where cloud-based monitoring tools cannot be used.

The M2 module is responsible for turning raw MPLS network telemetry into **actionable predictive intelligence** — spotting abnormal behavior as it happens and forecasting failures before they occur, without ever sending data outside the local machine.

---

## ❓ Why This Matters

Traditional AI-powered network monitoring tools rely on cloud infrastructure for processing and model inference. In air-gapped environments, this is a non-starter — there's no internet access, period. Operators are left with manual monitoring, which is slow and reactive.

This module solves that by running everything **locally**:
- No external API calls
- No data leaves the device
- Fully functional in isolated, secure environments

---

## 🎯 Objectives

- Detect abnormal network behavior in real time using unsupervised learning
- Predict the likelihood of future failures using historical time-series patterns
- Keep the entire pipeline lightweight enough to run offline on standard hardware
- Produce clean, structured output that downstream systems can easily consume

---

## 🛠️ Tech Stack

| Category | Tools / Libraries |
|---|---|
| Language | Python 3.x |
| Data Handling | Pandas, NumPy |
| Anomaly Detection | Scikit-learn (Isolation Forest) |
| Boosted Models | XGBoost |
| Deep Learning | LSTM (via TensorFlow/Keras or PyTorch) |
| Visualization (EDA) | Matplotlib, Seaborn |
| Domain Focus | Anomaly Detection, Time-Series Forecasting |

---

## 🧩 Deliverables

| # | Deliverable | Description |
|---|---|---|
| 1 | **Data Preprocessing Pipeline** | Cleans, normalizes, and structures raw telemetry into model-ready format |
| 2 | **Exploratory Data Analysis (EDA)** | Identifies patterns, trends, and irregularities in telemetry data |
| 3 | **Isolation Forest Model** | Unsupervised model that flags anomalous network behavior |
| 4 | **LSTM Model** | Time-series model that predicts likelihood of near-future failures |
| 5 | **Model Output Package** | Structured predictions (JSON/CSV) ready for integration |

---

## 🧠 Model Approach

### 1️⃣ Isolation Forest — Anomaly Detection
- **Why:** Unsupervised, doesn't need labeled failure data (which is scarce/nonexistent in this domain), and is efficient on tabular telemetry data.
- **What it does:** Isolates outliers by randomly partitioning data — anomalies get isolated faster than normal points, giving each data point an anomaly score.
- **Output:** Binary flag (normal/anomalous) + anomaly score per telemetry snapshot.

### 2️⃣ LSTM — Failure Prediction
- **Why:** Network telemetry is sequential/time-dependent — LSTM captures temporal patterns that simpler models miss.
- **What it does:** Learns from historical sequences of telemetry to forecast the probability of failure in a future time window.
- **Output:** Failure probability score over a rolling time window.

---

## 🗺️ Pipeline Workflow

Raw Telemetry (from Networking Module)
                          ↓
             Data Cleaning & Preprocessing
                          ↓
             Exploratory Data Analysis (EDA)
                          ↓
    ┌─────────────────────┴─────────────────────┐
    ↓                                             ↓
    Isolation Forest LSTM      (Anomaly Detection) (Failure Prediction)
↓ ↓
└─────────────────────┬─────────────────────┘
                ↓
Combined Output (JSON/CSV)
                ↓
Ready for Backend/API Integration

---

## 📊 Evaluation Plan

| Model | Metrics |
|---|---|
| Isolation Forest | Precision, Recall, F1-score (on labeled test anomalies), anomaly score distribution |
| LSTM | RMSE, MAE, prediction accuracy over rolling windows |

---

## 📅 Timeline
## 🚀 Project Roadmap

| Phase                       | Status   | Target Date |
| Repo Setup & Module Scoping | ✅ Done  | Aug 2026 |
| Internship Onboarding + DSA Readiness Checkpoint | 🔄 In Progress | ~Aug 24, 2026 |
| Data Simulation & Preprocessing | ⏳ Not Started | Post Aug 24 |
| Exploratory Data Analysis (EDA) | ⏳ Not Started | Post Aug 24 |
| Isolation Forest Implementation | ⏳ Not Started | TBD |
| LSTM Implementation | ⏳ Not Started | TBD |
| Model Evaluation & Tuning | ⏳ Not Started | TBD |
| Output Packaging & Handoff | ⏳ Not Started | TBD |

> **Note:** Build work is intentionally deferred until internship rhythm is stable and DSA fundamentals (Phase 1) are locked in. This project runs on a "quality over rushed output" principle.

---

## 📂 Planned Folder Structure

M2-AI-ML/
├── README.md
├── data/
│ ├── raw/ # raw telemetry samples
│ └── processed/ # cleaned, model-ready data
├── notebooks/
│ └── eda.ipynb # exploratory analysis
├── models/
│ ├── isolation_forest.py
│ └── lstm_model.py
├── output/
│ └── predictions/ # model outputs for integration
├── requirements.txt
└── utils/
└── preprocessing.py

---

## ⚙️ Setup (Once Build Phase Begins)

```bash
# Clone and switch to module branch
git checkout <your-branch-name>

# Navigate to module folder
cd M2-AI-ML

# Install dependencies
pip install -r requirements.txt
```

---

## 👤 Author

**Mohammed Farhan**
AI & Machine Learning Module — M2
5th Semester, Information Science Engineering
VTU — Acharya Institute of Technology
