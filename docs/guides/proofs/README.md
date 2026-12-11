[← Main README](../../../README.md) · Guide 4 of 10

# Proofs

**Every prediction can be checked for two things: it has not changed, and it was public before the bet's scheduled end.**

The [pipeline](../pipeline/README.md) ends with a stored prediction. Here is how we seal it, and how you can test the seal.

## Three seals, three questions

| Seal | The question it answers | Where it is |
|---|---|---|
| **Fingerprint** (SHA-256) | Is this the same file, down to the last character? | `proof.json` |
| **Signature** (Ed25519) | Does the file match the key it was signed with? | `proof.json` |
| **Public timestamp** | Did this fingerprint exist at that time? | `rekor.json`, or GitHub |

The first two detect any change. Only the third shows *when*, because the date comes from someone other than us.

## The order of events

```mermaid
flowchart LR
    A["<b>8 Dec, 11:26 to 12:18</b><br/>Questions<br/>captured"] --> B["<b>12:36</b><br/>All 20 fingerprints<br/>public on GitHub"]
    B --> C["<b>16:15</b><br/>First bet reaches<br/>its scheduled end"]
    C --> D["<b>18:45 to 18:46</b><br/>13 fingerprints, #8 to #20,<br/>added to Rekor"]
    D --> E["<b>19:45 onwards</b><br/>Bets #8 to #20 reach<br/>their scheduled end"]

    classDef proof fill:#8DCC93,stroke:#5db665,color:#1b1b1b
    classDef event fill:#F79767,stroke:#f36924,color:#1b1b1b
    classDef start fill:#57C7E3,stroke:#23b3d7,color:#1b1b1b
    class A start
    class B,D proof
    class C,E event
```

<p align="center"><sub>All times are UTC.</sub></p>

- **All 20** are in [one GitHub commit](https://github.com/Aya-Jmd/cascade-lab/blob/e7f8ad3e7dd42053f753b523be4c05995f9bf36c/docs/live-batch-validation.json). GitHub started its [automated checks](https://github.com/Aya-Jmd/cascade-lab/actions/runs/48061363826) on it at 12:36:24.
- **13 of them (#8 to #20)** are also in Rekor, an independent public log.

The [evidence table](../../../evidence/dec8-swarm-batch/README.md) lists every fingerprint, time and result. You do not need to rely on it, though, because you can repeat the check.

## Check a prediction yourself

**With one command**, using the Python from the [setup](../../../README.md#setup-and-run) (on Windows, `.venv\Scripts\python`):

```bash
.venv/bin/python -m cascade.cli verify evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal
```

| In the reply | Meaning |
|---|---|
| `"valid": true` | The fingerprint and signature are correct |
| `"graph_match": true` | The Relate graph contains exactly this prediction |
| `"public_timestamp_verified": true` | The Rekor record is genuine and matches (#8 to #20) |
| `"before_scheduled_end": true` | It was logged before the bet's scheduled end |

**Or in the dashboard**, open **Verify predictions**. Click **Test a tampered byte** to change a single byte and watch the check fail.

[![The Verify predictions page, with the fingerprint, signature, graph and public timestamp all verified](../../devpost/5-verify-prediction.png)](../../devpost/5-verify-prediction.png)

A passing check is strong evidence, but only for what it covers.

## What the seals do not prove

- **That the prediction is good.** A seal shows when it was made, not whether it is right.
- **Who wrote it.** The signature protects the file. It does not confirm a person's identity.
- **That nothing had begun.** Some bets cover a period that had already started. For example, 9 December had begun in Seoul when #20 was logged in Rekor.
- **Equal strength for all 20.** #1 to #7 rest on GitHub's record only, not on the independent log.

An earlier prediction, [Will Xi Jinping be out before 2027?](https://aya-jmd.github.io/cascade-lab/?graph=xi-jinping-out-before-2027), was logged in [Rekor](https://rekor.sigstore.dev/api/v1/log/entries/108e9186e8c5677a94209d7bda764064b2cd3e3714d64fc2706138e0ef8883c43daf8a422a870f91) on 4 December at 07:13:48 UTC. It was still open when we last checked, on 10 December.

---

**Next:** the predictions came first. So how did they do? [Results →](../results/README.md)
