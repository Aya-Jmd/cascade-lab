# Prospective forecast evaluation

This workflow measures probabilistic forecast quality against a contemporaneous market baseline. It does not establish trading profitability. The existing three synthetic replays and fictional-input protocol probe are never evaluation evidence.

## 1. Register the question before collecting forecasts

Choose the market list, event-family grouping, prediction cutoffs, exact runtime models and primary forecast in advance. Use a fixed horizon and objective selection rules. Group related contracts under the same event-family ID. Keep model/persona tuning on separate development markets.

Create a JSON specification:

```json
{
  "primary": "judge",
  "market_weight": 0.75,
  "minimum_events": 30,
  "persona_model": "deepseek-v4.1-flash-1017",
  "judge_model": "deepseek-v4.1-flash-1017",
  "markets": [
    {"slug": "replace-with-selected-market", "event_id": "underlying-event-family", "cutoff_at": "2030-01-01T00:00:00Z"}
  ]
}
```

Replace the example market and date. A minimum-event threshold is an operational gate, not a sample-size guarantee. Use pilot variance and the desired improvement to plan a properly powered study. Preregister only one primary comparison. Other displayed comparisons are exploratory.

Using your virtual-environment Python:

```text
python -m cascade.cli evaluation-init specification.json --out data/evaluations/pilot
python -m cascade.cli timestamp data/evaluations/pilot --publish-hash
```

The first command seals the plan in an immutable output directory. The signed envelope uses the common predictions.json/proof.json format with kind prospective-evaluation-protocol. The second command publishes only its digest/signature/public key. Evaluation refuses a plan without a valid independently verified timestamp.

## 2. Collect and seal forecasts

Capture each market after the protocol timestamp and run the exact declared models. Freeze the snapshot once. Retain every selected market, including failures and unresolved cases. The dashboard's native adapter has a persistent request cap that survives restarts. Cached valid answers need no new generation. After an ambiguous submission, the adapter reuses the saved idempotency key; after a known submission, it can reattach to that owned run.

Prompt inputs now include computed days until the scheduled end, captured price-history summaries and top-five order-book summaries. History points after the snapshot time are excluded. Models must distinguish observed evidence from assumptions and avoid invented numerical base rates. These input improvements require prospective validation before an accuracy claim.

Timestamp each completed forecast using the same hash-only command. The protocol, snapshot, forecast timestamp and cutoff must have this order: protocol registration first, then snapshot capture, then public forecast timestamp, then the declared cutoff.

## 3. Confirm outcome and actual timing

```text
python -m cascade.cli resolve data/runs/RUN_ID
```

A scheduled closing date alone cannot establish that a forecast preceded outcome knowledge. Capture primary-source evidence of when the result became knowable and review it explicitly. Save that evidence inside the run directory, then add event-review.json:

```json
{
  "reviewed": true,
  "outcome_known_at": "2030-01-01T01:00:00Z",
  "source_url": "https://primary-source.example/result",
  "evidence_file": "captured-result.txt",
  "evidence_sha256": "SHA256_OF_THE_CAPTURED_FILE"
}
```

The example is a schema, not real event evidence. The operator must review the primary source honestly. The program verifies the captured file's hash and path, not the truth of arbitrary source text. Forecasts logged at or after the reviewed outcome-knowledge time are excluded. Missing review is a visible evidence gap, never inferred from the scheduled end.

## 4. Compare paired losses

```text
python -m cascade.cli evaluate data/evaluations/pilot data/runs/RUN_A data/runs/RUN_B
```

The report is written to the protocol directory and appears in Forecast evaluation in the dashboard. The evaluator binds market-price baselines to the signed snapshot fingerprint. It rejects synthetic inputs, failed integrity, missing public timestamps, model changes, duplicate markets and invalid timing before scoring.

Reports include:

- Brier loss differences versus the frozen market probability for control, swarm, judge and the predeclared market blend.
- A separate swarm-versus-control comparison.
- A deterministic 95% percentile bootstrap over whole event families, with equal weight per event family.
- Five fixed probability bins showing mean prediction and observed frequency. Small bins remain descriptive.
- Every missing, excluded or unreadable input.

Repeated persona calls never increase the evaluation sample size. The report can favor a primary forecast only when all declared markets have eligible results, the minimum event threshold is met, and the primary comparison's interval lies below zero. That is bounded evidence on this protocol's event set, not a universal accuracy or calibration guarantee. Incorrect event grouping can still understate uncertainty.

The predeclared market blend gives market_weight to the captured market price and the remainder to the judge. Its weight cannot be tuned after outcomes on the same test set. No blend improvement is assumed in advance.

## Recovery and cost boundaries

Cancel a native run from its dashboard banner. In-flight polling stops the owned provider runs, and completed responses stay cached. A resumed job retains its original lifetime request limit. A damaged budget ledger fails closed; damaged individual cache records do not refund their request slots. Never delete or edit the ledger to bypass the cap.

A request-count cap does not establish a dollar spending cap. Antinuous usage depends on model/provider pricing and request length. Confirm your included allowance before live work. The application does not buy credits, enable recharge or upgrade a plan.

## Method references

Gneiting and Raftery, Strictly Proper Scoring Rules, Prediction, and Estimation: https://stat.uw.edu/research/tech-reports/strictly-proper-scoring-rules-prediction-and-estimation

Probability calibration, official scikit-learn documentation: https://scikit-learn.org/stable/modules/calibration
