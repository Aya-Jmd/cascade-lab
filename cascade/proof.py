from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from .models import canonical, now


def seal(predictions, directory, private_key=None):
    directory = Path(directory)
    payload = canonical(predictions)
    key = private_key or Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    manifest = {"schema_version": 1, "sha256": hashlib.sha256(payload).hexdigest(), "signed_at": now(),
                "public_key": base64.b64encode(public).decode(), "signature": base64.b64encode(key.sign(payload)).decode(),
                "algorithm": "Ed25519", "public_timestamp": None, "publication": None,
                "timing_claim": "No independently verified public timestamp. This signature proves integrity, not pre-outcome publication."}
    (directory / "predictions.json").write_bytes(payload)
    (directory / "proof.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def verify(directory, *, graph_predictions=None, trusted_key=None):
    directory = Path(directory)
    proof = json.loads((directory / "proof.json").read_text(encoding="utf-8"))
    payload = (directory / "predictions.json").read_bytes()
    actual = hashlib.sha256(payload).hexdigest()
    hash_valid = actual == proof["sha256"]
    signature_valid = False
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(proof["public_key"], validate=True)).verify(base64.b64decode(proof["signature"], validate=True), payload)
        signature_valid = True
    except Exception:
        pass
    graph_match = canonical(graph_predictions) == payload if graph_predictions is not None else None
    identity_valid = trusted_key == proof["public_key"] if trusted_key else None
    timestamp = {"verified":False,"reason":"No independent timestamp receipt"}
    if (directory / "rekor.json").exists() and (directory / "rekor-log-key.pem").exists():
        from .timestamp import verify_receipt
        timestamp = verify_receipt(json.loads((directory/'rekor.json').read_text(encoding='utf-8')),actual,(directory/'rekor-log-key.pem').read_bytes())
    timing_claim = proof["timing_claim"]
    if timestamp['verified']:
        from datetime import datetime,timezone
        logged = datetime.fromtimestamp(timestamp['integrated_time'],timezone.utc).isoformat()
        timing_claim = f"Rekor signed-entry timestamp verified at {logged}. This attests to the logged digest, not forecast accuracy."
        try:
            prediction = json.loads(payload)
            end = datetime.fromisoformat(prediction['market']['end_date'].replace('Z','+00:00')).timestamp()
            timestamp['before_scheduled_end'] = timestamp['integrated_time'] < end
        except (KeyError,ValueError,TypeError):
            timestamp['before_scheduled_end'] = None
    return {"valid": hash_valid and signature_valid and graph_match is not False and identity_valid is not False,
            "hash_valid": hash_valid, "signature_valid": signature_valid, "graph_match": graph_match, "identity_valid": identity_valid,
            "sha256": actual, "expected_sha256": proof["sha256"], "public_key": proof["public_key"],
            "public_timestamp_verified": timestamp['verified'], "timing_claim": timing_claim, "timestamp":timestamp}
