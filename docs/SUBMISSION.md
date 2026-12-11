# Devpost entry

The text of our entry, in the order of the Devpost form. Images are in [docs/devpost/](devpost/).

## Project name

Cascade Lab: consensus or echo?

## Elevator pitch

Ask ten AIs for a prediction, see what it really rests on, then decide. Each AI names about 4 sources; our Relate graph shows about 8 behind its answer.

## About the project

### Inspiration

It is now common to ask several AIs the same question and trust the answer when they agree. But ten matching answers can all rest on one article that spread from AI to AI. The answers alone cannot show that. The relationships between them can.

### What it does

Cascade Lab gives ten AI personas a real Polymarket question and the same sources: news, newsletters, X posts and market data. They answer once alone, then over three rounds in which they read and challenge each other. Every answer records the sources and the earlier answers it relied on, and a separate judge makes the final call.

Relate stores all of this as one graph per prediction. Following the links from a final answer, through the answers it cites, to the original sources shows where a consensus really comes from.

**What we found in 20 real predictions:**

- The final answers cite a source themselves 734 times. Following citations between AIs reveals 1,544 source-to-answer links, so **more than half (52%) of the recorded influence is invisible without the graph**.
- Put simply, an average final answer names about 4 sources but rests on about 8. The others reached it through answers given by other AIs.
- In one prediction, a BBC page about the match stands behind all 10 final answers, and none of them cites it.
- In all 20, every pair of final answers traces back to at least one common source. None of these agreements rests on fully separate evidence.

**Try it in one minute:** [open that BBC example in the real Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal). There is no account, server or install: the Relate database runs inside the web page. All 20 predictions open the same way.

### From prediction to decision

A prediction matters when someone acts on it. Before they do, Cascade Lab gives them three facts. A real example, "Will Bitcoin go up on 8 December?":

1. **Predict:** the judge of our ten AIs gave a 42% chance of "up".
2. **Compare:** Polymarket said 69.5%, so the AIs disagreed with the market.
3. **Check for an echo:** all ten AIs shared sources, and 52% of the source links were hidden.

The person then decides: act, wait, or look for separate evidence first. Bitcoin went down, so the AIs were right. The only other time they and the market picked opposite sides, on a Wrexham match, the market was right. So the tool informs a decision and never makes it. It does not place bets, and it is not financial advice.

### Who it helps

Anyone deciding how much to trust a multi-agent answer: people building agent systems, analysts and researchers. Instead of "9 of 10 agents agree", they can see whether those nine rest on different evidence or on the same article.

Agents can ask too. Each graph can be served over MCP, where the `check_consensus` tool tells an agent how much of an agreement is hidden shared sourcing before it acts on it.

### How it uses Relate

- **Mode:** persistent single file. Each prediction is one `run.rl`, and `audit.rl` links the batch to its timestamps and results.
- **Why this mode:** a prediction is a sealed record. One file can be signed, shared, verified and replayed on its own, and judges can open the same files we did.
- **What connects to what:** `Persona -DECIDED-> Decision -INFLUENCED_BY-> Decision -SEEDED_BY-> SocialPost`, plus `CITES`, `IN_ROUND`, `ABOUT`, `WEIGHED` (judge) and `RESOLVED_AS` (result).
- **Multi-hop traversal** finds hidden influence and shared sources. This is the core of the project: a list of answers cannot give the same result.
- **Vector search plus traversal** finds the sources related to a question, then the answers they reached. The vectors are lexical hashes, not a semantic model.
- **WebAssembly** runs the database inside the web page.
- **Neo4j Browser, with no server:** we host the unmodified open-source Neo4j Browser and connect it to the in-page Relate database through a small Bolt server we wrote. Anyone can write Cypher, expand nodes and read query plans on every prediction.
- **MCP** gives AI agents three read-only tools over a prediction graph.
- **Bolt and HTTP** are tested against the Relate server with the Neo4j Python driver.
- **Export to Neo4j:** every prediction also comes as a Cypher script, tested on Neo4j 5.26 and 2026.10.

### How we built it

