[← Main README](../../../README.md) · Guide 2 of 10

# How we use Relate

**Relate stores each prediction, finds the hidden influence, and runs the live demo inside your browser.**

The [previous guide](../hidden-influence/README.md) ended with one query. This one explains the database behind it. [Relate](https://relatedb.ai) is Neo4j's embedded graph database: a library inside the app instead of a server to install.

## Our mode: one lasting file per prediction

| Mode | Would it work for us? |
|---|---|
| In memory | No. The data disappears when the app stops, and a prediction must last. |
| **Persistent single file** | **Yes. Each prediction is one `run.rl` file that can be signed, shared and reopened.** |

Separate files also keep predictions apart: a problem in one cannot touch another. A further file, `audit.rl`, links the 20 forecasts to their public timestamps and results.

Inside each file, the data is stored as things and the links between them.

## What connects to what

<p align="center">
<img src="../../diagrams/relate-model.png" width="900" alt="Persona DECIDED Decision. Judge WEIGHED Decision. Decision IN_ROUND Round, ABOUT Market, INFLUENCED_BY an earlier Decision, SEEDED_BY SocialPost and CITES Source. Market RESOLVED_AS Outcome. INFLUENCED_BY and SEEDED_BY are highlighted as the two links that reveal hidden sources.">
</p>

Two links do most of the work. `SEEDED_BY` joins an answer to a source, and `INFLUENCED_BY` joins it to an earlier answer. Chaining them reveals the hidden sources.

With this model in place, Relate does more than store data.

## What Relate does for us

| Feature | What it does here | Proof |
|---|---|---|
| Embedded database | Stores each prediction and computes scores and changes of opinion | [graph.py](../../../cascade/graph.py) |
| Following links | Goes from a final answer back to its original sources | [hidden_influence.cypher](../../../queries/hidden_influence.cypher) |
| Search, then links | Finds sources about a topic, then the answers they reached | [`trace`](../../../cascade/graph.py) |
| WebAssembly | Runs the database inside the web page, with no server | [Live demo](https://aya-jmd.github.io/cascade-lab/) · [engine-worker.js](../../../ui/src/neo4j/engine-worker.js) |
| Neo4j tools | Lets the real Neo4j Browser talk to that in-page database | [How it works](../../neo4j/README.md) |
| MCP | Lets an AI agent question a prediction | [For AI agents](../ai-agents/README.md) |
| Bolt and HTTP | Standard connections, tested with the Neo4j Python driver | [test_transports.py](../../../tests/test_transports.py) |

The topic search compares words, not meaning: it uses simple 64-number word fingerprints rather than an AI language model.

All of this runs on files you can open yourself.

## Where the data lives

| File | Contents |
|---|---|
| [`evidence/dec8-swarm-batch/<bet>/run.rl`](../../../evidence/dec8-swarm-batch) | The 20 real predictions, each with a `graph.cypher` copy for Neo4j |
| [`evidence/dec8-swarm-batch/audit.rl`](../../../evidence/dec8-swarm-batch/audit.rl) | All 20 forecasts with their timestamps and results |
| [`evidence/signed-live-forecast/run.rl`](../../../evidence/signed-live-forecast) | An earlier prediction, from 4 December |
| [`artifacts/<scenario>/run.rl`](../../../artifacts) | Three fictional examples, for learning the tool |

The real graphs are public copies. Every node and link is kept, but the text of X posts and comments is replaced by a link to the original. [More on these copies](../../../evidence/dec8-swarm-batch/README.md).

---

**Next:** you have seen what the graph holds. Now see how the ten AIs fill it. [The pipeline →](../pipeline/README.md)
