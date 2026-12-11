# Cascade Lab

**When a group of AIs agrees, is it strong evidence or an echo? Cascade Lab traces every opinion back to its source.**

[Try it in your browser](https://aya-jmd.github.io/cascade-lab/) · [20 real predictions](#20-real-predictions-20-graphs) · [How it uses Relate](#how-it-uses-relate) · [Setup and run](#setup-and-run) · [Proofs](evidence/dec8-swarm-batch/README.md)

[![Tests on Linux and Windows](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml/badge.svg)](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml)

[![Sources on the left, then three rounds of AI answers, joined by recorded citations](docs/assets/influence-graph.png)](https://aya-jmd.github.io/cascade-lab/?graph=ucl-aek1-gal-2026-12-08-gal)

Built for the [Relate by Neo4j Hackathon](https://relate.devpost.com/), December 2026.

## For judges

**One minute, nothing to install:** [open a real prediction in Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal). The orange node is a BBC article. It stands behind all ten final answers, and none of them cites it.

**Three minutes, from a fresh clone:** no account, API key or database server. You need Python 3.11+.

```bash
git clone https://github.com/Aya-Jmd/cascade-lab.git
cd cascade-lab
python3 -m venv .venv                                 # Windows: python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt   # Windows: .venv\Scripts\python
.venv/bin/python -m cascade.cli demo
```

`demo` opens the 20 real prediction graphs read-only, checks each signature against its graph, and reproduces our main result:

```text
Prediction                                         Signature   Cited  Reached  Hidden
...
Will Galatasaray SK win on 2026-12-08?             valid          42      101     58%
...
Total                                              20/20         734     1544     52%

  Most hidden source: BBC (news-d81b4c328ef4) reaches 10 of 10 final answers; 0 cite it.
  One recorded path: networked-r3-p04 -> networked-r2-p02 -> news-d81b4c328ef4
```

Then run `.venv/bin/python -m cascade.cli web --replay` and open http://127.0.0.1:5173 to explore the same predictions in the dashboard.

| Judging criterion | Where to look |
|---|---|
| Relate and connected context (30) | [What the graph shows that the answers do not](#what-the-graph-shows-that-the-answers-do-not), [How it uses Relate](#how-it-uses-relate) |
| Functionality and completeness (25) | [20 real predictions](#20-real-predictions-20-graphs), the [live demo](https://aya-jmd.github.io/cascade-lab/), [What has been verified](#what-has-actually-been-verified) |
| Usefulness (20) | [Use case](#use-case), [Let an AI agent ask the graph](#let-an-ai-agent-ask-the-graph) |
| Documentation and reproducibility (15) | The commands above, [Setup and run](#setup-and-run), [Where the data lives](#where-the-data-lives) |
| Creativity (10) | A persistent graph that audits whether a group of AIs really agrees, and the real Neo4j Browser running on Relate [inside a web page](docs/neo4j/README.md) |

## Use case

People increasingly ask several AIs the same question and trust the answer when they agree. But ten matching answers can all rest on one article that spread from AI to AI. A list of answers cannot show that. A graph can.

Cascade Lab gives ten AI personas a real [Polymarket](https://polymarket.com) question and the same sources. They answer once alone, then over three rounds in which they read and challenge each other. Every answer records which sources and which earlier answers it relied on. A separate judge makes the final call.

It is for anyone who has to decide how much to trust a multi-agent answer: people building agent systems, analysts and researchers.

### What the graph shows that the answers do not

Across our 20 real predictions, we counted how often a source stands behind a final answer:

| | Source-to-answer links |
|---|---:|
| The final answer cites the source itself | 734 |
| Found by also following citations between AIs | **1,544** |

**More than half (52%) of the recorded influence is invisible unless you follow the relationships.** In the [Galatasaray prediction](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal), a BBC article stands behind all 10 final answers, yet none of them cites it. In all 20 predictions, every pair of final answers traces back to at least one common source.

This is one Cypher query, [hidden_influence.cypher](queries/hidden_influence.cypher):

```cypher
MATCH (d:Decision {group:'networked', round:3})
      -[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
RETURN s.id AS seed, s.author AS author,
       count(DISTINCT d) AS final_AIs_reached,
       count(DISTINCT CASE WHEN origin.id = d.id THEN d.id END) AS cite_it_directly
ORDER BY final_AIs_reached DESC, cite_it_directly
```

Citations are reported by the AIs themselves, and all ten receive the same sources. They show overlap and recorded influence, not proof that one AI caused another's answer.

## 20 real predictions, 20 graphs

Click **Neo4j Browser** to explore a prediction with all of Neo4j Browser's tools: write Cypher, expand nodes, see tables and query plans. It runs on a Relate database inside the page, with no account, server or install. It opens on that prediction's most hidden source; the **★ Favorites** panel has more ready-made queries.

[![A BBC article and the 18 AI answers it reached, in Neo4j Browser](docs/assets/neo4j-browser.png)](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal)

| # | Bet (opens Polymarket) | Our call | Result | View or download the graph |
|---:|---|---|---|---|
| 1 | [Will SS Juve Stabia win on 2026-12-08?](https://polymarket.com/event/itsb-asc-sta-2026-12-08) | NO (21% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=itsb-asc-sta-2026-12-08-sta) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=itsb-asc-sta-2026-12-08-sta) · [.cypher](evidence/dec8-swarm-batch/itsb-asc-sta-2026-12-08-sta/graph.cypher) |
| 2 | [Will the price of Bitcoin be above $50,000 on December 8?](https://polymarket.com/event/bitcoin-above-on-december-8-2026) | NO (6% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=bitcoin-above-50k-on-december-8-2026) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=bitcoin-above-50k-on-december-8-2026) · [.cypher](evidence/dec8-swarm-batch/bitcoin-above-50k-on-december-8-2026/graph.cypher) |
| 3 | [Bitcoin Up or Down on December 8?](https://polymarket.com/event/btc-updown-1d-1796662800) | NO (42% yes) | Down ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=btc-updown-1d-1796662800) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=btc-updown-1d-1796662800) · [.cypher](evidence/dec8-swarm-batch/btc-updown-1d-1796662800/graph.cypher) |
| 4 | [Will Elon Musk post 540-559 tweets from December 1 to December 8, 2026?](https://polymarket.com/event/elon-musk-of-tweets-december-1-december-8-2026) | NO (0.1% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elon-musk-of-tweets-december-1-december-8-2026-540-559) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=elon-musk-of-tweets-december-1-december-8-2026-540-559) · [.cypher](evidence/dec8-swarm-batch/elon-musk-of-tweets-december-1-december-8-2026-540-559/graph.cypher) |
| 5 | [Will Feyenoord Rotterdam win on 2026-12-08?](https://polymarket.com/event/ucl-vf-fey-2026-12-08) | NO (29% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-vf-fey-2026-12-08-fey) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-vf-fey-2026-12-08-fey) · [.cypher](evidence/dec8-swarm-batch/ucl-vf-fey-2026-12-08-fey/graph.cypher) |
| 6 | [Will Sabah FK win on 2026-12-08?](https://polymarket.com/event/ucl-vil-sf-2026-12-08) | NO (4% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-vil-sf-2026-12-08-sf) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-vil-sf-2026-12-08-sf) · [.cypher](evidence/dec8-swarm-batch/ucl-vil-sf-2026-12-08-sf/graph.cypher) |
| 7 | [Will Modena FC 2018 win on 2026-12-08?](https://polymarket.com/event/itsb-sam-mod-2026-12-08) | NO (38% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=itsb-sam-mod-2026-12-08-mod) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=itsb-sam-mod-2026-12-08-mod) · [.cypher](evidence/dec8-swarm-batch/itsb-sam-mod-2026-12-08-mod/graph.cypher) |
| 8 | [Will Norwich City FC win on 2026-12-08?](https://polymarket.com/event/elc-bbr-nor-2026-12-08) | NO (42% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elc-bbr-nor-2026-12-08-nor) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=elc-bbr-nor-2026-12-08-nor) · [.cypher](evidence/dec8-swarm-batch/elc-bbr-nor-2026-12-08-nor/graph.cypher) |
| 9 | [Will Wrexham AFC win on 2026-12-08?](https://polymarket.com/event/elc-wre-cha-2026-12-08) | NO (47% yes) | Yes ❌ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elc-wre-cha-2026-12-08-wre) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=elc-wre-cha-2026-12-08-wre) · [.cypher](evidence/dec8-swarm-batch/elc-wre-cha-2026-12-08-wre/graph.cypher) |
| 10 | [Exact Score: West Ham United FC 0 - 2 Middlesbrough FC?](https://polymarket.com/event/elc-whu-mid-2026-12-08-exact-score) | NO (4% yes) | Yes ❌ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elc-whu-mid-2026-12-08-exact-score-0-2) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=elc-whu-mid-2026-12-08-exact-score-0-2) · [.cypher](evidence/dec8-swarm-batch/elc-whu-mid-2026-12-08-exact-score-0-2/graph.cypher) |
| 11 | [Will Galatasaray SK win on 2026-12-08?](https://polymarket.com/event/ucl-aek1-gal-2026-12-08) | NO (35% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-aek1-gal-2026-12-08-gal) · [.cypher](evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal/graph.cypher) |
| 12 | [Will Paris Saint-Germain FC win on 2026-12-08?](https://polymarket.com/event/ucl-ast-psg-2026-12-08) | NO (45% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-ast-psg-2026-12-08-psg) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-ast-psg-2026-12-08-psg) · [.cypher](evidence/dec8-swarm-batch/ucl-ast-psg-2026-12-08-psg/graph.cypher) |
| 13 | [Will SK Slavia Praha win on 2026-12-08?](https://polymarket.com/event/ucl-bay-slp-2026-12-08) | NO (4% yes) | Yes ❌ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-bay-slp-2026-12-08-slp) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-bay-slp-2026-12-08-slp) · [.cypher](evidence/dec8-swarm-batch/ucl-bay-slp-2026-12-08-slp/graph.cypher) |
| 14 | [Will FC Barcelona vs. Manchester City FC end in a draw?](https://polymarket.com/event/ucl-fcb-mnc-2026-12-08) | NO (21% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-fcb-mnc-2026-12-08-draw) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-fcb-mnc-2026-12-08-draw) · [.cypher](evidence/dec8-swarm-batch/ucl-fcb-mnc-2026-12-08-draw/graph.cypher) |
| 15 | [Will Manchester United FC win on 2026-12-08?](https://polymarket.com/event/ucl-mnu-rbl-2026-12-08) | NO (44% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-mnu-rbl-2026-12-08-mnu) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-mnu-rbl-2026-12-08-mnu) · [.cypher](evidence/dec8-swarm-batch/ucl-mnu-rbl-2026-12-08-mnu/graph.cypher) |
| 16 | [Will SSC Napoli vs. Club Brugge KV end in a draw?](https://polymarket.com/event/ucl-nap-bru-2026-12-08) | NO (23.5% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-nap-bru-2026-12-08-draw) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-nap-bru-2026-12-08-draw) · [.cypher](evidence/dec8-swarm-batch/ucl-nap-bru-2026-12-08-draw/graph.cypher) |
| 17 | [Will Sporting CP win on 2026-12-08?](https://polymarket.com/event/ucl-rom-spo-2026-12-08) | NO (16% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-rom-spo-2026-12-08-spo) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-rom-spo-2026-12-08-spo) · [.cypher](evidence/dec8-swarm-batch/ucl-rom-spo-2026-12-08-spo/graph.cypher) |
| 18 | [Will the Bank of Canada make no change to the target for the overnight rate at the December interest rate announcement?](https://polymarket.com/event/bank-of-canada-decision-in-december-20260908230600011) | NO (4.5% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014) · [.cypher](evidence/dec8-swarm-batch/will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014/graph.cypher) |
| 19 | [Will the lowest temperature in New York City be between 44-45°F on December 9?](https://polymarket.com/event/lowest-temperature-in-nyc-on-december-9-2026) | NO (9% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=lowest-temperature-in-nyc-on-december-9-2026-44-45f) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=lowest-temperature-in-nyc-on-december-9-2026-44-45f) · [.cypher](evidence/dec8-swarm-batch/lowest-temperature-in-nyc-on-december-9-2026-44-45f/graph.cypher) |
| 20 | [Will the lowest temperature in Seoul (Incheon) be 0°C on December 9?](https://polymarket.com/event/lowest-temperature-in-seoul-on-december-9-2026) | NO (12% yes) | No ✅ | [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=lowest-temperature-in-seoul-on-december-9-2026-0c) · [simple view](https://aya-jmd.github.io/cascade-lab/?graph=lowest-temperature-in-seoul-on-december-9-2026-0c) · [.cypher](evidence/dec8-swarm-batch/lowest-temperature-in-seoul-on-december-9-2026-0c/graph.cypher) |

17 of 20 calls were correct. The market price also got 17, and so would always answering NO, which is what the judge did every time. **We claim traceable predictions, not forecasting skill.**

Each prediction's hash was public before its bet's scheduled end: 13 in the Rekor public log and 7 in a GitHub commit. The [evidence table](evidence/dec8-swarm-batch/README.md) gives every timestamp and closing time. An earlier prediction, [Xi Jinping out before 2027?](https://aya-jmd.github.io/cascade-lab/?graph=xi-jinping-out-before-2027), is still open.

## How it uses Relate

- **Mode:** persistent single file. Each prediction is one `run.rl`, and `audit.rl` links a batch of predictions to their results.
- **Why this mode:** in-memory data would disappear when the app stops, and a prediction is a sealed record. One file can be signed, shared, verified and replayed on its own, and a problem in one run cannot touch another.
- **What the graph models:** who decided what, in which round, based on which sources and which earlier answers.

```mermaid
graph LR
    Persona -->|DECIDED| Decision
    Decision -->|IN_ROUND| Round
    Decision -->|ABOUT| Market
    Decision -->|INFLUENCED_BY| EarlierDecision[Earlier decision]
    Decision -->|SEEDED_BY| SocialPost[Source given to the AIs]
    Decision -->|CITES| Source[Cited URL]
    Judge -->|WEIGHED| Decision
    Market -->|RESOLVED_AS| Outcome
```

Relate computes the results; it is not just storage:

| Relate feature | What it does here | Where |
|---|---|---|
| Embedded database (Python) | Stores each prediction and computes scores, opinion changes and influence | [cascade/graph.py](cascade/graph.py) |
| Multi-hop traversal | Follows `INFLUENCED_BY` links from a final answer back to its original sources | [`evidence_audit`](cascade/graph.py) |
| Vector search + graph | Finds sources related to a question, then traces the answers they reached | [`trace`](cascade/graph.py) |
| WebAssembly | Runs the database inside the web page, for both graph views | [ui/src/neo4j/engine-worker.js](ui/src/neo4j/engine-worker.js) |
| Neo4j tools | Connects the real Neo4j Browser to that in-page database, through a small Bolt server we wrote | [How it works](docs/neo4j/README.md) |
| MCP | Lets an AI agent ask whether a consensus is an echo, with three read-only tools | [Let an AI agent ask the graph](#let-an-ai-agent-ask-the-graph) |
| Bolt and HTTP | Tested against the Relate server with the Neo4j Python driver | [tests/test_transports.py](tests/test_transports.py) |

### Where the data lives

| Relate store | Contents |
|---|---|
| `evidence/dec8-swarm-batch/<bet>/run.rl` | 20 real predictions (`graph.cypher` beside each is the Neo4j import script) |
| `evidence/dec8-swarm-batch/audit.rl` | All 20 forecasts, linked to timestamps and results |
| `evidence/signed-live-forecast/run.rl` | The earlier prediction from 4 December |
| `artifacts/<scenario>/run.rl` | Three fictional examples |

The real graphs are public copies: every node and relationship is kept, but the text of X posts and comments is replaced by links. [Details](evidence/dec8-swarm-batch/README.md).

### Query a stored graph yourself

With the [Relate CLI](https://relatedb.ai/docs/get-started/install) installed, run any query file on any `.rl` file, read-only:

```bash
relate query -d evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal/run.rl --read-only < queries/hidden_influence.cypher
```

### Let an AI agent ask the graph

An agent that receives "9 of 10 models say NO" can check what that agreement rests on before trusting it. Each prediction graph can be served as a read-only MCP server with three tools:

| Tool | Answers |
|---|---|
| `check_consensus` | Is this agreement strong evidence or an echo? Returns direct and hidden source links, how many answer pairs share a source, and an example path |
| `trace_influence` | Which answers did the sources about this topic reach? |
| `scorecard` | Did talking to each other move the group away from the AIs that answered alone? |

Install the command, then add it to an MCP client such as Claude Desktop, using full paths:

```bash
.venv/bin/python -m pip install -e .
```

```json
{
  "mcpServers": {
    "cascade-lab": {
      "command": "/full/path/to/cascade-lab/.venv/bin/cascade",
      "args": ["mcp", "/full/path/to/cascade-lab/evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal"]
    }
  }
}
```

On Windows the command is `.venv\\Scripts\\cascade.exe`. For the prediction above, `check_consensus` reports 42 source links cited directly, 101 once the AIs' citations of each other are followed, and that all 45 pairs of final answers share at least one source.

### Open a graph in Neo4j Browser

**Online:** use the **Neo4j Browser** links in the [table above](#20-real-predictions-20-graphs), or [start here](https://aya-jmd.github.io/cascade-lab/browser.html). [How it works](docs/neo4j/README.md).

**From the `.rl` file on your computer:** with the [Relate CLI](https://relatedb.ai/docs/get-started/install) installed, serve any graph read-only:

```bash
relate serve -d :memory: --load evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal/run.rl --bolt 17687 --bolt-identity Neo4j/5.26.0 --auth neo4j:cascade123
```

Open https://browser.neo4j.io, connect to `bolt://127.0.0.1:17687` with user `neo4j` and password `cascade123`, and run:

```cypher
MATCH p=(:Decision)-[:INFLUENCED_BY]->(:Decision) RETURN p
```

### Load a graph into your own Neo4j database

Each prediction also comes as a `.cypher` script, which recreates it in a normal Neo4j database, so you can use your other Neo4j tools on it.

1. Download the **.cypher** file from the [table above](#20-real-predictions-20-graphs) (on its GitHub page, use the download button).
2. Start with an **empty** database, and use one database per prediction: running a script twice, or two scripts together, mixes the graphs.
3. Run the script with `cypher-shell`:

```bash
cypher-shell -a <your-database-address> -u neo4j -p <password> -f graph.cypher
```

All 21 scripts were loaded into Neo4j 5.26 and 2026.10 and gave the same nodes, relationships and hidden-influence results as Relate. The embeddings Relate uses for text search are left out.

## Setup and run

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

Open **http://127.0.0.1:5173/**. The dashboard lists the 21 published real predictions and three fictional examples. Installation requires package-network access; installed replay does not. To use another port, append `--port 5174`, or use `./start.ps1 -Replay -Port 5174` on Windows. Stop the server with Ctrl+C.

## Try the browser demo

The [demo](https://aya-jmd.github.io/cascade-lab/) needs no account, API key or Python.

1. Pick a real prediction from the list, or one of three fictional examples: **viral fake-out**, **durable consensus** or **polarised stalemate**. Real predictions also have an **Open in Neo4j Browser** button.
2. **Information flow** shows sources on the left and the three rounds of answers. Click a source to see who cited it.
3. **Agreement map** shows who shares a forecast, and how many similar pairs share a source.
4. Click **Who changed their mind most?**, replay the rounds, or compare with the group that answered alone.
5. Run the Cypher recipes below the graph, or write your own.

The first visit downloads the database engine (about 3 MB).

The browser rebuilds each graph from an export of its `.rl` file; it does not read the file itself. Solid arrows are recorded citations. Dashed links are calculated similarity, not conversations. See the [visual graph guide](docs/GRAPH_EXPLORER.md).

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

## Stack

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

The default uses embedded Relate behind one loopback-only application API. A mandatory external database server is unnecessary for replay. Optional native transport support was verified separately. Retrieval uses disclosed **64-dimensional lexical hash vectors**, not semantic model embeddings. Citation centrality is an incoming-edge count, not PageRank.

## Use the full dashboard

1. **Market analysis:** choose a prediction in the sidebar. It opens on the Galatasaray prediction. Compare market reference, control, final swarm and herding lift. Use the type and round filters to inspect the network.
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
2. Choose **New stress test** (or **Real predictions** for a 15–20 bet rolling window batch), select **SandBase**, and toggle **Include real X/Twitter chatter** (`twitter/web/search-timeline`) to populate `SocialPost` seeds.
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
evidence/signed-live-forecast/ real forecast, graph, proof and timestamp (no comment text)
evidence/dec8-swarm-batch/     20 real predictions: graphs, proofs, results (+ 13 Rekor receipts)
data/                         ignored live snapshots, progress and raw results
docs/                         static demo, validation and submission materials
docs/devpost/                 images used in the Devpost entry
docs/neo4j/                   official Neo4j Browser release (GPL-3.0), used by the demo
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

Optional capture failures are recorded. Outcome ordering is normalized for Yes/No and Up/Down. Resolution requires a closed market, exact one-hot prices and no proposed/disputed singular status. Scoring checks integrity first and writes `(p_yes-y)^2` to Relate. Synthetic, unresolved, duplicate-market and failed-integrity runs cannot establish calibration. Three eligible timestamped markets permit only a **provisional smoke-test lock**, not a reliable skill claim. 13 of our 20 settled predictions have an independent timestamp, still far below the 30 events our [evaluation protocol](docs/EVALUATION.md) requires.

Hash-only publication is a separate explicit action:

```powershell
.venv\Scripts\python -m cascade.cli timestamp data/runs/<run-id> --publish-hash
```

Normal replay, analysis and verification publish nothing. Live raw comments, account data, credentials and runtime caches are excluded from this repository. Social posting and trading are not implemented.

## What has actually been verified

- **Genuine protocol probe:** ten Antinuous rows on fictional input passed validation, Bolt write, HTTP/MCP read and persistent reopening. This was one batch probe, not ten independent persona requests.
- **Full live integration:** 40 distinct persona run references, verified runtime DeepSeek IDs and one Kimi judge; 74 graph nodes and 143 seed/peer citation links. A sanitized report is in [docs/live-run-validation.json](docs/live-run-validation.json). The [public graph](evidence/signed-live-forecast/run.rl) omits the comment text.
- **Public integrity proof:** the [Rekor record](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a94209d7bda764064b2cd3e3714d64fc2706138e0ef8883c43daf8a422a870f91) logged digest `0e5abb289fde1463438aeaf64c900458416f1c05e7e4cdf565dbb5ade5d700d1` at **2026-12-04 07:13:48 UTC**. Verification checks the pinned-key signed timestamp, artifact signature, digest and inclusion hashes. Checkpoint signature and author identity are not established. Timestamp-before-scheduled-end is not forecast skill.
- **20 real predictions, 8-9 December:** seven AI vendors, ten personas, 40 answers and one judge per bet, with sources from X, news, newsletters and web search. All 20 bets have settled: judge 17/20, market price 17/20. Mean Brier score (lower is better): judge `0.171`, market `0.189`, AIs answering alone `0.174`, AIs after discussion `0.168`. This is 20 partly related bets, too few to show skill, so gate **G2** stays **OPEN**. See the [batch report](docs/PREDICTIONS_DEC8.md).
- **Reproducibility:** **170 Python tests (one needs the optional Relate CLI), 14 JavaScript tests and 31 HTTP/offline acceptance checks passed** on 11 December. Details are recorded in [the validation report](docs/VALIDATION.md). Inspection uses enforced read-only Relate connections and preserves cartridge bytes. GitHub Actions checks Linux and Windows; its native transport case is explicitly skipped unless the optional CLI is supplied. [Inspect workflow results](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml).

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

The [MCP server](#let-an-ai-agent-ask-the-graph) exposes only its three tools, not arbitrary Cypher.

If the port is occupied, choose another `--port`. If a market URL fails, use its exact market slug, not a multi-market event slug. If a live job reports authentication required, renew the existing sign-in and resume; replay remains available without an account.

## Original work and attribution

Original Python orchestration, React UI, persona briefs and fixtures were built in December 2026 with assistance from Codex, Gemini and Claude. The supplied Antinuous plan guided the architecture; no AlphaSwarm source, frontend or personas were copied. Relate (Apache-2.0), React/Vite (MIT), Lucide (ISC), Neo4j driver (Apache-2.0), Cryptography (Apache-2.0/BSD), Antinuous and public Polymarket APIs are disclosed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Bundled browser licenses are included.

The project was started in December 2026, during the hackathon. The text of the Devpost entry is in [docs/SUBMISSION.md](docs/SUBMISSION.md).
