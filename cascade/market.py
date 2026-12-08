from __future__ import annotations

import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from .models import fingerprint, now, slug_from_input

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
NEWSLETTER_DOMAINS = (
    "substack.com",
    "beehiiv.com",
    "medium.com",
    "stratechery.com",
    "economist.com",
    "ft.com",
    "bloomberg.com",
    "nytimes.com",
    "wsj.com",
    "theathletic.com",
    "defector.com",
    "silverbulletin.net",
    "morningbrew.com",
    "slowboring.com",
    "bankrate.com",
    "theblock.co",
    "coindesk.com",
    "decrypt.co",
)
NEWSLETTER_HINTS = ("newsletter", "digest", "substack", "dispatch", "briefing", "athletic", "economist", "bloomberg", "coindesk")


def market_search_query(market, max_len=120):
    """Derive concise keyword search query from a Polymarket contract."""
    events = market.get("events") or []
    if events and isinstance(events[0], dict) and events[0].get("title"):
        base = str(events[0]["title"])
    else:
        base = str(market.get("question") or market.get("slug", "")).replace("-", " ")
    cleaned = re.sub(r"\bWill\b", "", base, flags=re.I)
    cleaned = re.sub(
        r"\bon\s+(?:\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:,\s*\d{4})?)",
        "",
        cleaned,
        flags=re.I,
    )
    cleaned = re.sub(r"\b(?:end in a draw|win|Exact Score|Up or Down|in December|make no change to the)\b", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\b(?:FC|CF|SC|AFC|KV|SK|FK)\b", "", cleaned)
    cleaned = re.sub(r"\bvs\.?(?=\s|$)", " ", cleaned, flags=re.I)
    cleaned = re.sub(r"[?!:()\[\]—–-]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return (cleaned or str(market.get("slug", "")).replace("-", " "))[:max_len].strip()


def classify_media_platform(url, source_name=""):
    host = (urlparse(str(url or "")).hostname or "").lower()
    joined = f"{host} {source_name}".lower()
    if any(dom in host for dom in NEWSLETTER_DOMAINS) or any(hint in joined for hint in NEWSLETTER_HINTS):
        return "Newsletter"
    return "News"


def parse_rss_items(xml_bytes, *, limit=6):
    """Parse standard RSS 2.0 items into normalized News/Newsletter post dicts."""
    root = ET.fromstring(xml_bytes)
    posts, seen = [], set()
    for item in root.findall(".//item"):
        title = re.sub(r"\s+", " ", (item.findtext("title") or "")).strip()
        link = (item.findtext("link") or "").strip()
        pub_date = re.sub(r"\s+", " ", (item.findtext("pubDate") or "")).strip()
        src_el = item.find("source")
        source_name = re.sub(r"\s+", " ", (src_el.text if src_el is not None and src_el.text else "")).strip()
        source_url = (src_el.attrib.get("url", "").strip() if src_el is not None else "")
        use_source = "news.google.com/rss/articles/" in link and source_url.startswith("https://")
        target_url = source_url if use_source else (link if link.startswith("https://") else source_url)
        if not title or not target_url.startswith("https://"):
            continue
        key = re.sub(r"[^a-z0-9]+", "", title.lower())[:64]
        if not key or key in seen:
            continue
        seen.add(key)
        platform = classify_media_platform(source_url or target_url, source_name)
        prefix = "newsletter" if platform == "Newsletter" else "news"
        digest = hashlib.sha256(((link or target_url) + title).encode("utf-8")).hexdigest()[:12]
        label = source_name or (urlparse(target_url).hostname or "Press")
        stamp = pub_date[:22] if pub_date else "recent"
        posts.append({
            "id": f"{prefix}-{digest}",
            "text": f"{label} ({stamp}): {title}"[:4000],
            "url": target_url,
            "platform": platform,
            "author": label,
            "published_at": pub_date,
        })
        if len(posts) >= limit:
            break
    return posts


def fetch_news_rss(market, *, query=None, limit=6, opener=None):
    """Capture public spot news and newsletter RSS articles for a market (zero SandBase quota)."""
    q = (query or market_search_query(market, max_len=110)).strip()
    if not q:
        return []
    open_fn = opener or urlopen

    def run_rss(search_q, cap):
        url = "https://news.google.com/rss/search?" + urlencode({"q": search_q, "hl": "en-US", "gl": "US", "ceid": "US:en"})
        request = Request(url, headers={"User-Agent": "CascadeLab/0.1", "Accept": "application/rss+xml, application/xml, text/xml"})
        with open_fn(request, timeout=15) as response:
            return parse_rss_items(response.read(), limit=cap)

    posts = run_rss(q, limit)
    if opener is None and limit >= 3 and sum(p.get("platform") == "Newsletter" for p in posts) < 2:
        try:
            briefings = run_rss(f"{q} (site:substack.com OR newsletter OR preview OR analysis)", max(2, limit // 2))
            seen = {p["id"] for p in posts}
            for item in briefings:
                if item["id"] not in seen:
                    posts.append(item)
                    seen.add(item["id"])
                    if len(posts) >= limit + 2:
                        break
        except Exception:
            pass
    return posts[: limit + 2]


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
    legacy = m.get("umaResolutionStatus")
    modern = m.get("resolutionStatus")
    states = [(legacy, {"resolved", "settled"}), (modern, {"resolved"})]
    reported = [(value, final) for value, final in states if value not in (None, "")]
    # Closed is a trading flag, not an oracle-finality signal. Unknown or conflicting
    # lifecycle states fail closed; split/void payouts cannot enter binary scoring.
    settled = m.get("closed") is True and sorted(values) == [0.0, 1.0] and bool(reported)
    settled = settled and all(isinstance(value, str) and value in final for value, final in reported)
    status = modern or legacy
    winner = labels[values.index(1.0)] if settled else None
    return {"resolved": settled, "winner": winner, "y": int(values[index] == 1.0) if settled else None,
            "status": status, "source": f"{GAMMA}/markets/slug/{m['slug']}", "checked_at": now()}


def metadata_snapshot(market, *, provider, rumour="", request_evidence=None, posts=None, book=None, history=None, fetch_errors=None, capture_notes=None, extra_requests=None):
    """Freeze an authentic provider response with optional social/dynamics captures."""
    labels, prices, tokens, index = binary_market(market)
    slug = slug_from_input(market['slug'])
    events = market.get('events') or []
    notes = capture_notes if capture_notes is not None else ['Market metadata only; order book, price history and comments were not requested.']
    snapshot = {'schema_version': 1, 'provenance': 'polymarket-public-api',
                'data_provider': provider, 'snapshot_at': now(), 'rumour': rumour[:2000],
                'market': {'slug': slug, 'question': market['question'],
                           'description': market.get('description', ''), 'yes_price': float(prices[index]),
                           'yes_label': labels[index], 'outcomes': labels, 'outcomePrices': prices,
                           'clobTokenIds': tokens, 'closed': market.get('closed') is True,
                           'source_url': 'https://polymarket.com/event/'+(events[0]['slug'] if events else slug),
                           'umaResolutionStatus': market.get('umaResolutionStatus'),
                           'endDate': market.get('endDate'), 'bid': market.get('bestBid'),
                           'ask': market.get('bestAsk'), 'liquidity': float(market.get('liquidity') or 0)},
                'posts': list(posts or []), 'book': book, 'history': list(history or []),
                'fetch_errors': dict(fetch_errors or {}),
                'capture_notes': list(notes),
                'raw_market': market, 'provider_request': request_evidence or {}}
    if extra_requests:
        snapshot['provider_requests'] = extra_requests
    snapshot['snapshot_sha256'] = fingerprint(snapshot)
    return snapshot


def fetch_comments(market, *, limit=30):
    events = market.get("events") or []
    event_id = events[0].get("id") if events else None
    if not event_id:
        return []
    url = f"{GAMMA}/comments?" + urlencode({"parent_entity_type": "Event", "parent_entity_id": event_id, "limit": limit, "order": "createdAt", "ascending": "false"})
    rows = get_json(url)
    event_slug = events[0].get("slug") or market.get("slug", "")
    return [{"id": f"comment-{p['id']}", "text": str(p.get("body", ""))[:4000],
             "url": f"https://polymarket.com/event/{event_slug}", "platform": "Polymarket"}
            for p in (rows if isinstance(rows, list) else []) if isinstance(p, dict) and p.get("id") and p.get("body")]


def fetch_clob_dynamics(market):
    _, _, tokens, index = binary_market(market)
    if not tokens:
        return None, [], {}
    tasks = {
        "book": f"{CLOB}/book?" + urlencode({"token_id": tokens[index]}),
        "history": f"{CLOB}/prices-history?" + urlencode({"market": tokens[index], "interval": "1d", "fidelity": 10}),
    }
    fetched, errors = {}, {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {k: pool.submit(get_json, u) for k, u in tasks.items()}
        for key, future in futures.items():
            try:
                fetched[key] = future.result()
            except Exception as e:
                errors[key] = str(e)
    return fetched.get("book"), fetched.get("history", {}).get("history", []), errors


def fetch_snapshot(value, rumour="", include_comments=False, *, sandbase_client=None, include_x=False, x_query=None, x_limit=6, include_news=False, include_web=False, news_limit=5):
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
    posts = []
    extra_requests = {}
    if include_x:
        if sandbase_client is None:
            raise ValueError("SandBase client is required to fetch X/Twitter posts")
        from .sandbase import twitter_query_for_market
        query = x_query or twitter_query_for_market(market)
        try:
            posts.extend(sandbase_client.search_twitter(query, limit=x_limit))
            if sandbase_client.last_request:
                extra_requests["twitter"] = sandbase_client.last_request
        except Exception as exc:
            errors["x"] = str(exc)
    if include_web:
        if sandbase_client is None:
            raise ValueError("SandBase client is required to fetch web/newsletter search")
        query = market_search_query(market)
        try:
            posts.extend(sandbase_client.search_web(query, limit=news_limit))
            if sandbase_client.last_request:
                extra_requests["web"] = sandbase_client.last_request
        except Exception as exc:
            errors["web"] = str(exc)
    if include_news:
        try:
            posts.extend(fetch_news_rss(market, limit=news_limit))
        except Exception as exc:
            errors["news"] = str(exc)
    posts.extend({"id": f"comment-{p['id']}", "text": str(p.get("body", ""))[:4000],
                  "url": f"https://polymarket.com/event/{events[0]['slug']}", "platform": "Polymarket"}
                 for p in fetched.get("comments", []) if isinstance(p, dict) and p.get("id") and p.get("body"))
    snapshot = {"schema_version": 1, "provenance": "polymarket-public-api", "snapshot_at": now(), "rumour": rumour[:2000],
                "market": {"slug": market["slug"], "question": market["question"], "description": market.get("description", ""),
                           "yes_price": float(prices[index]), "yes_label": labels[index], "outcomes": labels,
                           "source_url":f"https://polymarket.com/event/{events[0]['slug'] if events else market['slug']}",
                           "outcomePrices": prices, "clobTokenIds": tokens, "closed": bool(market.get("closed")),
                           "umaResolutionStatus": market.get("umaResolutionStatus"), "endDate": market.get("endDate"),
                           "bid": market.get("bestBid"), "ask": market.get("bestAsk"), "liquidity": float(market.get("liquidity") or 0)},
                "posts": posts, "book": fetched.get("book"), "history": fetched.get("history", {}).get("history", []),
                "fetch_errors": errors, "raw_market": market}
    if extra_requests:
        snapshot["provider_requests"] = extra_requests
    snapshot["snapshot_sha256"] = fingerprint(snapshot)
    return snapshot


def enrich_snapshot(snapshot, *, include_news=False, sandbase_client=None, include_web=False, news_limit=5, refresh_clob=False):
    """Safely add non-overlapping news/newsletter/web spots to an unpredicted snapshot and re-fingerprint."""
    existing_posts = list(snapshot.get("posts") or [])
    seen_ids = {p.get("id") for p in existing_posts}
    errors = dict(snapshot.get("fetch_errors") or {})
    notes = list(snapshot.get("capture_notes") or [])
    extra = dict(snapshot.get("provider_requests") or {})
    raw_market = snapshot.get("raw_market") or snapshot.get("market") or {}
    if include_news:
        try:
            news_posts = fetch_news_rss(raw_market, limit=news_limit)
            added = 0
            for post in news_posts:
                if post["id"] not in seen_ids:
                    existing_posts.append(post)
                    seen_ids.add(post["id"])
                    added += 1
            notes.append(f"Public news/newsletter RSS spots captured (added={added}).")
            errors.pop("news", None)
        except Exception as exc:
            errors["news"] = str(exc)
    if include_web and sandbase_client is not None:
        try:
            web_posts = sandbase_client.search_web(market_search_query(raw_market), limit=news_limit)
            added = 0
            for post in web_posts:
                if post["id"] not in seen_ids:
                    existing_posts.append(post)
                    seen_ids.add(post["id"])
                    added += 1
            if sandbase_client.last_request:
                extra["web"] = sandbase_client.last_request
            notes.append(f"SandBase web/newsletter search captured (added={added}).")
            errors.pop("web", None)
        except Exception as exc:
            errors["web"] = str(exc)
    updated = {**snapshot, "posts": existing_posts, "fetch_errors": errors, "capture_notes": notes}
    if extra:
        updated["provider_requests"] = extra
    if refresh_clob and raw_market:
        book, history, dyn_err = fetch_clob_dynamics(raw_market)
        if book is not None:
            updated["book"] = book
        if history:
            updated["history"] = history
        updated["fetch_errors"].update(dyn_err)
    updated["snapshot_at"] = now()
    updated.pop("snapshot_sha256", None)
    updated["snapshot_sha256"] = fingerprint(updated)
    return updated
