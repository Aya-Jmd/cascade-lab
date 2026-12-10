# Live SWARM Prediction Batch — 8 December 2026

Sanitized record of the **20 open binary Polymarket forecasts** generated via SandBase + multi-source intelligence feeds + Relate 1.5.0 for contracts ending between `2026-12-08 16:00` and `2026-12-09 16:00` (`Europe/Paris`).

> **Epistemic notice:** All 20 markets were open at forecast capture (`2026-12-08T11:26Z`–`12:18Z`), and all 20 canonical SHA-256 digests were committed to GitHub in `e7f8ad3e7dd42053f753b523be4c05995f9bf36c` (GitHub Actions CI `48061363826`, `2026-12-08T12:36:24Z`) hours before any contract ended (`16:15Z` onward). In addition, **13 still-open contracts (#8–#20)** carry independent Sigstore Rekor receipts logged `2026-12-08T18:45:48Z`–`18:46:20Z` (`before_scheduled_end=true`), and all 20 sanitized proof bundles (`predictions.json`, `proof.json`, dossiers, Rekor receipts, and 20 Gamma settlement captures) are published under [`evidence/dec8-swarm-batch/`](../evidence/dec8-swarm-batch/README.md). All **20/20** contracts have settled (checked `2026-12-10T07:17:44Z`). Build gate **G2** (prospective calibrated accuracy) stays **OPEN**: 20 partly related contracts are descriptive data, not a statistically powered evaluation. Public copies of the `.rl` graphs are in the same folder; raw provider caches and local keys stay private.

## Architecture & Anti-Flat-Prediction Design

### Multi-Source Data Inputs (`snapshot.json`)
- **Polymarket primary contract & horizon:** question, exact resolution rules, outcome labels, frozen `yes_price`, and `days_to_scheduled_end`.
- **CLOB order book & intraday trajectory (`observed_market_data`):** live `best_bid`, `best_ask`, `spread`, `top5_bid_size`, `top5_ask_size`, and 24-hour price history (every market verified `book=True`).
- **Real X/Twitter trends (`twitter/web/search-timeline`):** captured via SandBase into `SocialPost` (`platform: "X"`).
- **Public journalism & analytical newsletters (`fetch_news_rss` + SandBase `tavily/search`):** normalized into `"News"` and `"Newsletter"` seeds with canonical HTTPS URLs.

### 7-Vendor SWARM Cluster (`model_roster`) & Cognitive Phases
To eliminate the homogeneous "flat prediction" echo effect (where one model at fixed temperature outputs the same probability 10 times):
1. **10 distinct epistemic personas & staggered temperatures (`0.25–0.70`)** across **7 distinct LLM vendors** (`anthropic/claude-haiku-4.5`, `deepseek/deepseek-v4.1-flash`, `google/gemini-3-flash-preview`, `google/gemini-2.5-flash-lite`, `openai/gpt-4o-mini`, `openai/gpt-4.1-mini`, `x-ai/grok-4.6`, `moonshotai/kimi-k3`, `meta/llama-3.3-70b-instruct`).
2. **Four isolated phases (`41` LLM calls per market):**
   - `control` (`r0`): blind independent baseline (`peer_decisions=[]`).
   - `networked r1` (`SWARM_PHASE_1_BRAINSTORM`): independent multi-source brainstorm.
   - `networked r2` (`SWARM_PHASE_2_DEBATE`): adversarial peer critique using `swarm_board_summary` + automatic `<5.0 pp FLAT CONSENSUS ALERT`.
   - `networked r3` (`SWARM_PHASE_3_REBRAINSTORM`): post-debate selective revision.
   - `Judge` (`anthropic/claude-haiku-4.5`): weighs full `swarm_progression`, penalizes shared-seed echo cascades, and commits the primary call.

### Controlled Comparison: Before vs. After SWARM on `ucl-fcb-mnc-2026-12-08-draw`
| Run | Architecture | Seeds | Control Mean (Spread) | Round 3 Mean (Spread) | Judge |
|---|---|---|---:|---:|---|
| Prior flat baseline (`smoke-fcb-mnc`) | Homogeneous `deepseek-v4.1-flash:free`, `T=0.2` | 6 X only | 21.5% (0.0 pp) | 21.5% (0.0 pp) | NO 21.5% |
| Upgraded SWARM (`swarm-fcb-mnc`) | 7-vendor `model_roster`, `T=0.25–0.70`, 4-phase debate | 6 X + 5 News RSS | 21.1% (15.0 pp) | 22.8% (17.0 pp) | NO 22.0% |

## 20 Completed Markets (`2026-12-08_1600-to-2026-12-09_1600`)
- **Protocol SHA-256:** `e47b602571f3300634e811ccdc6d1891de574033634dcc22ab4e1e618c869a1a`
- **Window (Paris):** `2026-12-08T16:00:00+01:00` → `2026-12-09T16:00:00+01:00`
- **Relate `audit.rl`:** `20` verified `Forecast` nodes (`13` linked to `PublicTimestamp` nodes via `TIMESTAMPED_BY`, `20` linked to `ObservedOutcome` nodes via `SCORED_AGAINST`); each market also seals an independent `run.rl` cartridge, `graph.svg`, and Ed25519 signature, with sanitized verification bundles exported to [`evidence/dec8-swarm-batch/`](../evidence/dec8-swarm-batch/README.md).

| # | Market (`slug`) | End UTC | Mkt YES | Ctrl Mean (Spread) | R3 Mean (Spread) | Judge | SWARM Verdict | Seeds Captured |
|---:|---|---|---:|---:|---:|---|---|---|
| 1 | `itsb-asc-sta-2026-12-08-sta` | 2026-12-08T16:15:00Z | 20.5% | 22.1% (33.0 pp) | 21.5% (8.0 pp) | **NO 21.0%** | `CROSS-TYPE CONSENSUS` | News:10, X:6 |
| 2 | `bitcoin-above-50k-on-december-8-2026` | 2026-12-08T17:00:00Z | 7.7% | 15.4% (28.5 pp) | 9.0% (18.0 pp) | **NO 6.0%** | `CROSS-TYPE CONSENSUS` | News:6, Newsletter:4, X:6 |
| 3 | `btc-updown-1d-1796662800` | 2026-12-08T17:00:00Z | 69.5% | 43.5% (44.0 pp) | 40.2% (52.0 pp) | **NO 42.0%** | `POLARISED STALEMATE` | News:8, Newsletter:2, X:6 |
| 4 | `elon-musk-of-tweets-december-1-december-8-2026-540-559` | 2026-12-08T17:00:00Z | 0.1% | 1.6% (15.0 pp) | 0.6% (5.0 pp) | **NO 0.1%** | `CROSS-TYPE CONSENSUS` | News:8, Newsletter:1, X:6 |
| 5 | `ucl-vf-fey-2026-12-08-fey` | 2026-12-08T17:45:00Z | 31.5% | 29.6% (17.0 pp) | 29.2% (11.0 pp) | **NO 29.0%** | `CROSS-TYPE CONSENSUS` | News:7, X:6 |
| 6 | `ucl-vil-sf-2026-12-08-sf` | 2026-12-08T17:45:00Z | 5.5% | 5.5% (8.0 pp) | 4.2% (5.5 pp) | **NO 4.0%** | `CROSS-TYPE CONSENSUS` | News:10, X:6 |
| 7 | `itsb-sam-mod-2026-12-08-mod` | 2026-12-08T18:30:00Z | 44.5% | 40.9% (25.0 pp) | 37.2% (12.0 pp) | **NO 38.0%** | `CROSS-TYPE CONSENSUS` | News:10, X:6 |
| 8 | `elc-bbr-nor-2026-12-08-nor` | 2026-12-08T19:45:00Z | 46.5% | 42.4% (15.0 pp) | 41.3% (17.5 pp) | **NO 42.0%** | `CROSS-TYPE CONSENSUS` | News:5, X:6 |
| 9 | `elc-wre-cha-2026-12-08-wre` | 2026-12-08T19:45:00Z | 55.5% | 52.4% (17.0 pp) | 48.6% (24.0 pp) | **NO 47.0%** | `POLARISED STALEMATE` | News:4, Newsletter:3, X:6 |
| 10 | `elc-whu-mid-2026-12-08-exact-score-0-2` | 2026-12-08T20:00:00Z | 4.5% | 3.7% (4.0 pp) | 4.6% (8.0 pp) | **NO 4.0%** | `CROSS-TYPE CONSENSUS` | News:5 |
| 11 | `ucl-aek1-gal-2026-12-08-gal` | 2026-12-08T20:00:00Z | 34.5% | 38.4% (37.0 pp) | 35.7% (31.0 pp) | **NO 35.0%** | `POLARISED STALEMATE` | News:5, Newsletter:1, X:6 |
| 12 | `ucl-ast-psg-2026-12-08-psg` | 2026-12-08T20:00:00Z | 47.5% | 43.4% (12.5 pp) | 44.2% (11.0 pp) | **NO 45.0%** | `CROSS-TYPE CONSENSUS` | News:5, Newsletter:1, X:6 |
| 13 | `ucl-bay-slp-2026-12-08-slp` | 2026-12-08T20:00:00Z | 5.5% | 4.6% (4.0 pp) | 4.9% (8.5 pp) | **NO 4.0%** | `CROSS-TYPE CONSENSUS` | News:5, X:6 |
| 14 | `ucl-fcb-mnc-2026-12-08-draw` | 2026-12-08T20:00:00Z | 21.5% | 20.0% (12.0 pp) | 22.4% (12.0 pp) | **NO 21.0%** | `CROSS-TYPE CONSENSUS` | News:5, X:6 |
| 15 | `ucl-mnu-rbl-2026-12-08-mnu` | 2026-12-08T20:00:00Z | 47.5% | 45.2% (14.0 pp) | 43.0% (12.5 pp) | **NO 44.0%** | `CROSS-TYPE CONSENSUS` | News:4, Newsletter:2, X:6 |
| 16 | `ucl-nap-bru-2026-12-08-draw` | 2026-12-08T20:00:00Z | 22.5% | 25.8% (53.0 pp) | 23.4% (9.0 pp) | **NO 23.5%** | `CROSS-TYPE CONSENSUS` | News:5, X:6 |
| 17 | `ucl-rom-spo-2026-12-08-spo` | 2026-12-08T20:00:00Z | 15.5% | 19.9% (16.0 pp) | 17.4% (18.0 pp) | **NO 16.0%** | `CROSS-TYPE CONSENSUS` | News:5, Newsletter:1 |
| 18 | `will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014` | 2026-12-09T00:00:00Z | 4.5% | 10.2% (26.5 pp) | 6.2% (8.0 pp) | **NO 4.5%** | `CROSS-TYPE CONSENSUS` | News:4, Newsletter:1, X:6 |
| 19 | `lowest-temperature-in-nyc-on-december-9-2026-44-45f` | 2026-12-09T12:00:00Z | 9.0% | 9.0% (8.0 pp) | 8.2% (9.0 pp) | **NO 9.0%** | `CROSS-TYPE CONSENSUS` | News:3, Newsletter:2 |
| 20 | `lowest-temperature-in-seoul-on-december-9-2026-0c` | 2026-12-09T12:00:00Z | 15.0% | 11.4% (10.0 pp) | 12.1% (13.0 pp) | **NO 12.0%** | `CROSS-TYPE CONSENSUS` | News:5, Newsletter:1 |

## Relate Graph Logic (`run.rl` & `audit.rl`)
Every completed market stores its full epistemic graph inside `run.rl` (`Market`, `Persona` with `reasoning_pattern`, `SocialPost`, `Source`, `Round`, `Decision`, `Judge`) connected via `DECIDED`, `IN_ROUND`, `ABOUT`, `SEEDED_BY`, `INFLUENCED_BY`, `CITES`, `WEIGHED`, and (once settled) `RESOLVED_AS`.
The interactive **Prediction logic** view in Cascade Lab (`ui/src/DiscussionGraph.jsx`) and batch **Relate Graph (`audit.rl`)** panel (`ui/src/PredictionBatch.jsx`) render these relationships directly from read-only Cypher queries.

## Final results (`2026-12-10T07:17:44Z`)
Read from the public Polymarket Gamma API with `predictions-check --source gamma`:
- **Settled:** `20 / 20`
- **Correct calls:** judge `17 / 20`, frozen market price `17 / 20`. The judge answered NO every time, so always answering NO would also score `17 / 20`.
- **Mean Brier score (lower is better):** SWARM R3 `0.1680` · Judge `0.1711` · Control `0.1741` · Frozen market `0.1887`

| # | Market (`slug`) | Result | Frozen market | Control / R3 mean | Judge | Judge Brier vs market |
|---:|---|---|---:|---:|---|---:|
| 1 | `itsb-asc-sta-2026-12-08-sta` | NO | 20.5% | 22.1% / 21.5% | NO 21.0% ✅ | `0.0441` vs `0.0420` |
| 2 | `bitcoin-above-50k-on-december-8-2026` | NO | 7.7% | 15.4% / 9.0% | NO 6.0% ✅ | `0.0036` vs `0.0059` |
| 3 | `btc-updown-1d-1796662800` | NO | 69.5% | 43.5% / 40.2% | NO 42.0% ✅ | `0.1764` vs `0.4830` |
| 4 | `elon-musk-of-tweets-december-1-december-8-2026-540-559` | NO | 0.1% | 1.6% / 0.6% | NO 0.1% ✅ | `0.0000` vs `0.0000` |
| 5 | `ucl-vf-fey-2026-12-08-fey` | NO | 31.5% | 29.7% / 29.2% | NO 29.0% ✅ | `0.0841` vs `0.0992` |
| 6 | `ucl-vil-sf-2026-12-08-sf` | NO | 5.5% | 5.5% / 4.2% | NO 4.0% ✅ | `0.0016` vs `0.0030` |
| 7 | `itsb-sam-mod-2026-12-08-mod` | NO | 44.5% | 40.9% / 37.2% | NO 38.0% ✅ | `0.1444` vs `0.1980` |
| 8 | `elc-bbr-nor-2026-12-08-nor` | NO | 46.5% | 42.4% / 41.3% | NO 42.0% ✅ | `0.1764` vs `0.2162` |
| 9 | `elc-wre-cha-2026-12-08-wre` | YES | 55.5% | 52.4% / 48.6% | NO 47.0% ❌ | `0.2809` vs `0.1980` |
| 10 | `elc-whu-mid-2026-12-08-exact-score-0-2` | YES | 4.5% | 3.7% / 4.6% | NO 4.0% ❌ | `0.9216` vs `0.9120` |
| 11 | `ucl-aek1-gal-2026-12-08-gal` | NO | 34.5% | 38.3% / 35.7% | NO 35.0% ✅ | `0.1225` vs `0.1190` |
| 12 | `ucl-ast-psg-2026-12-08-psg` | NO | 47.5% | 43.4% / 44.3% | NO 45.0% ✅ | `0.2025` vs `0.2256` |
| 13 | `ucl-bay-slp-2026-12-08-slp` | YES | 5.5% | 4.6% / 4.9% | NO 4.0% ❌ | `0.9216` vs `0.8930` |
| 14 | `ucl-fcb-mnc-2026-12-08-draw` | NO | 21.5% | 19.9% / 22.4% | NO 21.0% ✅ | `0.0441` vs `0.0462` |
| 15 | `ucl-mnu-rbl-2026-12-08-mnu` | NO | 47.5% | 45.2% / 43.0% | NO 44.0% ✅ | `0.1936` vs `0.2256` |
| 16 | `ucl-nap-bru-2026-12-08-draw` | NO | 22.5% | 25.8% / 23.4% | NO 23.5% ✅ | `0.0552` vs `0.0506` |
| 17 | `ucl-rom-spo-2026-12-08-spo` | NO | 15.5% | 19.8% / 17.4% | NO 16.0% ✅ | `0.0256` vs `0.0240` |
| 18 | `will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014` | NO | 4.5% | 10.2% / 6.2% | NO 4.5% ✅ | `0.0020` vs `0.0021` |
| 19 | `lowest-temperature-in-nyc-on-december-9-2026-44-45f` | NO | 9.0% | 9.0% / 8.2% | NO 9.0% ✅ | `0.0081` vs `0.0081` |
| 20 | `lowest-temperature-in-seoul-on-december-9-2026-0c` | NO | 15.0% | 11.4% / 12.1% | NO 12.0% ✅ | `0.0144` vs `0.0225` |

*Caveat:* these differences are descriptive. Twenty bets, several on the same evening or asset, cannot establish skill. Timestamps for #1-#7 rest on the public GitHub record (`e7f8ad3`, CI run `48061363826` started `2026-12-08T12:36:24Z`); #8-#20 also carry Rekor receipts. Closing times and links are in the [evidence table](../evidence/dec8-swarm-batch/README.md).

See [live-batch-validation.json](live-batch-validation.json) for machine-readable per-market metadata and Ed25519 prediction digests.