Python orchestration and a React interface, with embedded Relate 1.5.0 and Relate WebAssembly. Each prediction takes 41 AI calls: ten control answers, three rounds of ten, and one judge. The 20 predictions of 8 December used models from seven vendors (Anthropic, DeepSeek, Google, Meta, Moonshot, OpenAI, xAI) through SandBase. An earlier prediction used Antinuous.

An answer can only cite a source or an earlier answer it was actually given. Anything else is rejected before it reaches the graph, so every relationship points to something real.

### Challenges we ran into

- **Neo4j Browser expects a server.** We wanted people to explore the graphs with no install, so we wrote a small Bolt server that runs in a web worker and translates between Neo4j Browser and Relate.
- **Ten copies of one model are not ten opinions.** In an early test, all ten AIs gave exactly the same probability. Using models from seven vendors, different temperatures and more sources spread their answers over 15 percentage points on the same question.
- **Publishing evidence without republishing other people's words.** The public graphs keep every node and relationship, but replace the text of X posts and comments with links.
- **Proving a prediction came first.** Each one is hashed and signed, and its hash was public before the bet's scheduled end: 13 in the Sigstore Rekor log, 7 in a GitHub commit.

### Accomplishments that we're proud of

- The main result can be reproduced from a fresh clone in one command, with no key and no network: `python -m cascade.cli demo`.
- The real Neo4j Browser works on a Relate database inside a static web page.
- All 20 predictions can be checked: every graph matches its signature, and every bet links to its public result.

### What we learned

- Agreement is not a count. What matters is which sources stand behind it, and that is a question about relationships.
- Discussion moves influence out of sight. An average final answer cites about four sources itself, but rests on about eight once its citations of other AIs are followed.
- We do not claim forecasting skill. The judge got 17 of 20 right, the same as the market price, and it answered NO every time. Always answering NO would also score 17.

**Limits:** citations are reported by the AIs, and all ten receive the same sources. They show recorded influence and overlap, not proven causation. The project does not trade or connect to a wallet.

### What's next for Cascade Lab

- Test whether predictions built on independent sources beat those built on one shared source, with a larger set of registered, timestamped predictions.
- Let other agent frameworks write their answers and citations to the same graph, so any multi-agent answer can be checked for an echo.

## Built with

relate, cypher, neo4j, python, react, javascript, webassembly, mcp, bolt, vite, sandbase, antinuous, polymarket, sigstore, github-actions

## Try it out

- Live demo: https://aya-jmd.github.io/cascade-lab/
- A real prediction in Neo4j Browser: https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal
- Source code: https://github.com/Aya-Jmd/cascade-lab

## Short answers for other form questions

**How are you using Relate, and why?** Each prediction is a persistent single-file Relate database that records which sources and which earlier answers every AI relied on. We chose one file per prediction so it can be signed, shared and opened by anyone. Multi-hop Cypher then shows which sources really stand behind a consensus, including those the final answers never cite.

**Where is the persistent store?** 20 real predictions in `evidence/dec8-swarm-batch/<bet>/run.rl`, the batch graph in `evidence/dec8-swarm-batch/audit.rl`, and one earlier prediction in `evidence/signed-live-forecast/run.rl`.

**How can judges test it?** Online: open the Neo4j Browser link above. Locally, with Python 3.11+: clone the repository, install `requirements.txt` in a virtual environment, run `python -m cascade.cli demo`, then `python -m cascade.cli web --replay`. No account or key is needed. New live predictions need a SandBase key.

**When was the project started?** 4 December 2026, during the hackathon.

**Which AI tools and third-party components were used?** Codex, Gemini and Claude assisted implementation, tests and documentation. An older plan gave conceptual background only; no AlphaSwarm code or frontend was copied. Components: Relate, Neo4j Browser 2025.8.0 (GPL-3.0, unmodified), Antinuous, SandBase, Polymarket public APIs, React, Vite, Lucide, the Neo4j Python driver, Cryptography and Sigstore Rekor. Licences are in `THIRD_PARTY_NOTICES.md`.

**Feedback on Relate:** What worked well: one file we could commit, sign and reopen; the same Cypher running in Python, the CLI and the browser; and `relate serve`, which let standard Neo4j tools connect. What was harder: `relate push` failed for us on Neo4j 5.26 (HTTP 415) and on Neo4j 2026.10 Community because of vector properties, so we generated Cypher import scripts instead.
