# Devpost draft

## Title

Cascade Lab: connected conviction

## One-line pitch

A Relate-native stress test that traces which evidence and peer decisions drive a prediction-market swarm.

## Inspiration

A rising market price can hide a shared assumption. We wanted a way to inspect the evidence chain behind conviction and compare it with a matched group that never sees peer reasons.

## What it does

Cascade Lab freezes a Polymarket snapshot and runs ten persona slots through Antinuous. Ten separate no-peer control requests establish a baseline. Three networked rounds then receive only earlier-round reasons, with explicit IDs they can cite. A separate judge weighs the final round. Relate stores the decisions, models, sources and influence edges in one portable .rl cartridge.

The dashboard compares cohort conviction, groups shifts by persona type and highlights the exact paths returned by graph queries. A shared-evidence audit measures unique seed reach and overlapping final-decision pairs, making repeated evidence visible even when the group agrees. A second Relate engine runs in a browser Web Worker so judges can execute Cypher over three labelled replay scenarios without provider accounts.

Canonical prediction exports are hashed and signed. A real experiment's digest has a verified public Rekor signed timestamp. Only the digest, signature and public key were published to that log.

## How we built it

Original Python orchestration and React UI; embedded Relate1.5.0; a tested Bolt/HTTP/MCP adapter; Relate WASM; Antinuous's authenticated MCP run protocol; Polymarket public Gamma/CLOB data; Ed25519 integrity proofs; and a hash-only Rekor verifier with a pinned log key.

The core graph relationships are DECIDED, IN_ROUND, ABOUT, INFLUENCED_BY, SEEDED_BY, CITES, WEIGHED and RESOLVED_AS. Cohort metrics, citation centrality, scoring and influence paths are queried from Relate itself.

## What is demonstrated

- A genuine ten-row Antinuous protocol test passed Bolt write, HTTP/MCP read and persistent reopening.
- A full live-market experiment completed forty separate persona runs and one judge, with actual runtime model IDs verified from provider metadata.
- Three contrasting synthetic cartridges reproduce graph exploration without accounts.
- Tampering fails signature, hash and graph comparisons; the original restores them.
- A real public hash-only timestamp is independently verified against the pinned Rekor key.
- Ninety-two tests and twenty-five offline acceptance checks pass.

## Limits and next steps

Herding lift is a model-simulation contrast, not an identified real-world causal effect. Lexical hash-vector retrieval is disclosed; no semantic embedding model is claimed. Separately scheduled calls can still share model biases. Model–persona calibration and prospective predictive skill remain unverified. The project has no trading or wallet functionality.

The next step is a prospective, timestamped resolved-market evaluation across multiple model/persona pairs. A preregistered evaluator now checks model/timing eligibility, compares paired Brier losses against the frozen market baseline, groups related events for uncertainty and reports calibration bins. The required prospective resolved evidence set does not yet exist.

## Tools and AI disclosure

Relate, Antinuous, Polymarket public APIs, React, Vite, Lucide, Neo4j Python driver, Cryptography and Sigstore Rekor. Codex assisted implementation, tests and documentation. No AlphaSwarm source or frontend was copied; the older plan supplied conceptual background only. Third-party licenses and original-work attribution are in the repository.

## Final fields to confirm

Repository: https://github.com/Aya-Jmd/cascade-lab. Working demo: https://aya-jmd.github.io/cascade-lab/. Confirm registered team members, eligibility and final Devpost submission. No form has been submitted and no social message has been sent.
