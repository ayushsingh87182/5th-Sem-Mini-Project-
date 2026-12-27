# PROJECT AETHER — Backend API

Local-first **FastAPI + SQLite (SQLAlchemy 2.0)** backend for the **Air-Gapped Predictive Copilot for Secure MPLS Operations** console (`project_aether_frontend`).

## Run on Windows 11 (PowerShell)

Open a terminal inside `project_aether_backend/`:

```powershell
cd project_aether_backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python seed.py
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

- Interactive API docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`
- Default SQLite database: `project_aether_backend/aether.db` (ignored by `.gitignore`)
- Override DB path via environment variable:
  ```powershell
  $env:AETHER_DATABASE_URL="sqlite:///C:/path/to/custom.db"
  ```

## Connect the Frontend

In a second PowerShell window:

```powershell
cd project_aether_frontend
.\.venv\Scripts\Activate.ps1
$env:MOCK_MODE="false"
$env:AETHER_API_URL="http://127.0.0.1:8000"
streamlit run app.py
```

Open `http://localhost:8501`.

## Run Tests

Install `pytest` and `httpx` if they are not already in your virtual environment:

```powershell
python -m pip install pytest httpx
python -m pytest -q
```

Tests run against an isolated temporary SQLite database and do not modify `aether.db`.

## Project Structure

```text
project_aether_backend/
├── main.py              # FastAPI app, CORS, lifespan init_db(), router mounting
├── database.py          # SQLite engine, foreign key PRAGMA, SessionLocal, get_db()
├── models.py            # SQLAlchemy ORM models (9 tables)
├── schemas.py           # Pydantic request/response schemas matching frontend contract
├── seed.py              # Idempotent seed script (7-node MPLS topology + baseline data)
├── requirements.txt     # Runtime Python dependencies
├── routers/
│   ├── system.py        # /health, /api/taxonomy, /api/benchmark
│   ├── telemetry.py     # /api/topology, /api/telemetry/latest, /api/telemetry/history
│   ├── intelligence.py  # /api/alerts, /api/acp/{id}, /api/predictions, /api/attention/{id}, /api/twin/simulate
│   ├── copilot.py       # /api/query
│   ├── autonomy.py      # /api/autonomy/state, /api/autonomy/mode, /api/recommendations*
│   └── governance.py    # /api/feedback, /api/audit
├── services/
│   ├── ml_service.py    # Placeholder hooks for ML attention, corroborator, twin sim, benchmarks
│   ├── llm_service.py   # Placeholder hook for Ollama / Llama 3 + RAG copilot answers
│   └── audit_service.py # SHA-256 hash-chained audit logging (Ed25519 signature placeholder)
└── tests/
    ├── conftest.py      # Isolated temp SQLite fixture + seeded TestClient
    └── test_endpoints.py
```

## Notes for Teammates

- **ML / AI team:** Replace placeholder implementations in `services/ml_service.py` (`get_attention_matrix`, `evaluate_corroborator`, `simulate_twin_scenario`, `get_benchmark_metrics`). Note that `attention.matrix` must have shape `(num_windows, len(features))` to match Plotly in `app.py`.
- **LLM / NLP team:** Replace `answer_query(question, context)` in `services/llm_service.py` with your local Ollama (Llama 3) / FAISS RAG call.
- **Security / Audit:** `services/audit_service.py` computes real SHA-256 hash chains across audit rows, while `sign_hash()` currently returns a placeholder signature with `verified=False` until local Ed25519 keys are configured.
