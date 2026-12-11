# Real predictions: prepare, forecast, verify

This feature collects Polymarket metadata and, optionally, X/Twitter posts (`twitter/web/search-timeline`), public news and newsletter RSS (`--news`), Tavily/Exa web search (`--web`) and the CLOB order book. Ten AI personas then forecast through **SandBase** or **Antinuous**, and their decisions and citations are stored in **Relate**. The personas use staggered temperatures (`0.25–0.70`) and run in stages: control, brainstorm, adversarial debate, revision, then a judge. `--model-roster` assigns a different model to each persona. No bet is placed and no credits are bought.

The batch of 8 December 2026 (20 open markets, sealed before they closed) is documented in [PREDICTIONS_DEC8.md](PREDICTIONS_DEC8.md).

## Run a batch

Start `./start.ps1 -Port 5174` from the project folder, then open [Cascade Lab](http://127.0.0.1:5174/). On macOS or Linux, run `.venv/bin/python -m cascade.cli web --port 5174`.

1. In **Connections**, connect **SandBase** (`SANDBASE_API_KEY` or `.secrets/sandbase-api-key.txt`; the default model is the free `deepseek/deepseek-v4.1-flash:free`) or **Antinuous** through its official sign-in page.
2. In **Real predictions**, check the SandBase configuration. The key stays on the server: the status API never returns it and exports never contain it.
3. Check your free quota in SandBase Console, then set a local call cap (up to 100 per UTC day). Failed calls count too, and the cap survives restarts.
4. Choose the window **today after 16:00 to tomorrow 16:00, Paris time** (`--rolling16`) or a Paris date. Optionally capture X/Twitter (`--x`) to add `SocialPost` nodes. Then prepare the selection (15 to 20 markets, or every eligible one).
5. Read the number of calls and the protocol hash. One market normally uses **41 AI calls**: ten control decisions, three networked rounds of ten, and one judge.
6. Choose local Ed25519 sealing (`--local-only`), or explicitly allow hash publication to Sigstore Rekor (`--publish-hash`). Then start the batch.
7. Open the batch graph (`audit.rl`) and the **Prediction logic** view (market and sources, control and rounds, judge, outcome) for each bet.

SandBase documents 100 free eligible data calls per organization per UTC day, then charges per call. Check the current terms in [its documentation](https://www.sandbase.ai/apis/polymarket/markets).

## What is kept

```text
PREDICTIONS/YYYY-MM-DD/
  selection.json                 # candidates, selection and data requests
  protocol/                      # signed protocol, and its public receipt if published
  batch.json                     # progress; the selection is checked against the protocol
  audit.rl                       # Forecast -> PublicTimestamp, then ObservedOutcome
  <market-slug>/
    snapshot.json                # frozen response, rules, prices, UTC time
    decisions.json               # decisions and citations
    antinuous.json               # provider responses
    run.rl                       # the Relate graph
    predictions.json, proof.json # canonical export and signature
    rekor.json                   # independent timestamp receipt
    forecast/                    # signed summary derived from the original decisions
    graph.svg                    # picture of the recorded links
    README.md                    # choice, probabilities, votes and dates
    outcome.json                 # added only after official resolution
  checks/<timestamp>/report.json
  results.json                   # latest check
```

The summary shows the **ten control personas** and the **ten final-round personas** separately. The three rounds are never added together to inflate the number of agreeing agents. A YES vote means a YES probability of at least 50%. The primary forecast is the judge's, declared before any result.

When hashes are published, the checked order is: **protocol timestamp, market snapshot, complete forecast timestamp, scheduled market end**. The signature detects changes. The independent receipt proves that a hash was logged at that date. Local files can be edited, so their names and dates are not external proof. The check recomputes the export from the graph and compares it with the signed forecast.

Arrows in the SVG run from the cited source to its reader. They are reported citations, not proof that a source changed an opinion. If no social sources were requested, none are made up to fill the graph.

## Check the results

Click **Check outcomes** in the dashboard, or run:

```powershell
.\.venv\Scripts\python.exe -m cascade.cli predictions-check 2026-12-08_1600-to-2026-12-09_1600 --source auto
```

Use the ID of your own batch: the original batch folder is not in the public repository. With `--source auto`, the command uses SandBase if local quota remains, and otherwise the public read-only Polymarket Gamma API. `--source gamma` needs no key. The command runs no new AI forecast. A closed market or a price near 100% is not enough: the response must show a closed, binary, explicitly resolved market. Final responses are saved before results are written to the graph, and signatures and dates must pass before anything is scored.

The report keeps markets without a forecast, pending resolutions and verification errors. It gives the number of correct calls and the **Brier score**, `(YES probability - result)²`, where lower is better and the result is 0 or 1. The captured market price is the comparison. API responses and their hashes are a record of what was observed, not a statement signed by Polymarket.

**A scheduled end does not guarantee an official resolution that day.** For some sports, `endDate` is the kickoff time. The filter refuses matches that have started and keeps a four-hour margin, but this does not replace reading the rules or confirming the real result. Strict prospective evaluation also needs evidence of when the event actually happened, as described in the [evaluation protocol](EVALUATION.md).

Twenty contracts can depend on far fewer than twenty independent events. A batch like this measures what happened. It does not establish general accuracy, profitability or an edge over the market.

`PREDICTIONS/`, caches and keys are ignored by Git. Publishing their data needs a separate review.
