[← Main README](../../../README.md) · Guide 5 of 10

# Results

**The judge was right 17 times out of 20. That matches the market, and it is not evidence of skill.**

The [proofs](../proofs/README.md) show that the predictions came first. This guide compares them with what happened.

## The score

| Who predicted | Correct calls | Average error (Brier score) |
|---|:---:|:---:|
| Average of the ten AIs, after the debate | 17 of 20 | **0.168** |
| **The judge (our official call)** | **17 of 20** | **0.171** |
| Average of the ten AIs, without debate | 18 of 20 | 0.174 |
| The market price | 17 of 20 | 0.189 |
| Always answering "no" | 17 of 20 | not computed |

The Brier score measures how far a probability was from the truth. Zero is perfect, and lower is better. Every result was read from Polymarket after the bet closed, and saved as `outcome.json` beside its prediction.

At first glance, the AIs seem to beat the market on average error. There are good reasons not to conclude that.

## Why we claim no skill

1. **The judge answered "no" 20 times.** Most of these questions were unlikely by nature, so "no" is an easy way to be right.
2. **Twenty is a small number.** Our own [evaluation rules](../../EVALUATION.md) ask for at least 30 events with independent timestamps. We have 13.
3. **The bets are related.** Many are football matches played on the same evening, so they are not 20 separate tests.
4. **The differences are small enough to be luck.** Debate improved the average error only from 0.174 to 0.168.

For these reasons, "do these AIs predict well?" remains an **open question** in our [list of project checks](../../GATES.md).

## What the misses look like

| # | Question | Judge's chance of yes | Market's | What happened |
|---:|---|:---:|:---:|---|
| 9 | Will Wrexham win? | 47% | 55.5% | They won |
| 10 | West Ham 0 - 2 Middlesbrough, exactly? | 4% | 4.5% | Exactly that score |
| 13 | Will Slavia Praha win? | 4% | 5.5% | They won |

Two were surprises for the market too. On Wrexham, the market leaned towards "yes" and the judge did not, and the market was right.

The only other time they picked opposite sides was Bitcoin (#3). The market gave "up" 69.5%, the judge gave it 42%, and Bitcoin went down. One win each is not enough to know whose side to take, which is why we say the tool [informs a decision](../../../README.md#from-prediction-to-decision) and does not make it. The [batch report](../../PREDICTIONS_DEC8.md) has the numbers for all 20.

## How a result is accepted

A bet that has closed is not always settled. We score a prediction only when Polymarket shows a closed question with a final, undisputed result, and only if the prediction still passes its [integrity check](../proofs/README.md). Fictional examples can never count as results.

---

**Next:** the score is only half of the story. The other half is who influenced whom. [Explore the graphs →](../explore-graphs/README.md)
