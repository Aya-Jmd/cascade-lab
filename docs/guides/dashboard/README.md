[← Main README](../../../README.md) · Guide 7 of 10

# The dashboard

**One local app to explore the predictions, check their seals and replay the debates.**

The [graph views](../explore-graphs/README.md) show one prediction at a time. The dashboard puts them side by side with their scores and proofs.

## Start it

Follow the [setup in the main README](../../../README.md#setup-and-run). Then start the app:

| System | Command |
|---|---|
| macOS / Linux | `.venv/bin/python -m cascade.cli web --replay` |
| Windows | `.venv\Scripts\python -m cascade.cli web --replay` |
| Windows, setup included | `.\start.ps1 -Replay` |

Open **http://127.0.0.1:5173**. You will find the 21 published predictions and three fictional examples. Once installed, the replay works offline. Press Ctrl+C to stop it.

## Take the tour

The app opens on the Galatasaray prediction. Scroll down to **Shared evidence footprint** to see how far each source travelled:

[![Each source with the number of final answers it reached and the number that cite it. BBC: reached 10 of 10, cited by 0](../../devpost/3-shared-evidence.png)](../../devpost/3-shared-evidence.png)

From there, the menu on the left follows a natural order:

| Page | What you can do |
|---|---|
| **Market analysis** | Compare the market, the AIs alone and the AIs after debate. Click any circle to read that AI's reasons. |
| **Run library** | Switch to another prediction. |
| **Verify predictions** | Check a seal, then break it on purpose to see the check fail. |
| **Real predictions** | Prepare and follow a batch of new predictions. |
| **Forecast evaluation** | Compare results with the market under [rules fixed in advance](../../EVALUATION.md). |
| **Connections** | Connect an AI provider. Needed only for new predictions. |
| **Browser Cypher lab** | Write your own queries in a safe copy. |

On **Market analysis**, you can also ask the graph a question, such as `Which sentiment personas flipped in round 2?`. It understands roles, rounds and changes of opinion, and highlights the matching answers. It is a guided search, not a chatbot.

<details>
<summary><b>What do the labels mean?</b></summary>

<br>

- **Herding lift:** the average answer after the debate, minus the average answer alone.
- **Flip:** an AI crossed 50% from one round to the next.
- **Cross-type consensus:** the three groups of roles ended less than 12 points apart.
- **Fragile:** the debate moved the average by 15 points or more, and either the groups are more than 20 points apart or over 60% of the flips came from the "mood" roles.

These labels describe the simulation. They are not trading signals.

</details>

## If something goes wrong

| Problem | Fix |
|---|---|
| The port is already used | Add `--port 5174` (with `start.ps1`: `-Port 5174`) |
| PowerShell blocks `start.ps1` | Use the Windows command in the first table |
| A market link is refused | Use the address of that exact question, not of a page with several |
| A live run asks you to sign in | Renew it in **Connections**, then resume. Finished answers are kept. |

---

**Next:** a person can read this dashboard. An AI agent needs another door. [For AI agents →](../ai-agents/README.md)
