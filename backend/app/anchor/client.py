import base64
import json

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ANCHOR = "http://127.0.0.1:8001"
SIGNED_FIELDS = ["genesis_hash", "sequence", "latest_hash", "timestamp", "prev_receipt"]


class AnchorUnavailable(Exception):
    pass


def _get(path, **params):
    try:
        r = httpx.get(ANCHOR + path, params=params, timeout=3)
    except httpx.HTTPError as e:
        raise AnchorUnavailable(str(e))
    r.raise_for_status()
    return r.json()


def public_key() -> Ed25519PublicKey:
    raw = base64.b64decode(_get("/anchor/public-key")["public_key"])
    return Ed25519PublicKey.from_public_bytes(raw)


def checkpoints(genesis_hash: str) -> list:
    return _get("/anchor/checkpoints", genesis_hash=genesis_hash)["checkpoints"]


def publish(genesis_hash: str, sequence: int, latest_hash: str) -> dict:
    body = {"genesis_hash": genesis_hash, "sequence": sequence, "latest_hash": latest_hash}
    try:
        r = httpx.post(ANCHOR + "/anchor/publish", json=body, timeout=3)
    except httpx.HTTPError as e:
        raise AnchorUnavailable(str(e))
    if r.status_code == 200:
        return {"ok": True, "checkpoint": r.json()}
    return {"ok": False, "detail": r.json().get("detail", "Rejected")}


def verify_signature(cp: dict, pub: Ed25519PublicKey) -> bool:
    payload = json.dumps(
        {k: cp[k] for k in SIGNED_FIELDS}, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    try:
        pub.verify(base64.b64decode(cp["signature"]), payload)
        return True
    except InvalidSignature:
        return False
