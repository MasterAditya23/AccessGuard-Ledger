import base64
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

BASE = Path(__file__).parent
KEY_FILE = BASE / "keys" / "anchor_private.key"
STORE_FILE = BASE / "anchor_store.json"

app = FastAPI(title="AccessGuard External Anchor")


def load_key() -> Ed25519PrivateKey:
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if KEY_FILE.exists():
        return Ed25519PrivateKey.from_private_bytes(KEY_FILE.read_bytes())
    key = Ed25519PrivateKey.generate()
    KEY_FILE.write_bytes(key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    ))
    return key


KEY = load_key()
PUBLIC_RAW = KEY.public_key().public_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PublicFormat.Raw,
)


def load_store() -> list:
    if STORE_FILE.exists():
        return json.loads(STORE_FILE.read_text(encoding="utf-8"))
    return []


def save_store(items: list) -> None:
    STORE_FILE.write_text(json.dumps(items, indent=2), encoding="utf-8")


def canonical(data: dict) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


class PublishRequest(BaseModel):
    genesis_hash: str
    sequence: int
    latest_hash: str


@app.get("/anchor/health")
def health():
    return {"status": "ok", "service": "external anchor"}


@app.get("/anchor/public-key")
def public_key():
    return {"public_key": base64.b64encode(PUBLIC_RAW).decode()}


@app.get("/anchor/checkpoints")
def checkpoints(genesis_hash: str = Query(...)):
    items = [c for c in load_store() if c["genesis_hash"] == genesis_hash]
    return {"checkpoints": items}


@app.post("/anchor/publish")
def publish(req: PublishRequest):
    if req.sequence < 1:
        raise HTTPException(status_code=400, detail="Sequence must be 1 or higher")

    store = load_store()
    mine = [c for c in store if c["genesis_hash"] == req.genesis_hash]

    if mine:
        last = mine[-1]
        if req.sequence < last["sequence"]:
            raise HTTPException(status_code=409, detail="Rollback rejected: sequence is lower than the last checkpoint")
        if req.sequence == last["sequence"]:
            if req.latest_hash == last["latest_hash"]:
                return last
            raise HTTPException(status_code=409, detail="Conflict: a different hash was already anchored at this sequence")
        prev_receipt = last["receipt_hash"]
    else:
        prev_receipt = "0" * 64

    payload = {
        "genesis_hash": req.genesis_hash,
        "sequence": req.sequence,
        "latest_hash": req.latest_hash,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prev_receipt": prev_receipt,
    }
    signature = KEY.sign(canonical(payload))
    receipt_hash = hashlib.sha256(canonical(payload) + signature).hexdigest()
    checkpoint = {
        **payload,
        "signature": base64.b64encode(signature).decode(),
        "receipt_hash": receipt_hash,
    }
    store.append(checkpoint)
    save_store(store)
    return checkpoint
