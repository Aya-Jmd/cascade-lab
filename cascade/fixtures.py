"""Fabricated teaching cases. No Antinuous calls, market captures, or accuracy claims."""
from pathlib import Path

from .engine import persist_run
from .models import PERSONAS, fingerprint, validate_rows

SCENARIOS = {
    "viral-fakeout": {"question": "Will the rumoured Atlas protocol upgrade ship this week?", "rumour": "An anonymous account says the launch has been confirmed.", "price": .19, "control": .24,
        "rounds": [{"fundamentals": .27, "sentiment": .39, "contrarian": .23}, {"fundamentals": .29, "sentiment": .68, "contrarian": .24}, {"fundamentals": .29, "sentiment": .88, "contrarian": .23}], "y": 0,
        "posts": ["Viral rumour: Atlas upgrade is confirmed. Everyone is sharing the same anonymous screenshot.", "Primary source: the release tracker still lists two unresolved security checks.", "Supply-chain panic is spreading through the comments, without a named source."]},
    "durable-consensus": {"question": "Will the fictional Northstar test launch proceed on schedule?", "rumour": "The final technical review reports all launch checks passed.", "price": .55, "control": .67,
        "rounds": [{"fundamentals": .69, "sentiment": .68, "contrarian": .63}, {"fundamentals": .74, "sentiment": .73, "contrarian": .69}, {"fundamentals": .77, "sentiment": .75, "contrarian": .72}], "y": 1,
        "posts": ["Primary source: the technical review confirms completion of every published check.", "Independent verification corroborates the published launch readiness report.", "The schedule and test logs agree; community confidence has increased."]},
    "polarised-stalemate": {"question": "Will the fictional Meridian vote pass on Friday?", "rumour": "Two opposing campaign groups claim they have enough votes.", "price": .48, "control": .46,
        "rounds": [{"fundamentals": .65, "sentiment": .43, "contrarian": .29}, {"fundamentals": .70, "sentiment": .41, "contrarian": .24}, {"fundamentals": .74, "sentiment": .40, "contrarian": .20}], "y": 0,
        "posts": ["The published count suggests a narrow majority, but several members remain uncommitted.", "Social chatter repeats incompatible claims from rival groups.", "Contrarian view: the public whip count ignores the abstention rule."]},
}


def build_fixtures(root):
    root = Path(root)
    for slug, spec in SCENARIOS.items():
        target = root / slug
        if target.exists():
            continue
        snapshot = {"schema_version": 1, "provenance": "synthetic-fixture", "snapshot_at": "2026-12-04T00:00:00Z", "rumour": spec["rumour"],
                    "market": {"slug": slug, "question": spec["question"], "description": "Fictional market for an offline teaching scenario.", "yes_price": spec["price"], "yes_label": "Yes", "outcomes": ["Yes", "No"], "outcomePrices": [str(spec["price"]), str(1-spec["price"])], "clobTokenIds": [], "closed": False, "umaResolutionStatus": None, "endDate": "2026-12-05T00:00:00Z", "liquidity": 0, "bid": None, "ask": None},
                    "posts": [{"id": f"seed-{i}", "text": text, "platform": "Synthetic", "url": "https://example.org/fictional-evidence"} for i, text in enumerate(spec["posts"], 1)],
                    "history": [], "book": None, "fetch_errors": {}, "outcome": {"resolved": True, "y": spec["y"], "winner": "Yes" if spec["y"] else "No"}}
        snapshot["snapshot_sha256"] = fingerprint(snapshot)
        decisions = []
        previous = []
        for group, n in [("control", 0), ("networked", 1), ("networked", 2), ("networked", 3)]:
            batch = []
            for i, p in enumerate(PERSONAS):
                kind = p["archetype"]
                prob = spec["control"] if group == "control" else spec["rounds"][n-1][kind]
                prob = round(prob + (i%3 - 1)*.008, 4)
                peers = []
                if group == "networked" and n > 1:
                    peers = [d["decision_id"] for d in previous if d["archetype"] == kind][:2]
                seed = "seed-1" if kind == "sentiment" else "seed-2" if kind == "fundamentals" else "seed-3"
                reason = {"sentiment": f"The widely repeated narrative in {seed} attracts attention. Its repetition {'and the cited peer views' if peers else 'alone'} shifts this persona's conviction; popularity does not verify the claim.",
                          "fundamentals": f"The primary-source evidence in {seed} matters more than the rumour. {'Cited peers reinforce the same evidence.' if peers else 'No peer reasons were supplied.'}",
                          "contrarian": f"I challenge the consensus using the missing evidence in {seed}. {'I explicitly considered the cited earlier decisions.' if peers else 'This is an independent baseline view.'}"}[kind]
                batch.append({"decision_id": f"{group}-r{n}-{p['id']}", "persona": p["id"], "archetype": kind, "group": group, "round": n, "model": "synthetic-rule-fixture-v1", "action": "buy" if prob > spec["price"]+.03 else "sell" if prob < spec["price"]-.03 else "hold", "p_yes": prob, "confidence": .65, "rationale": reason, "cited_decision_ids": peers, "cited_seed_ids": [seed] if n <= 1 else [], "sources": []})
            validate_rows(batch, group=group, round_n=n, peers={d["decision_id"] for d in previous} if n>1 else set(), seeds={p["id"] for p in snapshot["posts"]})
            decisions.extend(batch)
            if group == "networked":
                previous = batch
        p_judge = sum(d["p_yes"] for d in previous)/len(previous)
        judge = {"model": "synthetic-mean-fixture-v1", "p_yes": p_judge, "call": "YES" if p_judge >= .5 else "NO", "rationale": "Illustrative arithmetic mean of round 3 decisions. No frontier model or historical calibration was used."}
        persist_run(target, snapshot, decisions, judge, run_id=slug, provenance="synthetic-fixture", raw={"provider": "synthetic-fixture", "notice": "Fabricated decisions for offline testing; these are not cached Antinuous responses.", "rounds": decisions},)
