from fastapi import FastAPI

app = FastAPI(title="AccessGuard Ledger")


@app.get("/api/health")
def health():
    return {"status": "ok", "project": "AccessGuard Ledger"}

