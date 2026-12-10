# Third-party components

Cascade Lab's original code is MIT licensed. Dependency licenses remain their own. No endorsement by Neo4j, Antinuous or Polymarket is implied.

| Component | Role | License / source |
|---|---|---|
| Relate 1.5.0 / relate-db / @relate/relate-wasm | Persistent native graph and browser graph engine | Apache-2.0; https://github.com/relatedb/relate |
| Neo4j Browser 2025.8.0 | Graph explorer in the online demo, unmodified, in `docs/neo4j/` | GPL-3.0; https://github.com/neo4j/neo4j-browser/tree/2025.8.0 |
| Neo4j Python driver 6.4.1 | Optional Bolt transport | Apache-2.0; https://github.com/neo4j/neo4j-python-driver |
| React / React DOM | User interface | MIT; https://github.com/facebook/react |
| Vite | Frontend build | MIT; https://github.com/vitejs/vite |
| Lucide | Interface icons | ISC; https://github.com/lucide-icons/lucide |
| Cryptography 51.0.1 | Ed25519 signing and verification | Apache-2.0 / BSD; https://github.com/pyca/cryptography |

Bundled frontend license texts are under `cascade/web/licenses/`. Transitive package notices remain in their installed distributions. `requirements-lock.txt` and `package-lock.json` record versions. The optional official Windows CLI is a local ignored tool, not part of the source package.

Antinuous and SandBase are accessed only as external services after user authentication or key configuration; their sources are not bundled. Polymarket and optional X/Twitter search (via SandBase) are the market and social evidence sources. The committed market/persona data are synthetic originals. AlphaSwarm is mentioned only as conceptual context from the older supplied plan; no AlphaSwarm code or frontend was copied.

`docs/neo4j/` is a separate program under its own GPL-3.0 licence, included with its licence texts. The MIT licence covers Cascade Lab's own code, including the page and the Bolt server that connect to it.

Significant AI use: Codex, Gemini and Claude assisted implementation, test design and documentation. The project makes no claim that synthetic rule-generated decisions were produced by an AI research provider.
