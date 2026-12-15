# PROJECT AETHER — Operator UI (rebuilt)

A clean, local-first Streamlit operator console for the **Air-Gapped Predictive Copilot for Secure MPLS Operations** project. This frontend was rebuilt around the approved visual references: dark navy navigation rail, compact AETHER brand lockup, light workspace, restrained teal accents, compact overview dashboard, and dedicated detail pages.

## Run on Windows 11

Open this folder in VS Code, then open **Terminal → New Terminal** and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:MOCK_MODE="true"
streamlit run app.py
```

Open `http://localhost:8501` in your browser. Mock mode uses local in-process sample data; it does not require the other team members' backend services.

## Run against the real backend

Copy `.env.example` to `.env` and set the variables in your terminal before starting Streamlit. The API client reads `AETHER_API_URL` and `MOCK_MODE` from environment variables. For example:

```powershell
$env:MOCK_MODE="false"
$env:AETHER_API_URL="http://127.0.0.1:8000"
streamlit run app.py
```

The API contract adapter is in `api/client.py`. Coordinate response field names with Member 4 before switching to live mode.

## Pages

- Dashboard — compact overview only; no duplicated detailed panels.
- Live Telemetry — selected-link metrics and trend charts.
- Network Topology — seven-node MPLS topology and link inventory.
- Anomaly Alerts — alert summary, table and ACP inspection.
- Fault Predictions — 15/30-minute risk gauges, confidence and per-link ranking.
- AETHER Copilot — local assistant conversation with readable input and chat history.
- Autonomy & Corroborator — mode, safety trip and recommendations.
- Attention Heatmap — model attention matrix.
- Audit Logs — event list and signature-verification status.
- Settings — endpoint, mode and mock fault controls.

## Offline constraints

The UI has no remote fonts, CDN scripts, remote images or external runtime assets. Plotly and Streamlit are installed locally. This is a frontend claim only: verify the host, backend, model runtime, and network interfaces separately before claiming the complete deployment is air-gapped. Mock audit signatures are placeholders and are not cryptographic proof.

## Tests

```powershell
python -m compileall -q .
python -m pytest -q
```

The app uses the backend API contract from the project prompt. Real integration still depends on the other team modules and their endpoint schemas.
