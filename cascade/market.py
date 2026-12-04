from __future__ import annotations

import json
import math
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .models import fingerprint, now, slug_from_input

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"


def get_json(url):
    request = Request(url, headers={"User-Agent": "CascadeLab/0.1", "Accept": "application/json"})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def array(value):
    return json.loads(value) if isinstance(value, str) else value or []


def binary_market(m):
    labels = array(m.get("outcomes"))
    prices = array(m.get("outcomePrices"))
    tokens = array(m.get("clobTokenIds"))
    if len(labels) != 2 or len(prices) != 2:
        raise ValueError("Choose a binary market with two outcomes")
    normalized = [str(x).lower() for x in labels]
    if set(normalized)=={'yes','no'}:
        index = normalized.index("yes")
    elif "up" in normalized and "down" in normalized:
        index = normalized.index("up")
    else:
        raise ValueError("Supported outcome labels: Yes/No or Up/Down")
    try: parsed=[float(p) for p in prices]
    except (ValueError,TypeError):raise ValueError('Market prices must be finite probabilities') from None
    if any(isinstance(p,bool) for p in prices) or any(not math.isfinite(p) or not 0<=p<=1 for p in parsed):
        raise ValueError('Market prices must be finite probabilities')
    if tokens and len(tokens)!=2:
        raise ValueError('Binary market token IDs must match its two outcomes')
    return labels, prices, tokens, index


def outcome(m):
    labels, prices, _, index = binary_market(m)
    values = [float(p) for p in prices]
    # A closed market with 0.99 prices is not proof of settlement.
    settled = bool(m.get("closed")) and sorted(values) == [0.0, 1.0]
    status = m.get("umaResolutionStatus")
    if status in {"proposed", "disputed"}:
        settled = False
    winner = labels[values.index(1.0)] if settled else None
    return {"resolved": settled, "winner": winner, "y": int(values[index] == 1.0) if settled else None,
            "status": status, "source": f"{GAMMA}/markets/slug/{m['slug']}", "checked_at": now()}


def fetch_snapshot(value, rumour="", include_comments=False):
    slug = slug_from_input(value)
    errors = {}
    try:
        market = get_json(f"{GAMMA}/markets/slug/{slug}")
    except Exception as market_error:
        try:
            event = get_json(f"{GAMMA}/events/slug/{slug}")
        except Exception:
            raise ValueError(f"Market could not be fetched: {market_error}") from market_error
        candidates = event.get("markets", [])
        if len(candidates) != 1:
            raise ValueError("This event contains multiple markets. Paste a specific market slug.")
        market = candidates[0]
    labels, prices, tokens, index = binary_market(market)
    events = market.get("events") or []
    event_id = events[0].get("id") if events else None
    tasks = {}
    if event_id and include_comments:
        tasks["comments"] = f"{GAMMA}/comments?" + urlencode({"parent_entity_type": "Event", "parent_entity_id": event_id, "limit": 30, "order": "createdAt", "ascending": "false"})
    if tokens:
        tasks["book"] = f"{CLOB}/book?" + urlencode({"token_id": tokens[index]})
        tasks["history"] = f"{CLOB}/prices-history?" + urlencode({"market": tokens[index], "interval": "1d", "fidelity": 10})
    fetched = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {k: pool.submit(get_json, u) for k, u in tasks.items()}
        for key, future in futures.items():
            try:
                fetched[key] = future.result()
            except Exception as e:
                errors[key] = str(e)
    posts = [{"id": f"comment-{p['id']}", "text": str(p.get("body", ""))[:4000],
              "url": f"https://polymarket.com/event/{events[0]['slug']}", "platform": "Polymarket"}
             for p in fetched.get("comments", []) if isinstance(p, dict) and p.get("id") and p.get("body")]
    snapshot = {"schema_version": 1, "provenance": "polymarket-public-api", "snapshot_at": now(), "rumour": rumour[:2000],
                "market": {"slug": market["slug"], "question": market["question"], "description": market.get("description", ""),
                           "yes_price": float(prices[index]), "yes_label": labels[index], "outcomes": labels,
                           "source_url":f"https://polymarket.com/event/{events[0]['slug'] if events else market['slug']}",
                           "outcomePrices": prices, "clobTokenIds": tokens, "closed": bool(market.get("closed")),
                           "umaResolutionStatus": market.get("umaResolutionStatus"), "endDate": market.get("endDate"),
                           "bid": market.get("bestBid"), "ask": market.get("bestAsk"), "liquidity": float(market.get("liquidity") or 0)},
                "posts": posts, "book": fetched.get("book"), "history": fetched.get("history", {}).get("history", []),
                "fetch_errors": errors, "raw_market": market}
    snapshot["snapshot_sha256"] = fingerprint(snapshot)
    return snapshot
