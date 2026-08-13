# MPLS Copilot — Offline Network Intelligence

**No internet. No cloud. No compromise.**

An AI system that watches, predicts, and explains network faults on air-gapped MPLS infrastructure — built for environments where sending data outside the wire simply isn't an option.

---

## The Problem We're Solving

Defence, space, and government networks are air-gapped by design — cut off from the internet for security. But that also cuts them off from every modern AI monitoring tool, all of which assume a live cloud connection.

The result: operators fly blind, watching raw logs and hoping to catch a fault before it becomes downtime.

**MPLS Copilot runs entirely on-premise.** It watches telemetry, catches anomalies, predicts failures ahead of time, and explains all of it in plain English — without a single byte leaving the local network.

---

## What It Does

| | |
|---|---|
| **Monitor** | Continuously ingests MPLS network telemetry |
| **Detect** | Flags anomalies in real time using Isolation Forest |
| **Predict** | Forecasts failures before they happen using LSTM |
| **Explain** | Translates raw alerts into plain English via a local LLM (Llama 3) |
| **Protect** | Runs fully offline — zero data ever leaves the system |

---

## Architecture

```
Java Telemetry Simulator  →  MySQL  →  Python AI Engine (Isolation Forest + LSTM)
                                              ↓
                                        Flask REST API
                                              ↓
                          Java Swing Dashboard  ←→  Ollama (Llama 3)
```

The simulator generates realistic MPLS telemetry, which flows into MySQL for storage. The AI engine reads from there, scores anomalies, and forecasts failures. Everything gets exposed through a Flask API that powers a live Swing dashboard — and any operator question gets answered by a locally-running Llama 3 instance, no internet required.

---

## Team

Five modules, five owners, one system.

**Networking & Data Collection**
Builds the telemetry pipeline — MPLS, TCP/IP, SNMP, routing, Linux.
→ Ships clean, structured log/telemetry data.

**AI & Machine Learning**
Builds the brain — Python, Pandas, Scikit-learn, XGBoost, time-series modeling.
→ Ships the predictive fault detection model.

**Offline LLM & NLP**
Builds the voice — Ollama, Llama 3, LangChain, FAISS, RAG.
→ Ships plain-English explanations of every fault.

**Backend & Database**
Builds the connective tissue — FastAPI, REST, SQLite/PostgreSQL, Docker.
→ Ships the API layer that ties every module together.

**Frontend & System Integration**
Builds the face — Streamlit, Plotly, HTML/CSS.
→ Ships the operator dashboard and final integration.

---

## Tech Stack

Java · Swing · JFreeChart · Python · MySQL · Flask · Isolation Forest · LSTM · Ollama · Llama 3

Developed in IntelliJ IDEA, VS Code, and MySQL Workbench.

---

## Status

🚧 **In development.** Modules are being built out individually before integration — setup instructions will be added once the pipeline is functional end-to-end.

---

## Repository Layout

```
5th-sem-mini-project/
├── telemetry-simulator/    Networking & data collection
├── ai-engine/               AI & machine learning
├── llm-copilot/              Offline LLM & NLP
├── backend-api/               Backend & database
├── dashboard/                  Frontend & integration
└── docs/                        Project documentation
```

---

## Why It Matters

Most AI ops tools are built for networks that can talk to the outside world. This one isn't. It's built for the networks that can't — and still need intelligence, not just logs.

100% offline · No cloud dependency · No licensing cost · Predicts before it breaks

---


*VTU · 5th Semester Mini Project · Information Science Engineering*
