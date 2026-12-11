# Validation evidence

Updated 11 December 2026 (earlier verification retained below) on Windows, Python 3.11.5, Relate 1.5.0, Neo4j driver 6.4.1 and Cryptography 51.0.1. Exact dependencies are recorded by `requirements-lock.txt` and `package-lock.json`.

## December 11 judge path

- **Suites:** 170 Python tests (including the native Bolt/HTTP/MCP test, which needs the optional Relate CLI), 14 JavaScript tests and 31 HTTP/offline acceptance checks passed on Windows.
- **Fresh copy of the repository:** `python -m cascade.cli demo` verified 20/20 signatures against their graphs and returned 734 direct and 1,544 total source-to-answer links. The `.rl` files were unchanged.
- **Dashboard:** the fresh copy listed 24 runs (21 real, 3 fictional). Each one loaded with a valid proof and a matching graph, with no page errors in Microsoft Edge.
- **MCP:** the official MCP Python client 2.3.0 connected to the installed `cascade mcp` command, listed three tools and called `check_consensus`.
- **Relate CLI:** `relate query --read-only` ran `queries/hidden_influence.cypher` on a committed `.rl` file and left its bytes unchanged.
- **Language:** interface, command-line help, errors and guides are now in English. One French sentence remains inside the already signed forecast dossiers, because the re-check compares that sentence with the signed copy.

## December 8 SWARM & SandBase validation

