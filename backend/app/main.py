from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.api.metrics_routes import metrics_router

app = FastAPI(title="AccessGuard Ledger")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(metrics_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "project": "AccessGuard Ledger"}
