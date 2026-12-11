[← Main README](../../../README.md) · Guide 9 of 10

# Make new predictions

**Run the ten AIs on a question of your choice, then seal the answer and wait for the result.**

The other guides work offline with [published predictions](../../../README.md#the-20-predictions). This one needs an internet connection and an account with an AI provider.

> [!IMPORTANT]
> One question uses about 41 AI calls, which may cost money depending on the provider and models. The app never buys credits, places bets or posts anything.

## Choose a provider

| | SandBase | Antinuous |
|---|---|---|
| **Sign in with** | An API key | Its official sign-in page |
| **Models** | Many vendors, one per role if you wish | Chosen through Antinuous |
| **News and public comments** | Yes | Yes |
| **X posts** | Yes | Only with a SandBase key as well |
| **We used it for** | The 20 predictions of 8 December | The prediction of 4 December |

Once you have one, the steps are the same.

## Run your first one

1. **Start the app without `--replay`:** `.venv/bin/python -m cascade.cli web` (Windows: `.venv\Scripts\python -m cascade.cli web`).
2. **Open Connections** and connect your provider. Your key or sign-in stays on your computer's server and is never exported.
3. **Click New stress test** and paste the link of a Polymarket question.
4. **Choose the extras**, such as X posts. For comments, the app asks you each time.
5. **Confirm and start.** You can follow the 40 answers and the judge as they arrive.

If a run stops, resume it: finished answers are saved and not requested again. The result then appears in the dashboard like any other prediction, ready to be sealed.

## Seal it and check the result

Publishing a fingerprint is always a separate step that you choose. Only the fingerprint, a signature and a public key are sent, never the prediction:

```bash
.venv/bin/python -m cascade.cli timestamp data/runs/<run-id> --publish-hash
```

Once the question is settled, compare:

```bash
.venv/bin/python -m cascade.cli resolve data/runs/<run-id>
```

That is the full cycle for one question. For several at once, use a batch.

<details>
<summary><b>Run a batch from the command line</b></summary>

<br>

```bash
# 1. Choose up to 20 open questions and freeze the selection
.venv/bin/python -m cascade.cli predictions-prepare --rolling16 --limit 20 --provider sandbase --x --news

# 2. Run them
.venv/bin/python -m cascade.cli predictions-run <batch-id> --local-only --confirm-allowance

# 3. Check the results later
.venv/bin/python -m cascade.cli predictions-check <batch-id> --source auto
```

Add `--model-roster <file.json>` to give each role its own model. The [batch guide](../../REAL_PREDICTIONS.md) explains every option and the files each run creates.

</details>

<details>
<summary><b>Compare models on the same facts</b></summary>

<br>

Freeze the facts once, then run different models on the same file:

```bash
.venv/bin/python -m cascade.cli snapshot <market-slug> --provider sandbase --x --news --out data/snapshot.json
.venv/bin/python -m cascade.cli run data/snapshot.json --provider sandbase --model-roster <file.json> --out data/runs/my-run
```

In the app, choose an existing run under **Reuse frozen snapshot**.

</details>

To find out whether a set of AIs really predicts well, fix the rules before you start. The [evaluation guide](../../EVALUATION.md) shows how.

---

**Next:** you have used every part of the tool. Here is how it is built. [Inside the code →](../development/README.md)
