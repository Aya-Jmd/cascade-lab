# Cascade Lab

**Stress-test a prediction-market forecast. Trace the evidence behind the crowd.**

[Browser demo](https://aya-jmd.github.io/cascade-lab/) · [Dec 8 20-Market SWARM Batch](docs/PREDICTIONS_DEC8.md) · [Validation evidence](docs/VALIDATION.md) · [Build gates](docs/GATES.md) · [Demo script](docs/DEMO.md)

**Real-market SWARM cluster & SandBase integration:** Cascade Lab supports both **Antinuous** (OAuth MCP) and **SandBase** (`SANDBASE_API_KEY` or `.secrets/sandbase-api-key.txt` for Polymarket metadata, real X/Twitter trends via `twitter/web/search-timeline`, web/newsletter search via `tavily/search` and `exa/search`, zero-quota News/Newsletter RSS capture, and OpenAI-compatible multi-vendor LLM rosters across `deepseek/deepseek-v4.1-flash:free` or heterogeneous frontier models). Each run assigns 10 distinct cognitive reasoning lenses and staggered sampling temperatures (`0.25–0.70`) through a 4-phase SWARM discussion loop (`Control -> Brainstorm -> Adversarial Debate -> Re-Brainstorm -> SWARM Arbiter Judge`), seals `run.rl` and `audit.rl` Relate cartridges, and renders an interactive **Prediction logic** graph explorer. See the [real-predictions guide](docs/REAL_PREDICTIONS.md) and [Dec 8 live batch report](docs/PREDICTIONS_DEC8.md).

Cascade Lab asks a practical question: **does a group agree because it has stronger evidence, or because its members repeat one another?** It freezes a public Polymarket snapshot, runs ten matched persona slots through Antinuous, and compares a no-peer control with three networked rounds. Relate stores the decisions, evidence and validated citation paths in portable `.rl` graph cartridges.

The dashboard shows forecast conviction, disagreement, flips, shared evidence and the exact paths behind each result. Prediction exports are signed; an optional hash-only public timestamp lets someone verify when a digest was logged. This is an experimental research platform: prospective predictive accuracy and model–persona calibration remain unproven. It does not place bets or connect a wallet.

## Try the browser demo

The [account-free demo](https://aya-jmd.github.io/cascade-lab/) runs **real Relate WebAssembly in your browser**. No API key or Python service is needed.

1. Select **viral fake-out**, **durable consensus** or **polarised stalemate**.
2. Explore **Agreement map**: who shares a forecast, and how many similar pairs share seed evidence?
3. Click **Who changed their mind most?**, then follow its rationale and cited peers in **Information flow**.
4. Replay the three rounds, select a seed to follow its readers, and compare the no-peer control.
5. Run the Cypher recipes below the visual graph to inspect the scorecard and highlight returned IDs.

These three scenarios are explicitly synthetic. They demonstrate working graph computation and reproducibility, not real forecast performance. The browser rebuilds exported graph projections; it does not parse the native `.rl` binary.

The [visual graph guide](docs/GRAPH_EXPLORER.md) explains the perspectives, node inspection, search, replay, zoom and SVG export. Solid arrows show recorded citation flow. Dashed links show calculated forecast similarity; they are never presented as conversations or saved as evidence. This custom Relate explorer takes inspiration from Neo4j Bloom's interaction style.

## Pipeline

```mermaid
flowchart TD
    A[Selected Polymarket market] --> B[Freeze metadata, price, book and history]
    B --> C[Optional selected-market public comments]
    C --> D[Canonical snapshot + SHA-256]
    D --> E[10 no-peer control requests]
    D --> F[10 networked round-1 requests]
    F --> G[10 round-2 requests: round-1 peers only]
    G --> H[10 round-3 requests: round-2 peers only]
    H --> I[Separate judge request]
    E --> J[Validate identities, numbers, sources and citations]
    F --> J
    G --> J
    H --> J
    I --> J
    J --> K[Persistent Relate cartridge]
    K --> L[Cypher scorecards, shared evidence and influence paths]
    K --> M[Canonical prediction export + Ed25519 proof]
    M --> N[Optional approved hash-only Rekor timestamp]
    K --> O[Confirmed resolution: Brier scoring and evaluation]
```

The control and networked cohorts use the same ten persona briefs and frozen market context. They are separately scheduled model requests, not independent real-world evidence sources. Control and round 1 receive no peer reasons. Later rounds receive only the preceding round's ten decisions. Source content is untrusted input; a citation records reported influence, not causation.

A normal experiment uses **40 persona requests plus one judge**. The native adapter runs at most four requests concurrently, validates every response, retries a persona at most once for validation failures, and caps one job at 51 calls across restarts and resumption. Completed results and the frozen snapshot are checkpointed locally. Only one experiment runs per server. The native adapter supports cancellation, durable request limits and idempotent recovery from ambiguous submissions.

## Stack and Relate architecture

| Layer | Implementation | Purpose |
|---|---|---|
| Market & intelligence capture | SandBase Polymarket + X (`twitter/web/search-timeline`) + Tavily/Exa + public News/Newsletter RSS + CLOB APIs | Freeze rules, order book depth, 24h price history, social trends, newsletters/news, and optional comments |
| Orchestration | Python 3.11+, SandBase `/v1/chat/completions` (`model_roster`) **or** Antinuous MCP | Multi-vendor SWARM personas (`Control -> Brainstorm -> Debate -> Re-Brainstorm -> Judge`), staggered temperatures, bounded concurrency, caching |
| Graph database | `relate-db` 1.5.0 | Persistent `.rl` stores, Cypher aggregation and multi-hop traversal |
| Native transports | Neo4j Python driver + Relate HTTP/MCP | Tested Bolt writes and HTTP/MCP reads against one server-owned store |
| Application server | Python standard-library HTTP server | Loopback API, OAuth callback, local jobs and bundled assets |
| Interface | React 19, Vite 7, Lucide | Interactive graph, scorecards, evidence audit, verification and connections |
| Browser database | `@relate/relate-wasm` 1.5.0 in a Web Worker | Account-free Cypher sandbox with a five-second query limit |
| Integrity | SHA-256, Ed25519, Cryptography | Canonical integer-ppm prediction exports and tamper detection |
| Public timestamp | Sigstore Rekor hashedrekord | Digest/signature/public-key publication; pinned-key receipt verification |
| Verification | pytest, offline socket guard, GitHub Actions | Backend, integrity, replay and frontend-build checks |

Relate is the computation layer, not a passive event log. Cohort means, threshold flips, incoming citation counts, Brier scores, lexical retrieval and influence traversals are queried from the graph itself.

```mermaid
graph LR
    Persona -->|DECIDED| Decision
    Decision -->|IN_ROUND| Round
    Decision -->|ABOUT| Market
    Decision -->|INFLUENCED_BY| EarlierDecision[Earlier decision]
    Decision -->|SEEDED_BY| SocialPost[Seed evidence]
    Decision -->|CITES| Source
    Judge -->|WEIGHED| Decision
    Market -->|RESOLVED_AS| Outcome
```

The default uses embedded Relate behind one loopback-only application API. A mandatory external database server is unnecessary for replay. Optional native transport support was verified separately. Retrieval uses disclosed **64-dimensional lexical hash vectors**, not semantic model embeddings. Citation centrality is an incoming-edge count, not PageRank.

## Launch locally

Clone the repository first:

```bash
git clone https://github.com/Aya-Jmd/cascade-lab.git
cd cascade-lab
```

Requirements: **Python 3.11+**. The compiled dashboard and WASM assets are committed. Node.js is needed only to modify or rebuild the frontend.

### Windows PowerShell

One-command replay setup:

```powershell
.\start.ps1 -Replay
```

If PowerShell does not permit scripts, use the equivalent explicit commands:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m cascade.cli web --replay
```

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m cascade.cli web --replay
```

Open **http://127.0.0.1:5173/**. Installation requires package-network access; installed replay does not. To use another port, append `--port 5174`, or use `./start.ps1 -Replay -Port 5174` on Windows. Stop the server with Ctrl+C.

## Use the full dashboard

1. **Market analysis:** choose a replay. Compare market reference, control, final swarm and herding lift. Use the type and round filters to inspect the network.
2. **Inspect a decision:** click a node to read its rationale and actual recorded model. Click seed evidence to inspect the captured text and source link.
3. **Ask the graph:** try `Which sentiment personas flipped in round 2?`. Type, round and flip terms become explicit graph constraints; the returned path IDs are highlighted. This is a bounded graph query interface, not unrestricted natural-language reasoning.
4. **Shared evidence footprint:** inspect seed reach, inherited-only paths and overlapping final-decision pairs. Multiple routes to the same seed count once. Missing seed paths mean no recorded seed path, not an absence of all evidence or market context.
5. **Forecast evaluation:** follow the [prospective evaluation guide](docs/EVALUATION.md) to register a plan, timestamp forecasts and compare resolved outcomes with market/control baselines. Missing timing evidence remains visible.
6. **Verify predictions:** verify the original, test a tampered byte, restore the original, or upload a candidate export. Download the cartridge and proof files for independent inspection.
7. **Run library / Browser Cypher lab:** switch experiments or execute Cypher in the isolated WASM engine.

### Start a live experiment (SandBase or Antinuous)

Start without `--replay`:

```powershell
# Windows
.venv\Scripts\python -m cascade.cli web
```

```bash
# macOS / Linux
.venv/bin/python -m cascade.cli web
```

#### Option A: SandBase (`SANDBASE_API_KEY`, no Antinuous account required)

Set `SANDBASE_API_KEY` in your environment (or enter it in **Connections → SandBase** / place it in ignored `.secrets/sandbase-api-key.txt`):

1. Open **Connections → SandBase** and verify the key, daily data cap (`free_calls`), and persona/judge models (defaults to free `deepseek/deepseek-v4.1-flash:free`). Click **Fetch live SandBase model catalog** to inspect or compare other models (`deepseek/deepseek-v4-pro`, `moonshotai/kimi-k3.1-pro`, `anthropic/claude-sonnet-5.5`, `openai/gpt-6.2-sol`, `google/gemini-4-hydrogen`).
2. Choose **New stress test** (or **Prévisions réelles** for a 15–20 bet rolling window batch), select **SandBase**, and toggle **Include real X/Twitter chatter** (`twitter/web/search-timeline`) to populate `SocialPost` seeds.
3. To compare models on the exact same frozen Polymarket + X snapshot, pick an existing run under **Reuse frozen snapshot** (or pass the frozen `snapshot.json` to `cascade.cli run`).

#### Option B: Antinuous (OAuth PKCE)

1. Open **Connections → Connect Antinuous**, then complete the official sign-in. OAuth uses authorization-code + PKCE and requests `openid` only. Tokens stay in server memory; no offline access or refresh grant is requested.
2. Verify the connection and validate the native adapter. The exercised persona model is `deepseek-v4.1-flash-1017`; judge `auto` resolved to `kimi-k3.1` in the recorded experiment. Provider availability may change. Runtime model metadata is recorded separately from the requested alias.
3. Choose **New stress test**. Enter a Polymarket market URL or slug, optionally enter a rumour, and choose whether to read that selected market's public comments.
4. Acknowledge the experimental model assignments and run. Monitor the 40 persona decisions and separate judge. Provider allowance applies; the app does not buy credits or upgrade a plan.
5. If sign-in expires, renew it in Connections and resume the saved run. Completed valid persona results are reused; credentials are never checkpointed. Restarting the server also requires a fresh connection/configuration.

Prompts include a computed time horizon and captured history/order-book summaries. Future history points are excluded. The judge receives the original frozen market context alongside persona decisions. These changes need prospective evaluation before any accuracy claim.

The native connector uses the discovered `start_run`, `wait_run_events`, `read_thread` and `stop_run` protocol. Only completed assistant output matching the run reference is accepted. Invalid JSON, identities, rounds, probabilities, citations and source URLs are rejected. Prompt echoes are never treated as decisions.

## Data, exports and scoring

```text
cascade/                      backend, graph adapter, proofs and bundled web app
ui/                           React dashboard and WASM worker source
queries/                      inspectable Cypher recipes
artifacts/<scenario>/         three labelled synthetic experiments
  run.rl                      persistent Relate cartridge
  snapshot.json               fictional market/seed evidence
  decisions.json              synthetic validated decision rows
  predictions.json            canonical JSON, integer ppm probabilities
  proof.json                  SHA-256 + Ed25519 signature and public key
  browser-graph.json          projection used by the WASM demo
evidence/antinuous-g1/         genuine provider protocol + transport probe
evidence/signed-live-forecast/ real forecast/proof/timestamp, without raw comments
evidence/dec8-swarm-batch/     20 sanitized Dec 8-9 SWARM proof bundles (+ 13 Rekor receipts)
data/                         ignored live snapshots, progress and raw results
docs/                         static demo, validation and submission materials
.github/workflows/            automated checks
```

Run CLI commands using the virtual-environment Python. On macOS/Linux substitute `.venv/bin/python` for `.venv\Scripts\python`:

```powershell
.venv\Scripts\python -m cascade.cli verify evidence/signed-live-forecast
.venv\Scripts\python -m cascade.cli snapshot <market-slug> --provider sandbase --x --news --out data/snapshot.json
.venv\Scripts\python -m cascade.cli run <market-slug-or-snapshot.json> --provider sandbase --x --news --model-roster data/swarm-roster.json --out data/runs/my-run
.venv\Scripts\python -m cascade.cli predictions-prepare --rolling16 --limit 20 --provider sandbase --x --news --model-roster data/swarm-roster.json
.venv\Scripts\python -m cascade.cli predictions-run <batch-id> --local-only --confirm-allowance
.venv\Scripts\python -m cascade.cli predictions-check <batch-id> --source auto
.venv\Scripts\python -m cascade.cli resolve data/runs/<run-id>
.venv\Scripts\python -m cascade.cli calibrate data/runs/<resolved-run-1> data/runs/<resolved-run-2> data/runs/<resolved-run-3> --out personas.lock.json
```

Optional capture failures are recorded. Outcome ordering is normalized for Yes/No and Up/Down. Resolution requires a closed market, exact one-hot prices and no proposed/disputed singular status. Scoring checks integrity first and writes `(p_yes-y)^2` to Relate. Synthetic, unresolved, duplicate-market and failed-integrity runs cannot establish calibration. Three eligible timestamped markets permit only a **provisional smoke-test lock**, not a reliable skill claim. No such prospective resolved set is available yet.

Hash-only publication is a separate explicit action:

```powershell
.venv\Scripts\python -m cascade.cli timestamp data/runs/<run-id> --publish-hash
```

Normal replay, analysis and verification publish nothing. Live raw comments, account data, credentials and runtime caches are excluded from this repository. Social posting and trading are not implemented.

## What has actually been verified

- **Genuine protocol probe:** ten Antinuous rows on fictional input passed validation, Bolt write, HTTP/MCP read and persistent reopening. This was one batch probe, not ten independent persona requests.
- **Full live integration:** 40 distinct persona run references, verified runtime DeepSeek IDs and one Kimi judge; 74 graph nodes and 143 seed/peer citation links. A sanitized report is in [docs/live-run-validation.json](docs/live-run-validation.json). The full raw live cartridge stays local.
- **Public integrity proof:** the [Rekor record](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a94209d7bda764064b2cd3e3714d64fc2706138e0ef8883c43daf8a422a870f91) logged digest `0e5abb289fde1463438aeaf64c900458416f1c05e7e4cdf565dbb5ade5d700d1` at **2026-12-04 07:13:48 UTC**. Verification checks the pinned-key signed timestamp, artifact signature, digest and inclusion hashes. Checkpoint signature and author identity are not established. Timestamp-before-scheduled-end is not forecast skill.
- **Dec 8 20-Market Multi-Source SWARM Batch (`PREDICTIONS_DEC8`):** Completed all **20 open binary contracts** ending between `2026-12-08 16:00` and `2026-12-09 16:00` Paris across sports, crypto, social activity, macro central banking, and weather using a 7-vendor heterogeneous `model_roster`, staggered temperatures (`0.25–0.70`), X trends, News/Newsletter RSS, Tavily search, and live CLOB books (`20` Relate `Forecast` nodes in `audit.rl`, `20` signed `run.rl` cartridges + SVG citation graphs). Sanitized proof bundles for all 20 contracts are published in [evidence/dec8-swarm-batch/](evidence/dec8-swarm-batch/README.md) (matching pre-close GitHub commit `e7f8ad3` at `2026-12-08T12:36:24Z`, plus **13** independent Sigstore Rekor receipts with `before_scheduled_end=true` for contracts #8–#20). As of `2026-12-08T18:11:25Z`, `2/20` Bitcoin contracts settled (`bitcoin-above-50k-on-december-8-2026` `y=0`, `btc-updown-1d-1796662800` `y=0`; Judge `2/2` correct, `mean_brier=0.0900` vs `mean_market_brier=0.2445`; `18` pending). See [docs/PREDICTIONS_DEC8.md](docs/PREDICTIONS_DEC8.md) and [docs/live-batch-validation.json](docs/live-batch-validation.json). Prospective accuracy gate **G2** stays **OPEN** until full independent-event evaluation settles.
- **Reproducibility:** **141 pytest suite tests + 1 native Relate Bolt/HTTP/MCP transport test (`142` total), 11 JavaScript graph tests, and 31 HTTP/offline acceptance checks passed** after the SWARM upgrade. Details are recorded in [the validation report](docs/VALIDATION.md). Inspection uses enforced read-only Relate connections and preserves cartridge bytes. GitHub Actions checks Linux and Windows; its native transport case is explicitly skipped unless the optional CLI is supplied. [Inspect workflow results](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml).

Herding lift is final swarm minus no-peer control. A flip crosses 0.5 between consecutive rounds. Fragility labels use disclosed heuristics: absolute lift ≥15pp plus type spread >20pp or >60% of flips from sentiment personas; type spread <12pp produces the cross-type-consensus label. These are simulation diagnostics, not identified real-world causal effects or calibrated trade signals.

## Development and checks

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts/acceptance.py
npm ci
npm test
npm run build
.venv\Scripts\python scripts/build_static.py
```

Use Node.js 22 for frontend builds. Exact dependencies are in `requirements-lock.txt` and `package-lock.json`. Set `CASCADE_RELATE_EXE` to the official Relate CLI path to run the optional native transport test; otherwise it is explicitly skipped. Offline acceptance rejects non-loopback outbound Python connections. The static demo output is `docs/index.html`; serve `docs/` over HTTP rather than opening it as `file://`.

For read-only MCP forensics, run `.venv\Scripts\python -m cascade.cli mcp <absolute-run-directory>`: tools are `trace_influence(question)` and `scorecard()`. Arbitrary Cypher is not exposed through this facade.

If the port is occupied, choose another `--port`. If a market URL fails, use its exact market slug, not a multi-market event slug. If a live job reports authentication required, renew the existing sign-in and resume; replay remains available without an account.

## Original work and attribution

Original Python orchestration, React UI, persona briefs and fixtures were built in December 2026 with Codex assistance. The supplied Antinuous plan guided the architecture; no AlphaSwarm source, frontend or personas were copied. Relate (Apache-2.0), React/Vite (MIT), Lucide (ISC), Neo4j driver (Apache-2.0), Cryptography (Apache-2.0/BSD), Antinuous and public Polymarket APIs are disclosed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Bundled browser licenses are included.

The [official hackathon rules](https://relate.devpost.com/rules) require meaningful Relate use, public source with topic `relate`, setup/demo instructions and third-party/AI disclosure. The Devpost draft is [docs/SUBMISSION.md](docs/SUBMISSION.md); no entry has been submitted. Prospective model–persona evaluation remains open.
