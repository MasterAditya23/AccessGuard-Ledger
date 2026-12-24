from fastapi import APIRouter
from app.metrics import compute_metrics

metrics_router = APIRouter(prefix="/api")


@metrics_router.get("/metrics")
def metrics():
    return compute_metrics()
