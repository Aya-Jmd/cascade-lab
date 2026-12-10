# Demo video script (about 100 seconds)

The rules allow up to 2 minutes. Record your own screen and voice. Open two tabs before you start: the [simple view](https://aya-jmd.github.io/cascade-lab/?graph=ucl-aek1-gal-2026-12-08-gal) and [Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal), both on the Galatasaray prediction and already loaded.

**0-15 s. The problem.** Show the simple view.
"Ten AIs agree on a prediction. Is that strong evidence, or one article repeated ten times? Cascade Lab finds out."

**15-35 s. The graph.** Stay on **Information flow** and replay the rounds.
"This is a real prediction: will Galatasaray win? Sources are on the left. Ten AIs answer, then read and challenge each other over three rounds. Every arrow is a citation stored in Relate."

**35-60 s. The finding.** Switch to the Neo4j Browser tab. Point at the BBC node, then at the answers around it.
"This is the real Neo4j Browser, on our Relate database. This BBC article stands behind all ten final answers, but none of them cites it. You only see that by following the relationships. Across our 20 real predictions, more than half of the influence is hidden like this."

**60-75 s. Explore.** Open **★ Favorites**, run **2. Hidden influence**, then pick another prediction from the list at the top.
"Every prediction is its own Relate database, and it runs inside this web page. There is no server. Any judge can open it and write their own Cypher."

**75-90 s. Trust.** Open the [evidence table](../evidence/dec8-swarm-batch/README.md) and click one **view in Rekor** link.
"Each prediction's hash was public before its bet's scheduled end, and every bet links to its result."

**90-100 s. Close.** Show the README.
"Cascade Lab: is it consensus, or an echo? Built on Relate."

## Keep it accurate

- Say "recorded influence" or "citations", not "proof that one AI copied another".
- Do not claim the predictions beat the market. The judge got 17 of 20, the same as the market price, and answered NO every time.
- Call **viral fake-out**, **durable consensus** and **polarised stalemate** fictional examples.
- Never show tokens, account emails or private account pages.

No video has been recorded yet.
