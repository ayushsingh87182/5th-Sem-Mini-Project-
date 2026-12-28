# PROJECT AETHER — Live Simulated Telemetry Demo

## What this adds

The project already included `integration/run_dynamic_demo.py`, but it was easy to miss and required several services to be started in the correct order. This package adds one-click launch scripts and a clear runbook.

The feeder continuously creates a new timestamped sample for every MPLS link, updates link health and 15/30-minute risk fields in the local SQLite database, opens/resolves demo alerts, and replays the saved outputs from the trained M2 models into the router-prediction table. The API serves those changing database records to the Streamlit dashboard.

**Important distinction:** this is live *simulated* telemetry. It is generated locally on your laptop and is not being collected from physical routers. The M2 router predictions are replayed from the saved model-output JSONL; the link-level demo risk values are calculated by the existing integration feeder. Do not describe those link-level demo scores as fresh inference from the trained M2 models.

## Windows 11 — recommended

1. Extract this project folder.
2. Open the extracted `5th-Sem-Mini-Project--main` folder in VS Code.
3. Ensure Python 3.10+ is installed and available as `python` in PowerShell.
4. Open PowerShell in the project root (the folder containing `run_live_demo.ps1`).
5. Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run_live_demo.ps1
```

The first run creates two virtual environments and installs the backend/frontend requirements. Internet is needed only for this first dependency installation unless the packages are already cached. Once installed, the demo services run locally and do not need cloud services.

Open:
- Dashboard: http://127.0.0.1:8501
- Backend API documentation: http://127.0.0.1:8000/docs

Wait for several simulator cycles (about 10–15 seconds). In the dashboard, open **Live Telemetry** and change the selected link. The charts should move as each new sample is written. The Dashboard KPIs, link health, predictions, and alerts also refresh from the local API.

## WSL2 / Ubuntu

From the project root:

```bash
chmod +x run_live_demo.sh
./run_live_demo.sh
```

Then open http://127.0.0.1:8501 in the Windows browser.

## Run components manually (if you prefer separate VS Code terminals)

Terminal 1 — backend:

```powershell
cd project_aether_backend
$env:AETHER_DATABASE_URL = "sqlite:///$(($PWD.Path -replace '\\','/'))/aether.db"
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend:

```powershell
cd project_aether_frontend
python -m pip install -r requirements.txt
$env:MOCK_MODE = "false"
$env:AETHER_API_URL = "http://127.0.0.1:8000"
$env:REFRESH_SECONDS = "3"
python -m streamlit run app.py
```

Terminal 3 — live simulator (from project root):

```powershell
python integration/run_dynamic_demo.py --interval-seconds 5 --fault-every-seconds 60 --fault-duration-seconds 25
```

Stop the simulator with Ctrl+C. Keep the API and dashboard running until you finish the demonstration.

## Demo controls / fault scenario

The default feeder writes one cycle every 5 seconds. It injects a short latency event periodically and rotates the affected link. To make the event happen sooner, use:

```powershell
python integration/run_dynamic_demo.py --interval-seconds 2 --fault-every-seconds 20 --fault-duration-seconds 8
```

Use a longer interval for a slower, easier-to-explain demonstration. Do not run two feeders against the same database at the same time.

## Verify that data is actually changing

Open a second terminal and run:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/telemetry/latest"
```

Run it twice a few seconds apart. The timestamps and metric values should change. You can also inspect:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/telemetry/history?link_id=pe1-p1&minutes=15"
Invoke-RestMethod "http://127.0.0.1:8000/api/predictions"
Invoke-RestMethod "http://127.0.0.1:8000/api/alerts"
```

## Is Containerlab required?

No—not to demonstrate live simulated telemetry. The Python feeder is the lightest option for the current laptop setup and works fully on localhost. Containerlab with FRRouting routers is a stronger *next stage* if you want to demonstrate a virtual routed network and collect telemetry from simulated router processes. It is not included or claimed as part of this demo, and it should be integrated only after choosing the exact telemetry collector/protocol (for example, SNMP or streaming telemetry).

## Air-gap claim — what you can safely say

This demo has a local API, local SQLite storage, local dashboard, and locally generated data. After dependencies and model assets are present, the runtime can operate without an internet connection. To prove a deployment is genuinely air-gapped, also disconnect/disable external network interfaces and verify that the application still works. A localhost demo alone does not prove the machine or deployment is physically air-gapped.

For your presentation, say: **“AETHER demonstrates continuous offline monitoring and predictive decision support using a locally generated MPLS telemetry stream. The simulator injects controlled fault conditions so we can observe telemetry changes, risk updates, and alerts without connecting to a production network.”**
