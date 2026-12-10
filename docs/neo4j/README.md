# Neo4j Browser on an in-page Relate database

[Open it](https://aya-jmd.github.io/cascade-lab/browser.html?graph=ucl-aek1-gal-2026-12-08-gal).

This folder holds the official **Neo4j Browser 2025.8.0** release, unmodified, under the GNU General Public License v3.0 ([LICENSE](LICENSE), [third-party licences](LICENSES.txt)). Its source code is at [neo4j/neo4j-browser](https://github.com/neo4j/neo4j-browser/tree/2025.8.0). [release.json](release.json) records the download address and checksum, and [`scripts/vendor_neo4j_browser.py`](../../scripts/vendor_neo4j_browser.py) reinstalls it.

Three files are ours: `index.html`, which starts the app in place of its own start page, `release.json` and this README.

## The Google API key in this folder is Neo4j's public key

Secret scanners flag a Google API key (`AIzaSyA1…GHV4`) in [`app-dc9ac29cc23843aa487c.js`](app-dc9ac29cc23843aa487c.js). It is not a leaked secret and does not belong to this project. Neo4j publishes it [in the Neo4j Browser source code](https://github.com/neo4j/neo4j-browser/blob/2025.8.0/src/shared/modules/settings/settingsDuck.ts#L82) and ships it in every copy of the app, where it identifies their optional Browser Sync service. This page blocks connections to that service, so the key is never used here.

## How it works

Neo4j Browser normally talks to a database server over a network connection, using the Bolt protocol. Here there is no server:

1. The page loads a prediction into [Relate](https://relatedb.ai), compiled to WebAssembly, in a web worker.
2. Connections to the host `relate` go to that worker instead of the network.
3. A small Bolt server in the worker translates between Neo4j Browser and Relate.

The source is in [`ui/src/neo4j/`](../../ui/src/neo4j), with tests in [`tests/bolt-server.test.js`](../../tests/bolt-server.test.js).

## Limits

- Each visitor gets a private copy. Edits disappear on reload.
- Every statement commits on its own. `:begin` and `:rollback` are accepted but cannot undo changes.
- Dates appear as text, and embeddings are left out of the export.
- Relate supports most of Cypher, but [not all Neo4j features](https://relatedb.ai/docs/reference/cypher/differences-from-neo4j/).
- The page blocks the analytics and feedback scripts Neo4j Browser normally loads.

Neo4j does not endorse this project.
