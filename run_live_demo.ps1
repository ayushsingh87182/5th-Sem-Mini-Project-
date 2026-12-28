
[CmdletBinding()]
param(
    [double]$IntervalSeconds = 5,
    [double]$FaultEverySeconds = 60,
    [double]$FaultDurationSeconds = 25
)

$ErrorActionPreference = "Stop"

# Project paths
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "project_aether_backend"
$Frontend = Join-Path $Root "project_aether_frontend"
$BackendVenv = Join-Path $Root ".venv-backend"
$FrontendVenv = Join-Path $Root ".venv-frontend"

# Always use Python 3.12
$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue

if (-not $PythonLauncher) {
    throw "Python launcher not found. Install Python 3.12 first."
}

& py -3.12 --version

if ($LASTEXITCODE -ne 0) {
    throw "Python 3.12 is not installed. Install it before continuing."
}

$Python = $PythonLauncher.Source

function Ensure-Venv($Path, $Requirements) {

    if (-not (Test-Path $Requirements)) {
        throw "Requirements file not found: $Requirements"
    }

    $VenvPython = Join-Path $Path "Scripts/python.exe"

    if (-not (Test-Path $VenvPython)) {
        Write-Host "Creating environment: $Path" -ForegroundColor Cyan

        & $Python -3.12 -m venv $Path

        if ($LASTEXITCODE -ne 0) {
            throw "Virtual environment creation failed."
        }
    }

    Write-Host "Updating pip..." -ForegroundColor Cyan

    & $VenvPython -m pip install --upgrade pip

    if ($LASTEXITCODE -ne 0) {
        throw "Pip upgrade failed."
    }

    Write-Host "Installing dependencies: $Requirements" -ForegroundColor Cyan

    & $VenvPython -m pip install --only-binary=:all: -r $Requirements

    if ($LASTEXITCODE -ne 0) {
        throw "Dependency installation failed: $Requirements"
    }

    return $VenvPython
}

Write-Host "`nPROJECT AETHER - LIVE MPLS SIMULATION" -ForegroundColor Cyan
Write-Host "Using Python 3.12"
Write-Host "Telemetry is locally simulated, not physical router data."

# Check project directories
foreach ($Folder in @($Backend, $Frontend)) {
    if (-not (Test-Path $Folder)) {
        throw "Project folder missing: $Folder"
    }
}

# Install dependencies
Write-Host "`nPreparing backend..." -ForegroundColor Yellow

$BackendPython = Ensure-Venv $BackendVenv `
    (Join-Path $Backend "requirements.txt")

Write-Host "`nPreparing frontend..." -ForegroundColor Yellow

$FrontendPython = Ensure-Venv $FrontendVenv `
    (Join-Path $Frontend "requirements.txt")

# Check simulator
$Simulator = Join-Path $Root "integration/run_dynamic_demo.py"

if (-not (Test-Path $Simulator)) {
    throw "Live simulator file not found: $Simulator"
}

# Start backend
Write-Host "`nStarting FastAPI backend..." -ForegroundColor Green

$BackendCommand = "Set-Location '$Backend'; `$env:AETHER_DATABASE_URL='sqlite:///$($Backend.Replace('\','/'))/aether.db'; & '$BackendPython' -m uvicorn main:app --host 127.0.0.1 --port 8000"

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy", "Bypass",
    "-Command", $BackendCommand
)

Start-Sleep -Seconds 4

# Start frontend
Write-Host "Starting AETHER dashboard..." -ForegroundColor Green

$FrontendCommand = "Set-Location '$Frontend'; `$env:MOCK_MODE='false'; `$env:AETHER_API_URL='http://127.0.0.1:8000'; `$env:REFRESH_SECONDS='3'; & '$FrontendPython' -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501"

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy", "Bypass",
    "-Command", $FrontendCommand
)

Start-Sleep -Seconds 4

# Start live telemetry simulator
Write-Host "Starting live telemetry simulator..." -ForegroundColor Green

$SimulatorCommand = "Set-Location '$Root'; & '$BackendPython' '$Simulator' --interval-seconds $IntervalSeconds --fault-every-seconds $FaultEverySeconds --fault-duration-seconds $FaultDurationSeconds"

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy", "Bypass",
    "-Command", $SimulatorCommand
)

Write-Host "`nAll three processes have been launched." -ForegroundColor Green

Write-Host "`nBackend API:      http://127.0.0.1:8000/docs"
Write-Host "AETHER Dashboard: http://127.0.0.1:8501"

Write-Host "`nWait for telemetry cycles to appear."
Write-Host "Check each PowerShell window for errors."
