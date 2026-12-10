# Read the AI discussion map

Open the [browser demo](https://aya-jmd.github.io/cascade-lab/) or the local Market analysis page. The same explorer works with the three clearly labelled fictional scenarios and with locally completed Antinuous experiments.

Start with **viral fake-out**. In round 3, the sentiment personas cluster near 88% while the others remain below 30%. Click **Who changed their mind most?** to inspect a 20 percentage-point shift. Switch to **Information flow**, then select **Seed 1** to follow its recorded citation paths through all three rounds. This tells a useful story: a cluster can grow confident while repeating the same seed. The synthetic scenario illustrates that mechanism; it does not establish real forecast performance.

## Three perspectives, three meanings

| Perspective | Nodes | Relationships | What it establishes |
| --- | --- | --- | --- |
| Agreement map | One decision per AI in the selected round | Dashed, calculated links between forecasts within 10 percentage points and on the same side of 50% | Similar numerical forecasts, not a recorded discussion |
| Information flow | Seed evidence and decisions up to the selected round | Solid arrows from cited evidence or earlier decision to the AI citing it | A validated, self-reported citation; not proof of causal influence |
| Prediction logic | Frozen Market, SocialPost seeds (X / Polymarket), Control cohort, Rounds 1–3, Final Judge, and Outcome | Solid `SEEDED_BY` / `INFLUENCED_BY` paths plus dashed `WEIGHED` links from Round 3 into the Judge and `RESOLVED_AS` outcome | Complete end-to-end Relate prediction flow for one bet |

The agreement map uses explicit display bands: below 40% is Leaning NO, 40–60% is Uncertain, above 60% is Leaning YES. These are display thresholds, not discovered communities or confidence intervals. Similarity can link nodes across adjacent bands. Node outline colors identify persona type, not truth or performance. Circle labels show YES probability; exact values appear in the inspector.

Citation storage points from the citing decision to its cited source. The visual arrow deliberately reverses that direction to show information flowing from source to reader. Similarity links are computed for display and never inserted into the persistent evidence graph.

## Explore in a few clicks

- Play the rounds or choose one explicitly. The flow view reveals earlier rounds; the agreement map compares just the selected round. Stories count only citations already revealed.
- Select an AI to read its stated rationale, exact forecast, provider model, cited peers and seed paths. A change is measured against that persona's own previous discussion round. The independent control is a separate experiment.
- Follow the inspector's peer and seed buttons. Focus on connections to expose a node's recorded ancestors and descendants; clear focus to restore context.
- Select a seed to follow its downstream readers. A shared seed path indicates overlap, not independent corroboration. Uncited reasoning, other market context and external source independence are outside this measure.
- Compare control to inspect the ten no-peer decisions. Similar control forecasts can have calculated agreement links; they have no peer-exchange links.
- Search names, IDs, model IDs or rationale text. Persona-type buttons dim other types. These controls affect presentation; they do not delete evidence or change aggregate statistics.
- Drag the canvas to pan, use zoom controls, expand the workspace, or download the current scene as SVG. Keyboard users can select nodes with Tab and Enter/Space; Escape closes the expanded workspace.

The three story shortcuts identify the most cited revealed decision, largest current-round change and widest selected-round seed reach. Ties use stable decision/seed IDs. They are transparent navigation aids, not additional AI conclusions.

## Where Relate runs

The local dashboard queries its persistent `.rl` cartridge through the backend's read-only graph connection. The browser demo rebuilds a bounded synthetic projection in actual Relate WebAssembly, then queries that running database to populate the visual explorer. Cypher queries returning decision or seed IDs highlight matching nodes. The browser does not open the native `.rl` file directly.

The design takes inspiration from [Neo4j Bloom's visual exploration](https://neo4j.com/blog/news/introducing-neo4j-bloom-graph-data-visualization-for-everyone/). This simple view is a custom React/SVG interface backed by Relate, not a bundled or licensed Bloom client. Real predictions can also be opened in the actual [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html). It requires no additional visualization service or paid account.

Graph exploration is read-only. Experimental Cypher edits in the separate browser workbench remain local to its sandbox and are discarded when switching cartridges. Neither graph view places a bet or contacts anyone.
