"""System health, fault taxonomy, and benchmark endpoints."""
from fastapi import APIRouter

from schemas import BenchmarkResponse, FAULT_CLASSES, HealthResponse, TaxonomyResponse
from services.ml_service import get_benchmark_metrics

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", service="aether-backend")


@router.get("/api/taxonomy", response_model=TaxonomyResponse)
def taxonomy():
    return TaxonomyResponse(fault_classes=FAULT_CLASSES)


@router.get("/api/benchmark", response_model=BenchmarkResponse)
def benchmark():
    return BenchmarkResponse(**get_benchmark_metrics())
