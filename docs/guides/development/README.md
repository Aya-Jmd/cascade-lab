[← Main README](../../../README.md) · Guide 10 of 10

# Inside the code

**What the project is built with, where things are, and how to test it.**

The other guides covered what Cascade Lab does. This last one is for people who want to read, run or change the code.

## The building blocks

```mermaid
flowchart LR
    P["<b>Outside services</b><br/>Polymarket, news, X,<br/>AI providers"] --> B["<b>Python app</b><br/>runs the debate,<br/>checks answers"]
    B --> R[("<b>Relate</b><br/>one file per<br/>prediction")]
    R --> D["<b>Dashboard</b><br/>React"]
    R --> M["<b>MCP</b><br/>for AI agents"]
    R -->|export| W["<b>Web demo</b><br/>Relate in WebAssembly<br/>+ Neo4j Browser"]

    classDef source fill:#F79767,stroke:#f36924,color:#1b1b1b
    classDef ai fill:#57C7E3,stroke:#23b3d7,color:#1b1b1b
    classDef proof fill:#8DCC93,stroke:#5db665,color:#1b1b1b
    class P source
    class B,R ai
    class D,M,W proof
```

| Part | Built with |
|---|---|
| Database | Relate 1.5.0, in Python and in WebAssembly |
| App and debate | Python 3.11+, with no web framework |
| Interface | React 19, Vite 7, Lucide icons |
| AI models | SandBase or Antinuous |
| Seals | SHA-256, Ed25519, Sigstore Rekor |
| Tests | pytest, Node.js tests, GitHub Actions on Linux and Windows |

Each block has its own folder.

## Where things are

```text
cascade/     the Python app, with the built dashboard
ui/          the dashboard and web demo source
queries/     the Cypher queries
evidence/    the real predictions: graphs, proofs, results
artifacts/   three fictional examples
tests/       the automated tests
docs/        the web demo, these guides and the detailed reports
```

Your own runs go to `data/`, which is never committed.

## Test it

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/python scripts/acceptance.py
npm ci
npm test
```

On Windows, use `.venv\Scripts\python`. On 11 December, the results were:

| Check | Passed |
|---|---:|
| Python tests | 170 |
| JavaScript tests | 14 |
| Offline checks of the running app | 31 |

One Python test needs the Relate CLI. Set `CASCADE_RELATE_EXE` to its path, or the test is skipped. GitHub [repeats the checks](https://github.com/Aya-Jmd/cascade-lab/actions/workflows/verify.yml) on every change and confirms that the published predictions stay untouched.

More detail is in three reports:

- [Validation report](../../VALIDATION.md): what was tested, when and how.
- [Project checks](../../GATES.md): what is done and what is still open.
- [4 December run](../../live-run-validation.json): the record of our first full prediction.

## Change it

The built interface is included, so you need Node.js 22 only to modify it:

```bash
npm run build
.venv/bin/python scripts/build_static.py
```

The first command rebuilds the dashboard. The second rebuilds the web demo in `docs/`, which must be opened through a web server, not as a local file. Exact versions are in [requirements-lock.txt](../../../requirements-lock.txt) and [package-lock.json](../../../package-lock.json).

## Credits

The code, interface, roles and fictional examples were made for this project in December 2026, with help from Codex, Gemini and Claude. The design drew on an older plan for Antinuous; no code was copied from AlphaSwarm, which that plan mentions.

We rely on Relate, Neo4j Browser, React, Vite, Lucide, the Neo4j Python driver and Cryptography. Their licenses are in [THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md). Our own code is under the [MIT license](../../../LICENSE). Neo4j does not endorse this project.

---

You have reached the end. [Back to the main README ↑](../../../README.md)
