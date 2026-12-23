from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(title="AccessGuard Ledger")
app.include_router(router)


@app.get("/api/health")
def health():
    return {"status": "ok", "project": "AccessGuard Ledger"}

