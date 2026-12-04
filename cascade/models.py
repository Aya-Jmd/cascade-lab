from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

ARCHETYPES = ("fundamentals", "sentiment", "contrarian")
PERSONAS = [
    {"id": f"p{i:02d}", "name": name, "archetype": kind, "brief": brief}
    for i, (name, kind, brief) in enumerate([
        ("The Analyst", "fundamentals", "Prioritize primary sources and the resolution criteria."),
        ("The Economist", "fundamentals", "Separate mechanism from speculation; inspect base rates."),
        ("The Researcher", "fundamentals", "Require independent corroboration before changing belief."),
        ("The Observer", "fundamentals", "Look for disconfirming evidence and source timestamps."),
        ("The Narrator", "sentiment", "Track which story attracts attention; distinguish reach from truth."),
        ("The Momentum Reader", "sentiment", "Interpret crowd conviction and recent odds movement."),
        ("The Community Reader", "sentiment", "Read comments for sentiment and uncertainty."),
        ("The Skeptic", "contrarian", "Challenge popular explanations and correlated evidence."),
        ("The Risk Auditor", "contrarian", "Test the opposite thesis and identify shared assumptions."),
        ("The Independent", "contrarian", "Fade unsupported consensus; explain why with citations."),
    ], 1)
]


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def slug_from_input(value):
    value = value.strip()
    if value.startswith("https://"):
        parsed = urlparse(value)
        if parsed.hostname not in {"polymarket.com", "www.polymarket.com"}:
            raise ValueError("Enter a Polymarket URL or market slug.")
        value = parsed.path.rstrip("/").split("/")[-1]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,190}", value):
        raise ValueError("Invalid market slug.")
    return value


def numeric(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be a finite number in [0, 1]")


def validate_rows(rows, *, group, round_n, peers, seeds, model=None, allowed_sources=None, personas=None):
    assigned = PERSONAS if personas is None else personas
    if not isinstance(rows, list) or len(rows) != len(assigned):
        raise ValueError(f"Expected exactly {len(assigned)} decision rows")
    roster = {p["id"]: p for p in assigned}
    seen = set()
    for d in rows:
        if not isinstance(d, dict):
            raise ValueError("Decision must be an object")
        required = {"decision_id", "persona", "archetype", "group", "round", "model", "action", "p_yes", "confidence", "rationale", "cited_decision_ids", "cited_seed_ids", "sources"}
        if not required <= d.keys():
            raise ValueError(f"Missing decision fields: {sorted(required - d.keys())}")
        p = roster.get(d["persona"])
        if not p or d["persona"] in seen:
            raise ValueError("Unknown or duplicate persona")
        seen.add(d["persona"])
        expected = f"{group}-r{round_n}-{p['id']}"
        if d["decision_id"] != expected or d["archetype"] != p["archetype"] or d["group"] != group or type(d["round"]) is not int or d["round"] != round_n:
            raise ValueError("Decision identity does not match the assigned round and persona")
        numeric(d["p_yes"], "p_yes")
        numeric(d["confidence"], "confidence")
        if d["action"] not in {"buy", "sell", "hold"}:
            raise ValueError("Invalid action")
        if not isinstance(d["rationale"], str) or not 10 <= len(d["rationale"]) <= 6000:
            raise ValueError("Rationale must be 10–6000 characters")
        if not isinstance(d["model"], str) or not d["model"].strip():
            raise ValueError("Model is required")
        if model and d["model"] != model:
            raise ValueError("Model does not match the locked assignment")
        for key, allowed in [("cited_decision_ids", peers), ("cited_seed_ids", seeds)]:
            ids = d[key]
            if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids) or len(ids) != len(set(ids)) or not set(ids) <= set(allowed):
                raise ValueError(f"Invalid {key}: citations must reference supplied evidence")
        if (group == "control" or round_n == 1) and d["cited_decision_ids"]:
            raise ValueError("Control and round 1 may not cite peer decisions")
        if not isinstance(d["sources"], list) or any(not isinstance(s, str) or not s.startswith("https://") for s in d["sources"]):
            raise ValueError("Sources must be HTTPS URLs")
        if allowed_sources is not None and not set(d["sources"]) <= set(allowed_sources):
            raise ValueError("A source URL was not supplied in the frozen snapshot")
    return rows


def embedding(text, dimensions=64):
    """Deterministic lexical hash vector, not a semantic embedding model."""
    v = [0.0] * dimensions
    for token in re.findall(r"[a-z]{3,}", text.lower()):
        h = hashlib.sha256(token.encode()).digest()
        v[int.from_bytes(h[:2], "big") % dimensions] += 1 if h[2] % 2 else -1
    norm = math.sqrt(sum(x*x for x in v)) or 1
    return [x/norm for x in v]
