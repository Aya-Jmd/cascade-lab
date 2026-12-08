# Devpost draft

## Title

Cascade Lab: connected conviction

## One-line pitch

A Relate-native stress test that traces which evidence and peer decisions drive a prediction-market swarm.

## Inspiration

A rising market price can hide a shared assumption. We wanted a way to inspect the evidence chain behind conviction and compare it with a matched group that never sees peer reasons.

## What it does

Cascade Lab freezes a Polymarket snapshot (directly via Gamma/CLOB or via SandBase) with optional real X/Twitter search posts (`twitter/web/search-timeline`) and public Polymarket comments, then runs ten persona slots through Antinuous or SandBase's OpenAI-compatible LLM gateway (including free `deepseek/deepseek-v4.1-flash:free` or selectable frontier models for side-by-side comparison on the same frozen snapshot). Ten separate no-peer control requests establish a baseline. Three networked rounds then receive only earlier-round reasons, with explicit IDs they can cite. A separate judge weighs the final round. Relate stores the decisions, models, sources and influence edges in one portable `.rl` cartridge, and batch evaluations maintain an `audit.rl` ledger across markets.

The dashboard compares cohort conviction, groups shifts by persona type, renders the full end-to-end **Prediction logic** Relate graph (`Market + X/Comment Seeds -> Control / Rounds 1-3 -> Judge WEIGHED -> Outcome`) alongside Agreement map and Information flow, and highlights exact paths returned by graph queries. A shared-evidence audit measures unique seed reach and overlapping final-decision pairs, making repeated evidence visible even when the group agrees. A second Relate engine runs in a browser Web Worker so judges can execute Cypher over three labelled replay scenarios (or local cartridges when served locally) without Antinuous accounts.

Canonical prediction exports are hashed and signed. A real experiment's digest has a verified public Rekor signed timestamp. Only the digest, signature and public key were published to that log.

## How we built it

Original Python orchestration and React UI; embedded Relate 1.5.0; a tested Bolt/HTTP/MCP adapter; Relate WASM; Antinuous's authenticated MCP run protocol; SandBase Polymarket + X/Twitter (`twitter/web/search-timeline`) + `/v1/chat/completions` provider (`SANDBASE_API_KEY`); Polymarket public Gamma/CLOB data; Ed25519 integrity proofs; and a hash-only Rekor verifier with a pinned log key.

The core graph relationships are DECIDED, IN_ROUND, ABOUT, INFLUENCED_BY, SEEDED_BY, CITES, WEIGHED and RESOLVED_AS. Cohort metrics, citation centrality, scoring and influence paths are queried from Relate itself.

## What is demonstrated

- A genuine ten-row Antinuous protocol test passed Bolt write, HTTP/MCP read and persistent reopening.
- A full Dec 4 live experiment completed forty separate persona runs and one judge (`run-6bc2883aa988`), and a Dec 8 multi-vendor SWARM batch completed all 20 open binary contracts (`audit.rl` + `docs/PREDICTIONS_DEC8.md`) combining X/Twitter trends, public News/Newsletter RSS, Tavily search, and live CLOB books across 7 distinct AI labs (`DeepSeek`, `Anthropic`, `Google`, `OpenAI`, `xAI`, `Moonshot`, `Meta`).
- Three contrasting synthetic cartridges reproduce graph exploration without accounts.
- Tampering fails signature, hash and graph comparisons; the original restores them.
- A real Dec 4 experiment's digest has a verified public Rekor signed timestamp (`evidence/signed-live-forecast/`), and all 20 Dec 8–9 SWARM forecasts have sanitized verifiable proof bundles published under `evidence/dec8-swarm-batch/` (matching pre-close GitHub commit `e7f8ad3` at `12:36:24Z`, plus 13 independent `before_scheduled_end=true` Rekor receipts for markets #8–#20).
- `142` Python tests (`141` unit/integration + `1` native Relate transport), `11` JS graph tests, and `31` offline acceptance checks pass.

## Limits and next steps

Herding lift is a model-simulation contrast, not an identified real-world causal effect. Lexical hash-vector retrieval is disclosed; no semantic embedding model is claimed. Separately scheduled calls can still share model biases. Model–persona calibration and prospective predictive skill remain unverified. The project has no trading or wallet functionality.

The next step is a prospective, timestamped resolved-market evaluation across multiple model/persona pairs. A preregistered evaluator now checks model/timing eligibility, compares paired Brier losses against the frozen market baseline, groups related events for uncertainty and reports calibration bins. The required prospective resolved evidence set does not yet exist.

## Tools and AI disclosure

Relate, Antinuous, SandBase, Polymarket public APIs, React, Vite, Lucide, Neo4j Python driver, Cryptography and Sigstore Rekor. Codex and Gemini assisted implementation, tests and documentation. No AlphaSwarm source or frontend was copied; the older plan supplied conceptual background only. Third-party licenses and original-work attribution are in the repository.

## Final fields to confirm

Repository: https://github.com/Aya-Jmd/cascade-lab. Working demo: https://aya-jmd.github.io/cascade-lab/. Confirm registered team members, eligibility and final Devpost submission. No form has been submitted and no social message has been sent.
