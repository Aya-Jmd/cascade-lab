![Cascade Lab](docs/banner.png)

<div align="center">

### Ask ten AIs for a prediction. See what it really rests on. Then decide.

Cascade Lab records who relied on what, and traces every answer back to its sources.

[![Tests on Linux and Windows](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml/badge.svg)](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml)
[![Built on Relate 1.5.0](https://img.shields.io/badge/built_on-Relate_1.5.0-F79767)](https://relatedb.ai)
[![20 real predictions](https://img.shields.io/badge/real_predictions-20_sealed-57C7E3)](#the-20-predictions)
[![MIT license](https://img.shields.io/badge/license-MIT-8DCC93)](LICENSE)

**[Open the live demo](https://aya-jmd.github.io/cascade-lab/)** · [From prediction to decision](#from-prediction-to-decision) · [Run it](#setup-and-run) · [The 20 predictions](#the-20-predictions) · [The proof](#proof-that-the-predictions-came-first) · [All guides](#go-deeper)

<a href="https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-ast-psg-2026-12-08-psg"><img src="docs/diagrams/hook.png" width="820" alt="Ten AIs agree. Is it ten opinions, or one echo? One AI's final answer names 4 sources: BBC, Yahoo Sports, Aston Villa and PSG_inside. Four more reached it through other AIs: Opta Analyst, Sports Mole, Wavysport and Daily Mail."></a>

<sub>A real prediction: will Paris Saint-Germain win? Click the picture to open its graph. Built for the <a href="https://relate.devpost.com/">Relate by Neo4j Hackathon</a>, December 2026.</sub>

</div>

## Use case

People now ask several AIs the same question, and act on the answer when they agree. But ten matching answers can all come from one article that spread from AI to AI. A list of answers cannot show that. **A graph can**, because it keeps the links between them.

So we gave ten AIs real questions about the future and let them read the same sources and debate. We recorded every source and every earlier answer each one said it relied on. Across 20 predictions, this is what the links revealed:

<table align="center">
<tr>
<td align="center"><h3>734</h3>links from a source to a<br>final answer that <b>cites it</b></td>
<td align="center"><h3>1,544</h3>links once you also follow<br><b>who cited whom</b></td>
<td align="center"><h3>52%</h3>of those links are <b>hidden</b><br>in the final answers</td>
</tr>
</table>

In other words, an average final answer names about 4 sources but rests on about 8. The picture above shows a real case: the other four reached the AI through answers given by other AIs.

> [!NOTE]
> The AIs report their own citations, and all ten receive the same sources. The links show recorded influence, not proof that one AI changed another's mind. [How we measured it](docs/guides/hidden-influence/README.md).

Knowing what an answer rests on matters most when you are about to act on it.

## From prediction to decision

Take someone looking at a real [Polymarket bet](https://polymarket.com/event/btc-updown-1d-1796662800). Cascade Lab gives them three facts before they choose:

<p align="center">
<img src="docs/diagrams/decision.png" width="900" alt="Example: will Bitcoin go up on 8 December? 1. Predict: the judge of the ten AIs gives a 42% chance of up. 2. Compare: Polymarket says 69.5%, so the AIs disagree. 3. Check for an echo: all ten AIs share sources and 52% of the links are hidden. 4. Decide: act, wait, or look for separate evidence first.">
</p>

Here the AIs disagree with the market, so there is a real decision to make. But they all share sources, so ten AIs are not ten separate reasons to act. A careful person would look for other evidence first.

Bitcoin went down, so the AIs were right this time. Across our 20 predictions, they and the market picked opposite sides only twice: the AIs were right on Bitcoin, and the market was right on [Wrexham](docs/guides/results/README.md#what-the-misses-look-like). That is why the tool informs a decision and never makes it for you.

The same steps help anyone who acts on AI answers: analysts, researchers, people building agent systems, and [AI agents themselves](docs/guides/ai-agents/README.md).

> [!IMPORTANT]
> Cascade Lab never places a bet, and nothing here is financial advice.

You do not have to take these numbers on trust. The next section lets you see them for yourself.

## Setup and run

**In your browser, in one minute.** [Open the Galatasaray prediction in Neo4j Browser](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal). There is nothing to install and no account. The orange node is a BBC page about the match, and the blue nodes are the AI answers it reached. It stands behind all ten final answers, yet none of them cites it.

**On your computer, in three minutes.** You need Python 3.11 or newer. No API key or database server is required.

```bash
# macOS / Linux
git clone https://github.com/Aya-Jmd/cascade-lab.git
cd cascade-lab
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

.venv/bin/python -m cascade.cli demo
.venv/bin/python -m cascade.cli web --replay
```

<details>
<summary><b>On Windows (PowerShell)</b></summary>

```powershell
git clone https://github.com/Aya-Jmd/cascade-lab.git
cd cascade-lab
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

.venv\Scripts\python -m cascade.cli demo
.venv\Scripts\python -m cascade.cli web --replay
```

</details>

- `demo` checks all 20 predictions offline and prints the three numbers above.
- `web --replay` starts the dashboard at **http://127.0.0.1:5173**. [Take the tour](docs/guides/dashboard/README.md).

Whichever you choose, you are looking at the record of a debate that has already happened. Here is how that debate works.

## How a prediction is made

<p align="center">
<img src="docs/diagrams/pipeline.png" width="900" alt="1. Freeze one question and the news and X posts found at that moment. 2. Ten AIs answer alone, with no contact. 3. The same ten roles debate over three rounds. 4. A judge makes the official call, from the final answers and a summary of each stage. 5. Every link is stored in a Relate graph. 6. Its fingerprint is made public. 7. The call is compared with the real result.">
</p>

The questions come from [Polymarket](https://polymarket.com), a site where people bet on real events. That gives each question clear rules, a market price to compare with, and a public result.

The ten AIs have different roles, such as Economist, Skeptic and Risk Auditor, and run on models from seven vendors. An AI may only cite a source or an earlier answer it was actually shown; anything else is rejected. [Each step in detail](docs/guides/pipeline/README.md).

### How it uses Relate

Step 5 is what makes the finding possible. [Relate](https://relatedb.ai) is Neo4j's embedded graph database: it runs inside the app, with no server.

| | Our choice | Why this choice |
|---|---|---|
| **Mode** | **Single file**: one `run.rl` per prediction | A prediction is a sealed record. One file can be signed, shared and reopened on its own. |
| **What the graph models** | AIs, answers, rounds, sources, judge and result | The question "who relied on what?" is about links, not lists. |
| **What it computes** | Every path from a final answer back to its sources | That is how the hidden 52% appears. |

In Cypher, the question "which sources stand behind the final answers?" takes four lines. The `*0..2` follows the citations from one AI to another:

```cypher
MATCH (answer:Decision {group: 'networked', round: 3})
      -[:INFLUENCED_BY*0..2]->(:Decision)-[:SEEDED_BY]->(source:SocialPost)
RETURN source.author AS source, count(DISTINCT answer) AS final_answers_reached
ORDER BY final_answers_reached DESC
```

The [full query](queries/hidden_influence.cypher) also counts how many answers cite each source themselves. You can run both on the files we committed.

### Where the data lives

| Relate file | What it holds |
|---|---|
| [`evidence/dec8-swarm-batch/<prediction>/run.rl`](evidence/dec8-swarm-batch) | One file for each of the 20 predictions, such as [the one on PSG](evidence/dec8-swarm-batch/ucl-ast-psg-2026-12-08-psg/run.rl) |
| [`evidence/dec8-swarm-batch/audit.rl`](evidence/dec8-swarm-batch/audit.rl) | All 20 forecasts, with their timestamps and results |

The same database also runs inside the web page of the live demo. [How we use Relate](docs/guides/relate/README.md).

With the method in place, we ran it on 20 open questions.

## The 20 predictions

All 20 were made on 8 December 2026, for events ending on 8 or 9 December. The percentage is the chance of "yes" according to the judge. Click a question to see the bet, a fingerprint to see its public record, or a graph to explore who influenced whom. **Neo4j** opens it in Neo4j Browser, **simple** in a lighter view, and **file** is a copy for your own Neo4j database.

| # | Question | Our call | Result | Fingerprint | Graph |
|---:|---|---|---|---|---|
| 1 | [Will Juve Stabia win?](https://polymarket.com/event/itsb-asc-sta-2026-12-08) | No&nbsp;(21%) | No&nbsp;✅ | [`708cdc78`](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=itsb-asc-sta-2026-12-08-sta)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=itsb-asc-sta-2026-12-08-sta)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/itsb-asc-sta-2026-12-08-sta/graph.cypher) |
| 2 | [Will Bitcoin be above $50,000?](https://polymarket.com/event/bitcoin-above-on-december-8-2026) | No&nbsp;(6%) | No&nbsp;✅ | [`db69162b`](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=bitcoin-above-50k-on-december-8-2026)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=bitcoin-above-50k-on-december-8-2026)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/bitcoin-above-50k-on-december-8-2026/graph.cypher) |
| 3 | [Will Bitcoin go up or down?](https://polymarket.com/event/btc-updown-1d-1796662800) | No&nbsp;(42%) | Down&nbsp;✅ | [`f99e91e7`](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=btc-updown-1d-1796662800)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=btc-updown-1d-1796662800)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/btc-updown-1d-1796662800/graph.cypher) |
| 4 | [Will Elon Musk post 540 to 559 tweets in a week?](https://polymarket.com/event/elon-musk-of-tweets-december-1-december-8-2026) | No&nbsp;(0.1%) | No&nbsp;✅ | [`7e8c358b`](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elon-musk-of-tweets-december-1-december-8-2026-540-559)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=elon-musk-of-tweets-december-1-december-8-2026-540-559)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/elon-musk-of-tweets-december-1-december-8-2026-540-559/graph.cypher) |
| 5 | [Will Feyenoord win?](https://polymarket.com/event/ucl-vf-fey-2026-12-08) | No&nbsp;(29%) | No&nbsp;✅ | [`29526fe6`](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-vf-fey-2026-12-08-fey)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-vf-fey-2026-12-08-fey)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-vf-fey-2026-12-08-fey/graph.cypher) |
| 6 | [Will Sabah FK win?](https://polymarket.com/event/ucl-vil-sf-2026-12-08) | No&nbsp;(4%) | No&nbsp;✅ | [`d70f3134`](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-vil-sf-2026-12-08-sf)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-vil-sf-2026-12-08-sf)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-vil-sf-2026-12-08-sf/graph.cypher) |
| 7 | [Will Modena win?](https://polymarket.com/event/itsb-sam-mod-2026-12-08) | No&nbsp;(38%) | No&nbsp;✅ | [`3e14e962`](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=itsb-sam-mod-2026-12-08-mod)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=itsb-sam-mod-2026-12-08-mod)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/itsb-sam-mod-2026-12-08-mod/graph.cypher) |
| 8 | [Will Norwich City win?](https://polymarket.com/event/elc-bbr-nor-2026-12-08) | No&nbsp;(42%) | No&nbsp;✅ | [`5b8956ff`](https://search.sigstore.dev/?logIndex=4300472166) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elc-bbr-nor-2026-12-08-nor)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=elc-bbr-nor-2026-12-08-nor)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/elc-bbr-nor-2026-12-08-nor/graph.cypher) |
| 9 | [Will Wrexham win?](https://polymarket.com/event/elc-wre-cha-2026-12-08) | No&nbsp;(47%) | Yes&nbsp;❌ | [`8c519eba`](https://search.sigstore.dev/?logIndex=4300472541) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elc-wre-cha-2026-12-08-wre)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=elc-wre-cha-2026-12-08-wre)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/elc-wre-cha-2026-12-08-wre/graph.cypher) |
| 10 | [West Ham 0 - 2 Middlesbrough, exactly?](https://polymarket.com/event/elc-whu-mid-2026-12-08-exact-score) | No&nbsp;(4%) | Yes&nbsp;❌ | [`1a61e177`](https://search.sigstore.dev/?logIndex=4300472760) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=elc-whu-mid-2026-12-08-exact-score-0-2)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=elc-whu-mid-2026-12-08-exact-score-0-2)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/elc-whu-mid-2026-12-08-exact-score-0-2/graph.cypher) |
| 11 | [Will Galatasaray win?](https://polymarket.com/event/ucl-aek1-gal-2026-12-08) | No&nbsp;(35%) | No&nbsp;✅ | [`eb053d3d`](https://search.sigstore.dev/?logIndex=4300472948) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-aek1-gal-2026-12-08-gal)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal/graph.cypher) |
| 12 | [Will Paris Saint-Germain win?](https://polymarket.com/event/ucl-ast-psg-2026-12-08) | No&nbsp;(45%) | No&nbsp;✅ | [`cdfcef4c`](https://search.sigstore.dev/?logIndex=4300473170) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-ast-psg-2026-12-08-psg)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-ast-psg-2026-12-08-psg)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-ast-psg-2026-12-08-psg/graph.cypher) |
| 13 | [Will Slavia Praha win?](https://polymarket.com/event/ucl-bay-slp-2026-12-08) | No&nbsp;(4%) | Yes&nbsp;❌ | [`3e076565`](https://search.sigstore.dev/?logIndex=4300473277) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-bay-slp-2026-12-08-slp)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-bay-slp-2026-12-08-slp)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-bay-slp-2026-12-08-slp/graph.cypher) |
| 14 | [Barcelona - Manchester City: a draw?](https://polymarket.com/event/ucl-fcb-mnc-2026-12-08) | No&nbsp;(21%) | No&nbsp;✅ | [`72c47762`](https://search.sigstore.dev/?logIndex=4300473461) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-fcb-mnc-2026-12-08-draw)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-fcb-mnc-2026-12-08-draw)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-fcb-mnc-2026-12-08-draw/graph.cypher) |
| 15 | [Will Manchester United win?](https://polymarket.com/event/ucl-mnu-rbl-2026-12-08) | No&nbsp;(44%) | No&nbsp;✅ | [`c0068955`](https://search.sigstore.dev/?logIndex=4300473724) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-mnu-rbl-2026-12-08-mnu)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-mnu-rbl-2026-12-08-mnu)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-mnu-rbl-2026-12-08-mnu/graph.cypher) |
| 16 | [Napoli - Club Brugge: a draw?](https://polymarket.com/event/ucl-nap-bru-2026-12-08) | No&nbsp;(23.5%) | No&nbsp;✅ | [`eb6cbc18`](https://search.sigstore.dev/?logIndex=4300473942) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-nap-bru-2026-12-08-draw)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-nap-bru-2026-12-08-draw)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-nap-bru-2026-12-08-draw/graph.cypher) |
| 17 | [Will Sporting CP win?](https://polymarket.com/event/ucl-rom-spo-2026-12-08) | No&nbsp;(16%) | No&nbsp;✅ | [`0149ed9e`](https://search.sigstore.dev/?logIndex=4300474152) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-rom-spo-2026-12-08-spo)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=ucl-rom-spo-2026-12-08-spo)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/ucl-rom-spo-2026-12-08-spo/graph.cypher) |
| 18 | [Will the Bank of Canada keep its rate unchanged?](https://polymarket.com/event/bank-of-canada-decision-in-december-20260908230600011) | No&nbsp;(4.5%) | No&nbsp;✅ | [`dbe19def`](https://search.sigstore.dev/?logIndex=4300474383) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/will-the-bank-of-canada-make-no-change-to-the-target-for-the-overnight-rate-at-the-december-interest-rate-announcement-20260908230600014/graph.cypher) |
| 19 | [New York: a low of 44 to 45°F on 9 December?](https://polymarket.com/event/lowest-temperature-in-nyc-on-december-9-2026) | No&nbsp;(9%) | No&nbsp;✅ | [`528ecc8c`](https://search.sigstore.dev/?logIndex=4300474550) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=lowest-temperature-in-nyc-on-december-9-2026-44-45f)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=lowest-temperature-in-nyc-on-december-9-2026-44-45f)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/lowest-temperature-in-nyc-on-december-9-2026-44-45f/graph.cypher) |
| 20 | [Seoul: a low of 0°C on 9 December?](https://polymarket.com/event/lowest-temperature-in-seoul-on-december-9-2026) | No&nbsp;(12%) | No&nbsp;✅ | [`f8b00e73`](https://search.sigstore.dev/?logIndex=4300474708) | [Neo4j](https://aya-jmd.github.io/cascade-lab/browser.html?graph=lowest-temperature-in-seoul-on-december-9-2026-0c)&nbsp;·&nbsp;[simple](https://aya-jmd.github.io/cascade-lab/?graph=lowest-temperature-in-seoul-on-december-9-2026-0c)&nbsp;·&nbsp;[file](evidence/dec8-swarm-batch/lowest-temperature-in-seoul-on-december-9-2026-0c/graph.cypher) |

**17 of 20 calls were correct.** The market price also got 17, and so would answering "no" every time, which is what our judge did. So we claim predictions you can trace, **not forecasting skill**. [Full results and scores](docs/guides/results/README.md).

A right answer also means little if it could have been written afterwards. That is why each prediction has a fingerprint.

## Proof that the predictions came first

A fingerprint (a SHA-256 hash) is a code computed from a file. Change one character of the prediction and the code changes completely. We published each fingerprint **before the bet's scheduled end**, in a public record kept by someone else:

- **#8 to #20** are in [Rekor](https://docs.sigstore.dev/logging/overview/), a public log run by Sigstore that records the time of each entry.
- **#1 to #7** are in a [public GitHub commit](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json), dated by the [automated checks](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) GitHub started on it at 12:36 UTC.

<details>
<summary><b>Show the 20 full fingerprints and their times</b></summary>

<br>

All times are UTC. The fingerprint is the SHA-256 of `predictions.json` in each prediction's folder.

| # | Full fingerprint (SHA-256) | Public since | Bet's scheduled end |
|---:|---|---|---|
| 1 | `708cdc789fdaa2530324853372fbbfb62cf8a37cfbdb2d3a93c2137a11720cdc` | [8 Dec 12:36:24](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) (GitHub) | 8 Dec 16:15 |
| 2 | `db69162bb5f95c5ceb9ce603f4bb39209f280a5f4f5d119f9a1e02e9b0cf3819` | [8 Dec 12:36:24](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) (GitHub) | 8 Dec 17:00 |
| 3 | `f99e91e714732275e5190aa6f5ec6e6a03f5c69247e5789610971818355b08d4` | [8 Dec 12:36:24](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) (GitHub) | 8 Dec 17:00 |
| 4 | `7e8c358b65c1a0fe827871782cbe10e8df597c1d14ad94e5258777a8b893ef14` | [8 Dec 12:36:24](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) (GitHub) | 8 Dec 17:00 |
| 5 | `29526fe6f82442c74a92118018298d27ca111537f431030ae7d94b863d442479` | [8 Dec 12:36:24](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) (GitHub) | 8 Dec 17:45 |
| 6 | `d70f3134616f4dc2d14cddfb40461dcc691edb8c46a605f38f71e52d3daed364` | [8 Dec 12:36:24](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) (GitHub) | 8 Dec 17:45 |
| 7 | `3e14e9620fba2193a74ab8632050fd501ab5a396f374d5a1cfd0bd5eae1bbd96` | [8 Dec 12:36:24](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) (GitHub) | 8 Dec 18:30 |
| 8 | `5b8956ff2ec2ca3d8fbe801c087cdfc1ccee0e0b97df1484031c726172e28b7e` | [8 Dec 18:45:48](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a7ab0e5e58ae3573fbe644c5657eb7f699f6296e503bdf175dabe8ad49ee9d285) (Rekor) | 8 Dec 19:45 |
| 9 | `8c519eba49344e00b5dee7e840ab4bc277700a63148f12054c72a737064b56d6` | [8 Dec 18:45:51](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a87acac4675d1a56c517316ff6e3cdca631b2f550a8431516c27c887c7e4cf3e9) (Rekor) | 8 Dec 19:45 |
| 10 | `1a61e17737667f48d165ddb5020138a1b5e20f6ff57e122e0f88cedfb8f2248f` | [8 Dec 18:45:54](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a1884af2d983b214527bbaf15901f69a098945af66025b829863d70d90027571f) (Rekor) | 8 Dec 20:00 |
| 11 | `eb053d3d86e16ce22159a9c516a64dcacbce78cfb38a095e38d3d7631db0497c` | [8 Dec 18:45:56](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a2c781e1b0f07fcbe613c51ffadd2b50292bdace8630cc552efb1fd0e554de63a) (Rekor) | 8 Dec 20:00 |
| 12 | `cdfcef4ce070067a0df09852781187fa1244111f827ac07ee91768f43a437887` | [8 Dec 18:45:58](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a818ba6bf2525bb86f6ec2cab136ef7534b6625e5a0784e24c3669cda937e6283) (Rekor) | 8 Dec 20:00 |
| 13 | `3e07656563e4b1303fe0a0e2b1603953fc1e9b4e3e9e334ef1a22479ae3108a9` | [8 Dec 18:46:00](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a207940240a3b08cd0ac7087cab78a6d5a1dc4390079c1cc36902d2618234a857) (Rekor) | 8 Dec 20:00 |
| 14 | `72c4776283ec7a7d2dff45c527333f728ad2ed2d22a25af5ef4ba44f2fe6cbcf` | [8 Dec 18:46:03](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a9ecc12c08e1586ecabcb2f1de6a4f632a92cd896ed2fa7c3d85db1722b73df02) (Rekor) | 8 Dec 20:00 |
| 15 | `c006895507eb3197320480d8ec81f0ba64a8dc7b7ec2e8ab90342dfc9b739b5b` | [8 Dec 18:46:06](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a5cdf19a87356a2a5bd553c3dadd4250803344e23bdac6cfd669eb379577cbb19) (Rekor) | 8 Dec 20:00 |
| 16 | `eb6cbc185208ebbea7155a2e30d8ee9de81b66e9f8e38229dfefbae0c2c21906` | [8 Dec 18:46:10](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a52ba489df0f658d20037bb22ab41176580931e58662fd8578ffdfe0bcc88ed4d) (Rekor) | 8 Dec 20:00 |
| 17 | `0149ed9eb39fef0f70600e42e9a6d0b77612880122cd7249ec7a44bfa119116a` | [8 Dec 18:46:13](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677adc4b4bf6d29dd37cabb3d56fbd3d27a926fedb849fbbc792dda9a3a1361c65e4) (Rekor) | 8 Dec 20:00 |
| 18 | `dbe19def29583ca1e94f9735744a5a72701583bce208bc1b1fcc80ce700ccdce` | [8 Dec 18:46:16](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a6f5a4212dae820d014835886440bf4453937b7dd7c7dc89b639e33f23f042eda) (Rekor) | 9 Dec 00:00 |
| 19 | `528ecc8c071b3283d830dd7662aaf08483bc3706ac171d74872a7a8a48813cd9` | [8 Dec 18:46:18](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a5a76de7a22a515a23490354bc052a33fc14d5917a5e6bb49819a4d5727a08ed0) (Rekor) | 9 Dec 12:00 |
| 20 | `f8b00e73e2596d375a852349c73564d913db0e0659c0f99de4f64ee90e03af6d` | [8 Dec 18:46:20](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677ac778f6de161371a7cb6a288b5cbe956f1949beb2166f16ae747304dc85d3646f) (Rekor) | 9 Dec 12:00 |

</details>

To check one yourself, use the Python from the setup above (`.venv/bin/python`, or `.venv\Scripts\python` on Windows):

```bash
.venv/bin/python -m cascade.cli verify evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal
```

`"valid": true` means the file matches its fingerprint and signature, and `"graph_match": true` means the graph does too. The [evidence table](evidence/dec8-swarm-batch/README.md) adds each bet's closing time, and the [proof guide](docs/guides/proofs/README.md) explains what this does and does not prove.

## Go deeper

That is the whole story in short. Each guide below takes one part of it further. They follow on from each other, but you can open any of them directly.

| | Guide | What you will find |
|---|---|---|
| **Understand** | [Hidden influence](docs/guides/hidden-influence/README.md) | How we got from 734 to 1,544 links, and the limits of that number |
| | [How we use Relate](docs/guides/relate/README.md) | The graph model, each Relate feature, and where the data lives |
| | [The pipeline](docs/guides/pipeline/README.md) | The ten roles, the rules of the debate and the safeguards |
| **Check** | [Proofs](docs/guides/proofs/README.md) | Fingerprints, signatures, timestamps and how to verify them |
| | [Results](docs/guides/results/README.md) | Scores against the market, and why we claim no skill |
| **Use** | [Explore the graphs](docs/guides/explore-graphs/README.md) | Online, in Neo4j Browser, or in your own Neo4j database |
| | [The dashboard](docs/guides/dashboard/README.md) | A tour of the local app, and fixes for common problems |
| | [For AI agents](docs/guides/ai-agents/README.md) | Let an agent ask "is this agreement an echo?" |
| | [Make new predictions](docs/guides/live-predictions/README.md) | Run the ten AIs on a question of your choice |
| **Build** | [Inside the code](docs/guides/development/README.md) | Tools, folders, tests and credits |

<div align="center">
<br>
<sub>Started in December 2026, during the hackathon, with help from Codex, Gemini and Claude. <a href="LICENSE">MIT license</a> · <a href="THIRD_PARTY_NOTICES.md">Third-party components</a></sub>
</div>
