# Build gates

Updated 11 December 2026. Implemented code, exercised integrations and prospective evaluation are different kinds of evidence.

| Gate | Status | Evidence / remaining work |
|---|---|---|
| Persistent Relate schema | PASS | Three synthetic cartridges; genuine ten-row probe; Dec 4 Antinuous cartridge; 20 Dec 8 SWARM `run.rl` cartridges + `audit.rl` batch store |
| SandBase Polymarket + X/Web/LLM integration | PASS | Verified `polymarket/markets`, `polymarket/markets-slug`, `twitter/web/search-timeline`, `tavily/search`, `exa/search`, and 7-vendor heterogeneous `/v1/chat/completions` SWARM `model_roster` |
| Anti-flat SWARM multi-phase orchestration | PASS | 10 distinct cognitive lenses (`T=0.25–0.70`), `Control -> Brainstorm -> Adversarial Debate -> Re-Brainstorm -> Judge`, public RSS News/Newsletter feeds; live spread widened from 0.0 pp (`smoke-fcb-mnc`) to 15–17 pp (`swarm-fcb-mnc`) and up to 52 pp across 20 batch markets |
| Antinuous OAuth + MCP discovery | PASS | Standard authorization-code + PKCE, openid only; authenticated tool discovery |
| G1a: ten valid provider rows | PASS | Genuine Antinuous response on explicitly fictional protocol-test input; requested auto, resolved DeepSeek V4.1 Flash |
| G1: provider rows through Relate transports | PASS | Ten genuine rows written over Bolt, read through HTTP and native MCP, then reopened from probe.rl |
| Fixed-population live orchestration | PASS | Forty separately scheduled persona requests plus one judge per run; completed on Dec 4 (`run-6bc2883aa988`) and all 20 markets on Dec 8 |
| Model provenance | PASS | Exact runtime IDs verified per persona and judge across both Dec 4 DeepSeek/Kimi and Dec 8 7-vendor SWARM roster (`anthropic`, `deepseek`, `google`, `openai`, `x-ai`, `moonshotai`, `meta`) |
| G2: prospective model–persona calibration | OPEN | Preregistered evaluator (now supporting per-persona `model_roster` verification) and Dec 8 20-market batch sealed (`docs/PREDICTIONS_DEC8.md` + `evidence/dec8-swarm-batch/`); `20/20` settled (judge 17/20, market 17/20), `13/20` Rekor-timestamped before close; below the 30-event minimum, so prospective accuracy remains unestablished |
| Frozen public snapshot + comments | PASS | Gamma/CLOB capture, stable schema; five selected-market public comments fetched after explicit authorization |
| Citation validation and graph tracing | PASS | Strict supplied-ID/source validation, independent arithmetic checks and nonempty native/WASM paths |
| Integrity and tamper rejection | PASS | Hash, Ed25519 signature and fresh graph export agree; candidate tampering invalidates graph/hash/signature/timestamp checks |
| Independent timestamp | PASS, bounded claim | Hash-only Rekor entries read back and verified against pinned log key (`evidence/signed-live-forecast/` + 13 open Dec 8–9 forecasts in `evidence/dec8-swarm-batch/`, all `before_scheduled_end: true`); all 20 Dec 8 `forecast_sha256` digests also appeared in public GitHub commit `e7f8ad3` / CI `48061363826` at `12:36:24Z` before close; checkpoint signature not claimed |
| Outcome scoring | IMPLEMENTED + tested | Conflicting outcomes rejected; Brier arithmetic checked; `20/20` Dec 8 markets resolved & scored into `run.rl` / `audit.rl` via public Gamma fallback; `run-6bc2883aa988` remains unresolved |
| Checkpoint/recovery | IMPLEMENTED + tested | One active job; atomic caches, persistent51-request cap, idempotent submission recovery, cancellation and resumption tested |
| Reproduce the main result from a fresh clone | PASS | `python -m cascade.cli demo`: 20/20 signatures match their graphs, 734 direct and 1,544 total source links, checked in CI; graphs unchanged |
| MCP for AI agents | PASS | `check_consensus`, `trace_influence`, `scorecard`; called through the official MCP Python client 2.3.0 over stdio |
| Offline replay | PASS | Fresh no-index installation, three labelled synthetic stores, outbound-socket guard, 31 acceptance checks |
| WASM inspector | PASS | Real Relate worker returns native-matching means, multi-hop paths and zero control peer links |
| Live dashboard | PASS | A fresh clone lists the 21 published real predictions and three fictional examples, all with valid proofs; genuine run shown; public timestamp verified; byte mismatch and original restoration verified in browser |
| Public repository + relate topic | PASS | https://github.com/Aya-Jmd/cascade-lab is public with topic relate |
| Public demo | PASS | https://aya-jmd.github.io/cascade-lab/; deployed WASM seed-reach and control-isolation queries verified |
| Devpost entry | OPEN | Draft text available; team details and final submission require user review |

The recorded market run is an integration demonstration with uncalibrated models. Separate model calls share a model family; they do not constitute independent real-world evidence sources. A log timestamp does not establish predictive accuracy or the true time of an underlying event.

User boundaries: read-only public comments for selected Polymarket markets and hash-only Rekor publication were explicitly authorized. No social posting, messages, trades, payments, account upgrades or GPU jobs were performed. GitHub publication was explicitly authorized on 4 December. Credentials remain only in server memory; offline refresh access is not requested.