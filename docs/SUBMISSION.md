# Devpost draft

## Title

Cascade Lab: consensus or echo?

## One-line pitch

When a group of AIs agrees, is it strong evidence or an echo? Cascade Lab uses Relate to trace every opinion back to its source.

## Inspiration

It is now common to ask several AIs the same question and trust the answer when they agree. But ten matching answers can all rest on one article that spread from AI to AI. The answers alone cannot show that. The relationships between them can.

## What it does

Cascade Lab gives ten AI personas a real Polymarket question and the same sources: news, newsletters, X posts and market data. They answer once alone, then over three rounds in which they read and challenge each other. Every answer records the sources and the earlier answers it relied on, and a separate judge makes the final call.

Relate stores all of this as one graph per prediction. Following the links from a final answer, through the answers it cites, to the original sources shows where a consensus really comes from.

**What we found in 20 real predictions:** the final answers cite a source themselves 734 times. Following citations between AIs reveals 1,544 source-to-answer links, so more than half (52%) of the recorded influence is invisible without the graph. In one prediction, a BBC article stands behind all 10 final answers, and none of them cites it.

All 20 graphs open in the real Neo4j Browser with one click, with no account, server or install: the database runs inside the web page.

## How it uses Relate

- **Mode:** single file. Each prediction is one `run.rl`; `audit.rl` links the batch to its timestamps and results. A prediction is a sealed record, so one file can be signed, shared, verified and replayed on its own.
- **What connects to what:** `Persona -DECIDED-> Decision -INFLUENCED_BY-> Decision -SEEDED_BY-> SocialPost`, plus `CITES`, `IN_ROUND`, `ABOUT`, `WEIGHED` (judge) and `RESOLVED_AS` (result).
- **Multi-hop traversal** finds hidden influence and shared sources.
- **Vector search plus traversal** finds the sources related to a question, then the answers they reached. The vectors are lexical hashes, not a semantic model.
- **WebAssembly** runs the database inside the web page.
- **Neo4j Browser, with no server:** we host the unmodified open-source Neo4j Browser and connect it to the in-page Relate database through a small Bolt server we wrote. Judges can write Cypher, expand nodes and read query plans on every prediction.
- **MCP** gives AI agents two read-only tools over a prediction graph.
- **Bolt and HTTP** are tested against the Relate server with the Neo4j Python driver.

## Who it helps

Anyone deciding how much to trust a multi-agent answer: people building agent systems, analysts and researchers. Instead of "8 of 10 agents agree", they can see whether those eight rest on different evidence or on the same article.

## How we built it

Python orchestration and a React interface, with embedded Relate 1.5.0 and Relate WebAssembly. The 20 predictions of 8 December used models from seven vendors (Anthropic, DeepSeek, Google, Meta, Moonshot, OpenAI, xAI) through SandBase. An earlier prediction used Antinuous.

## Can the predictions be trusted?

Each prediction is hashed and signed, and its hash was public before the bet's scheduled end: 13 in the Sigstore Rekor log, 7 in a GitHub commit. Anyone can check this with one command, and the repository links every bet to its Polymarket page.

## Limits

- Citations are reported by the AIs, and all ten receive the same sources. They show recorded influence and overlap, not proven causation.
- We do not claim forecasting skill. The judge got 17 of 20 right, the same as the market price, and it answered NO every time. Always answering NO would also score 17.
- In the public graphs, the text of X posts and comments is replaced by links to the source.
- The project does not trade or connect to a wallet.

## What's next

Test whether predictions built on independent sources beat those built on one shared source, using a larger set of registered, timestamped predictions.

## Running it, and API keys

The browser demo and the local replay need no key. Live predictions need a SandBase key, entered in **Connections → SandBase** or set as `SANDBASE_API_KEY`. Defaults and model choices are in the README.

## Tools and AI disclosure

Relate, Neo4j Browser 2025.8.0 (GPL-3.0, unmodified), Antinuous, SandBase, Polymarket public APIs, React, Vite, Lucide, Neo4j Python driver, Cryptography and Sigstore Rekor. Codex, Gemini and Claude assisted implementation, tests and documentation. No AlphaSwarm source or frontend was copied; the older plan supplied conceptual background only. Third-party licenses and original-work attribution are in the repository.

## Final fields to confirm

Repository: https://github.com/Aya-Jmd/cascade-lab. Working demo: https://aya-jmd.github.io/cascade-lab/. Confirm registered team members, eligibility and final Devpost submission. No form has been submitted and no social message has been sent.
