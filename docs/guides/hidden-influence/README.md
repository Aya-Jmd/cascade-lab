[← Main README](../../../README.md) · Guide 1 of 10

# Hidden influence

**Final answers show only part of what they rest on. This guide shows how we find the rest.**

## Start with one example

Ten AIs debated whether Galatasaray would win. One of the sources they were given was a BBC page about the match. None of the ten final answers cites it, yet each relies on an earlier answer that leads back to it. One of those paths, taken from the graph, looks like this:

```mermaid
flowchart LR
    BBC["<b>BBC page</b><br/>about the match"] -->|cited by| P2["<b>The Economist</b><br/>round 2"]
    P2 -->|cited by| P4["<b>The Observer</b><br/>final answer"]
    BBC -. "never cited" .-> P4

    classDef source fill:#F79767,stroke:#f36924,color:#1b1b1b
    classDef ai fill:#57C7E3,stroke:#23b3d7,color:#1b1b1b
    class BBC source
    class P2,P4 ai
```

The Observer's own citations do not include the BBC. Follow the links and it appears. The same happens for all ten final answers, as you can [see in the graph](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal).

One example could be a coincidence, so we counted every case.

## Count it across 20 predictions

We count one link each time a source stands behind a final answer. We do it twice: first with the answer's own citations, then also following its citations of other AIs.

| What we count | Links |
|---|---:|
| The final answer cites the source itself | 734 |
| The same, plus sources reached through other AIs | **1,544** |
| Hidden in the final answers | **810 (52%)** |

Put differently, an average final answer cites about four sources but rests on about eight. The hidden share varies a lot, from 31% (Elon Musk's tweets) to 68% (Juve Stabia):

[![The demo command lists all 20 predictions with a valid signature and their cited, reached and hidden links](../../devpost/4-demo-command.png)](../../devpost/4-demo-command.png)

You can produce this table yourself, offline, with one command from the [setup](../../../README.md#setup-and-run): `python -m cascade.cli demo`. Our [automated checks](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml) run it on every change, and [a test](../../../tests/test_public_graphs.py) fails if the totals differ.

All of these numbers come from a single question to the database.

## The question we ask the graph

In words: *start from each final answer, step back through up to two earlier answers, and list every source you reach.* In Cypher, the language of Neo4j and Relate:

```cypher
MATCH (d:Decision {group:'networked', round:3})
      -[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
RETURN s.id AS seed, s.author AS author,
       count(DISTINCT d) AS final_AIs_reached,
       count(DISTINCT CASE WHEN origin.id = d.id THEN d.id END) AS cite_it_directly
ORDER BY final_AIs_reached DESC, cite_it_directly
```

The part that matters is `*0..2`. It follows the chain of citations, which a plain list of answers cannot do. The query is saved in [hidden_influence.cypher](../../../queries/hidden_influence.cypher).

A clear number still needs a careful reading.

## What it does not prove

- **The AIs report their own citations.** A link means "this AI said it relied on that", not "that changed its mind".
- **All ten AIs receive the same sources.** Overlap is therefore expected: in all 20 predictions, every pair of final answers shares at least one source. For 891 of those 900 pairs, a direct citation is enough to show it.
- **Hidden does not mean wrong.** It means that counting the AIs that agree overstates how much separate evidence there is.

---

**Next:** this result depends on a database that follows links quickly and fits in one file. [How we use Relate →](../relate/README.md)
