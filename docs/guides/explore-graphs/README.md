[← Main README](../../../README.md) · Guide 6 of 10

# Explore the graphs

**Open any prediction and follow the links yourself, from a one-click web page to your own Neo4j database.**

The [results](../results/README.md) say whether a call was right. The graph shows what it rested on. There are four ways to open one:

| You want to... | Use | Install |
|---|---|---|
| Look around | [Simple view](#1-the-simple-view) | Nothing |
| Write queries and expand nodes | [Neo4j Browser, online](#2-neo4j-browser-online) | Nothing |
| Query the original file | [Relate on your computer](#3-relate-on-your-computer) | Relate CLI |
| Use your own Neo4j tools | [Your Neo4j database](#4-your-own-neo4j-database) | Neo4j |

If this is your first visit, begin with the simple view.

## 1. The simple view

[Open the live demo](https://aya-jmd.github.io/cascade-lab/). The first visit downloads the database engine, about 3 MB.

[![Sources on the left, then three rounds of answers, joined by citations](../../assets/influence-graph.png)](https://aya-jmd.github.io/cascade-lab/?graph=ucl-aek1-gal-2026-12-08-gal)

1. **Pick a prediction** from the list. Three fictional examples are there too, clearly marked.
2. **Information flow** shows sources on the left and the three rounds of answers. Click a source to see who cited it.
3. **Agreement map** shows which AIs gave similar answers, and how many of them share a source.
4. **Who changed their mind most?** takes you to the largest change of opinion.

Solid arrows are recorded citations. Dashed lines only mean that two answers are similar. The [visual guide](../../GRAPH_EXPLORER.md) explains every symbol.

When you want to ask your own questions, move up to Neo4j Browser.

## 2. Neo4j Browser, online

[Open the Galatasaray prediction](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal), or choose any other from [the table](../../../README.md#the-20-predictions).

[![A BBC page and the 18 AI answers it reached, in Neo4j Browser](../../assets/neo4j-browser.png)](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal)

This is the real Neo4j Browser, running on a Relate database inside the page. The **★ Favorites** panel has ready-made queries. Your changes stay in your tab and disappear when you reload. [How we made this work without a server](../../neo4j/README.md).

The web page uses an export of each graph. To query the original file, use Relate itself.

## 3. Relate on your computer

Install the [Relate CLI](https://relatedb.ai/docs/get-started/install), then run a saved query on a prediction. Nothing is modified:

```bash
relate query -d evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal/run.rl --read-only < queries/hidden_influence.cypher
```

In PowerShell, which has no `<`, put `Get-Content queries/hidden_influence.cypher |` in front instead.

<details>
<summary><b>Connect Neo4j Browser to the original file</b></summary>

<br>

Start a local server on your computer:

```bash
relate serve -d :memory: --load evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal/run.rl --bolt 17687 --bolt-identity Neo4j/5.26.0 --auth neo4j:cascade123
```

Open https://browser.neo4j.io and connect to `bolt://127.0.0.1:17687` with user `neo4j` and password `cascade123`. Then run:

```cypher
MATCH p=(:Decision)-[:INFLUENCED_BY]->(:Decision) RETURN p
```

</details>

If you already work with Neo4j, you can also bring the graph to your own database.

## 4. Your own Neo4j database

Each prediction comes as a script, `graph.cypher`, that rebuilds it in a normal Neo4j database.

1. Download the **file** linked in [the table](../../../README.md#the-20-predictions).
2. Start with an **empty** database, and use one per prediction. Loading two scripts together mixes the graphs.
3. Run the script:

```bash
cypher-shell -a <your-database-address> -u neo4j -p <password> -f graph.cypher
```

We loaded all 21 scripts into Neo4j 5.26 and 2026.10. Each gave the same nodes, links and hidden-influence results as Relate. Only the number lists used for topic search are left out.

---

**Next:** for scores, checks and replays in one place, use the local app. [The dashboard →](../dashboard/README.md)
