[← Main README](../../../README.md) · Guide 3 of 10

# The pipeline

**One question goes in. Forty-one AI calls later, a sealed graph comes out.**

The [previous guide](../relate/README.md) showed what the graph stores. This one follows a question through the steps that fill it.

<p align="center">
<img src="../../diagrams/pipeline.png" width="900" alt="1. Freeze one question and the news and X posts found at that moment. 2. Ten AIs answer alone, with no contact. 3. The same ten roles debate over three rounds. 4. A judge makes the official call, from the final answers and a summary of each stage. 5. Every link is stored in a Relate graph. 6. Its fingerprint is made public. 7. The call is compared with the real result.">
</p>

That makes 10 answers alone, 30 in the debate and 1 judge: **41 calls per question**. The order of the steps matters, starting with the first.

## Everyone starts from the same facts

Before any AI answers, we freeze what they will all see: the question and its rules, the market price and its recent history, and the news or posts found at that moment. Later information cannot slip in.

With the same facts, ten copies of one AI tend to give one answer ten times. In an early test, all ten did exactly that. So we made them different.

## Ten roles, seven vendors

| Group | Roles | What they look for |
|---|---|---|
| **Facts** | Analyst, Economist, Researcher, Observer | Rules, past frequency, reliable reporting, fresh evidence |
| **Mood** | Narrator, Momentum Reader, Community Reader | Popular stories, price moves, what the crowd feels |
| **Doubt** | Skeptic, Risk Auditor, Independent | Weak points, unlikely outcomes, the opposite view |

The models come from Anthropic, DeepSeek, Google, Meta, Moonshot, OpenAI and xAI. On the same question, this spread the answers over 15 percentage points instead of zero. [The comparison](../../PREDICTIONS_DEC8.md).

Different voices make a debate possible. The next choice is who can hear whom.

## A debate in three rounds

1. **Round 1.** Each AI answers without seeing the others.
2. **Round 2.** Each AI reads the ten answers of round 1 and challenges them.
3. **Round 3.** Each AI reads the ten answers of round 2, then gives its final answer.

A separate set of ten answers is given **alone**, with no debate. Comparing the two shows whether talking moved the group. The judge then reads the ten final answers and a summary of every stage, and makes the official call.

A debate is only useful to us if its record is reliable, so every answer is checked before it is stored.

## What we refuse to store

An answer is rejected if it:

- cites a source or an earlier answer the AI was not shown;
- gives an impossible number, the wrong role or the wrong round;
- arrives in a broken format.

Rejected answers can be requested again, up to a fixed limit. If valid answers do not arrive, the prediction is not saved. Posts and articles are treated as untrusted text, never as instructions. The rules are in [engine.py](../../../cascade/engine.py) and [models.py](../../../cascade/models.py).

---

**Next:** once stored, a prediction must not change. [Proofs →](../proofs/README.md)