- **Unit, transport, UI, and acceptance suites:** `141` pytest cases (`1` optional native skipped when `CASCADE_RELATE_EXE` unset) + `1` native Bolt/HTTP/MCP transport test (`142` Python tests total), `11` JavaScript graph tests (`npm test`, including end-to-end **Prediction logic** and two-column 16-seed layout checks), and `31` HTTP/offline acceptance checks (`scripts/acceptance.py`). Both `cascade/web/` and the static WASM bundle `docs/index.html` built cleanly.
- **Evaluation, resolution & graph-UI hardening:** `cascade/evaluation.py` now validates and verifies per-persona `model_roster` assignments in addition to single-model protocols; `predictions-check` (`--source auto|gamma|sandbase`) falls back cleanly to public Polymarket Gamma when SandBase's 100/day local data cap is reached; `DiscussionGraph` arranges `>6` seeds in two non-overlapping columns; and `PredictionBatch` refreshes `audit.rl` graph outcomes immediately after outcome checks.
- **Anti-flat multi-source SWARM live validation (`docs/PREDICTIONS_DEC8.md`, `docs/live-batch-validation.json`, `evidence/dec8-swarm-batch/`):** Completed all **20 open binary Polymarket forecasts** in the `2026-12-08 16:00 -> 2026-12-09 16:00` Paris window with X trends, public News/Newsletter RSS, Tavily web search, and live CLOB order books (`book=True` on 20/20). All 20 `run.rl` cartridges, `20` `Forecast` nodes in `audit.rl`, SVG graphs, and Ed25519 signatures verified. Sanitized proof bundles for all 20 contracts and the signed protocol (`evidence/dec8-swarm-batch/`) verify against the pre-close SHA-256 digests committed in `e7f8ad3` (`2026-12-08T12:36:24Z`), and **13 still-open contracts (#8–#20)** also hold verified Sigstore Rekor receipts logged `2026-12-08T18:45:48Z`–`18:46:20Z` (`before_scheduled_end=true`). By `2026-12-10T07:17:44Z`, `predictions-check --source gamma` had verified **`20/20` settled contracts** (judge `17/20`, market price `17/20`; descriptive `mean_brier=0.1711` vs `mean_market_brier=0.1887`; `G2` remains OPEN).
- **Public prediction graphs (10 December):** `scripts/publish_graphs.py` rebuilt the 20 batch graphs, the Dec 4 graph and `audit.rl` as public copies with equal node and relationship counts. All 21 prediction graphs match their signed predictions, contain none of 1,073 checked withheld strings, and opened in the WASM viewer, where the hidden-influence query ran on each.

## December 4 baseline & reproducibility details

The AI discussion explorer adds **9 JavaScript graph tests** (`npm test`) for citation boundaries, agreement thresholds, control isolation, temporal replay, seed-path deduplication, downstream propagation, same-persona probability changes and deterministic layouts across all three fixtures. The same command runs in the Windows/Linux CI workflow.

Browser verification covered agreement and flow views, node rationale/citation drilldown, a 20 pp previous-round change, control isolation, search, round replay, zoom, expansion and seed propagation. The synthetic seed-2 focus revealed 13 nodes: one seed and four readers in each of three rounds. A local WASM edit changed the Narrator's displayed probability from 88% to 77%; switching cartridges restored the sandbox. The graph is therefore read from the running database and refreshed after workbench queries. No browser console errors were observed. A 390-pixel viewport check found equal document and viewport widths (375 CSS pixels), with no horizontal page overflow; the temporary viewport override was reset. The local dashboard also loaded the existing genuine Antinuous run. These checks establish interface behavior, not forecast accuracy.

With CASCADE_RELATE_EXE set to the official signed Windows CLI: **92 tests passed**. This includes graph arithmetic, strict schema/source/citation boundaries, control isolation, round scheduling, provider result parsing, actual-model provenance, distinct persona requests, cached-result reuse, OAuth PKCE/state validation, failed-write atomicity, job recovery, outcome conflicts, and timestamp key/digest/signature verification.

**25 HTTP/offline acceptance checks passed** under an audit hook rejecting non-loopback outbound sockets. They cover the three synthetic replay stores, graph/proof reads, nonempty traces, tampering, origin/session-token rejection, and refusal of all external operations in replay mode. The report is docs/acceptance-target.json.

A fresh source copy and virtual environment installed all pinned dependencies using --no-index and local wheels, then passed the earlier 17-check acceptance suite under the same outbound guard. That report is docs/clean-replay.json. Package installation normally requires network access; installed playback does not.

The native transport test starts one Relate process with an ephemeral credential supplied only through its environment, writes through Bolt, reads through HTTP and MCP, then stops the owned process. The official executable's Authenticode signature was Valid and named Neo4j, Inc.

## Genuine Antinuous gates

The agent-identity claim flow verified the account but its token was rejected by MCP with HTTP401. The standard authorization-code +PKCE flow with **openid only** succeeded. No offline_access or refresh grant is requested. Only the public OAuth client ID is reused locally; tokens remain in memory.

Authenticated discovery established start_run, wait_run_events, read_thread and stop_run schemas. A guessed model alias was rejected before execution; auto was accepted. Its real assistant-event metadata identified deepseek-v4.1-flash-1017.

G1a: ten genuine decision rows on fictional test input passed identity, numeric, source and citation validation. G1: those same rows were written over Bolt, read over HTTP and native MCP, then reopened from evidence/antinuous-g1/probe.rl. The raw provider response and validation/transport reports are cached beside the store. This batch test is not described as ten separate agent runs or a real forecast.

## Complete real-market experiment

The selected market was xi-jinping-out-before-2027. The frozen snapshot included five public comments after the user's explicit read-only permission. Gamma/CLOB captures had no optional fetch failures; a repeated earlier capture returned 108 history points and the same normalized schema keys.

Run run-6bc2883aa988 completed:

- 40 distinct Antinuous persona run refs, ten per cohort/round;
- 40 provider-verified deepseek-v4.1-flash-1017 model IDs;
- one separate judge, requested auto and resolved kimi-k3.1;
- 74 graph nodes and 143 seed/peer citation links;
- a valid Ed25519 signature/hash and a matching fresh Relate export;
- a nonempty native influence query returning 26 highlighted IDs.

The graph means were control0.014 and round-3 swarm0.0126, a contrast of -0.0014 (−0.14 percentage points). This is an uncalibrated demonstration, not a performance result. The full local graph/raw captures remain under ignored data/; the public-facing proof bundle excludes raw live comments and account data.

## Public hash-only timestamp

The user explicitly authorized publishing only the digest, verification signature and public key to Rekor. The record was accepted, read back, and verified at **2026-12-04 07:13:48 UTC** (08:13:48 Paris).

Digest: 0e5abb289fde1463438aeaf64c900458416f1c05e7e4cdf565dbb5ade5d700d1.

Record: https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a94209d7bda764064b2cd3e3714d64fc2706138e0ef8883c43daf8a422a870f91

The verifier checks the artifact ECDSA signature, digest match, signed-entry timestamp against pinned Rekor log ID c0d23d6ad406973f9559f3ba2d1ca01f84147d8ffc5b8445c224f98b9591801d, and inclusion-path hashes. It does not claim checkpoint-signature verification or author-identity verification. The timestamp precedes the scheduled market end; it does not prove forecasting skill or the underlying event's actual time.

The independent proof can be checked without the raw market graph using python -m cascade.cli verify evidence/signed-live-forecast. That mode reports graph_match:null, rather than pretending to have inspected an absent graph.

## Browser

Observed: synthetic scenario switching, real market selection, graph decision details, influence highlighting, original verification, one-byte failure and restored original. The genuine run's Verify page displayed the independent timestamp as Verified and linked its public Rekor record. Tampering invalidated the candidate's graph/hash/signature/timestamp result; restoring the original restored all four.

The Connections UI verified the authenticated MCP tools and configured the native adapter successfully. A 390×844 mobile viewport was inspected earlier and restored. The graph has its own horizontal scroll.

The browser-only Relate worker returned ten control and thirty networked decisions; its cohort means matched native Relate. A seed query returned fifteen rows with corresponding highlights, and the control peer-link query returned0.

## Remaining evidence limits

G2 remains open: no prospective resolved-market evaluation set or reliable model–persona ranking has been established. Synthetic Brier tables test arithmetic only. No profitable-trading claim, social communication, trade, payment, subscription upgrade, GPU job or Devpost submission has been made. The public repository is https://github.com/Aya-Jmd/cascade-lab with topic relate. The working account-free demo at https://aya-jmd.github.io/cascade-lab/ was verified in the browser: real WASM returned seed reach4/3/3 and control peer links0. GitHub Pages reports built. Initial Linux and Windows CI jobs passed (36 tests passed and one optional native test skipped on each); subsequent results are available in Actions.
The shared evidence audit was added with four independent graph checks: all three cartridges match a separate edge walk, and an isolated missing/inherited-path case passes. The HTTP suite checks audit fields on all three replays. It reports unique decision/seed reach and shared-seed pairs, never independent-source counts.

Relate embedded read_only=True is now used for HTTP analysis/trace/verify, MCP inspection, calibration reads, CLI verification and browser-projection export. Two additional tests confirm byte preservation, actual engine-level write refusal and no creation of a missing store. HTTP/MCP acceptance checks the exact cartridge bytes before and after inspection. The native CLI query command remains a trusted local editor; resolution/persistence retain their intentional writes.

## Expanded engineering and evaluation

The prospective evaluation engine seals a protocol before data collection, requires its verified public timestamp, binds market-price baselines to signed snapshot hashes, and excludes missing/late timing evidence and changed runtime models before scoring. It reports event-group paired bootstrap intervals, fixed reliability bins, explicit exclusions and a predeclared market blend. Captured primary-source timing evidence still needs honest operator review. No new resolved accuracy result is claimed.

Request controls use atomic checkpoints and a persistent51-call lifetime ledger per native job. Cached valid answers do not consume another generation. Ambiguous submissions reuse their saved idempotency key, and known submitted runs can be reattached. Cancellation targets owned runs. Damaged cache records do not refund request slots, and invalid ledgers fail closed. Tests cover these cases and JSON/report corruption, database-open/close failures, hidden staging directories and missing timing evidence.

Prompts now provide deterministic days remaining, valid historical-price summaries and captured order-book summaries. History after the frozen snapshot time is excluded. The judge receives the original market/time context. These are input and reliability improvements, not measured forecast-accuracy gains. The former calibration path now excludes unverified timing before aggregating any rankings.

The Forecast evaluation page and its honest empty state were inspected in the browser. The simple eight-slide project explanation was saved separately in Spaces and every slide was rendered/inspected; it contains editable high-level diagrams and source notes.
