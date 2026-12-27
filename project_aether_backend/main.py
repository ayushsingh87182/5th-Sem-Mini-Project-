"""FastAPI entrypoint for the Project AETHER backend."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from routers import autonomy, copilot, governance, intelligence, system, telemetry


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="PROJECT AETHER API",
    description="Local-first FastAPI backend for the air-gapped MPLS operations console.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(telemetry.router)
app.include_router(intelligence.router)
app.include_router(copilot.router)
app.include_router(autonomy.router)
app.include_router(governance.router)
