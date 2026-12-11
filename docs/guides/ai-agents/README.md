[← Main README](../../../README.md) · Guide 8 of 10

# For AI agents

**Before an agent acts on "9 of 10 models say no", it can ask what that agreement rests on.**

The [dashboard](../dashboard/README.md) answers that question for people. For agents, each prediction can be opened through MCP, a common way to give tools to an AI.

```mermaid
flowchart LR
    A["<b>Agent</b><br/>9 of 10 say no.<br/>Can I trust it?"] -->|check_consensus| B["<b>Cascade Lab</b><br/>reads the<br/>Relate graph"]
    B --> C["<b>Reply</b><br/>42 links cited, 101 in total.<br/>All 45 pairs share a source."]
    C --> D["<b>Agent</b><br/>This is not ten<br/>separate opinions."]

    classDef ai fill:#57C7E3,stroke:#23b3d7,color:#1b1b1b
    classDef proof fill:#8DCC93,stroke:#5db665,color:#1b1b1b
    class A,D ai
    class B,C proof
```

The numbers are the real reply for the Galatasaray prediction. The last box is how an agent could read it.

## Three tools, all read-only

| Tool | The question it answers |
|---|---|
| `check_consensus` | Is this agreement strong evidence or an echo? |
| `trace_influence` | Which answers did the sources on this topic reach? |
| `scorecard` | Did the debate move the group away from the AIs that answered alone? |

An agent cannot change a prediction or run other queries. The code is in [forensics.py](../../../cascade/forensics.py).

## Connect your agent

After the [setup](../../../README.md#setup-and-run), install the `cascade` command:

```bash
.venv/bin/python -m pip install -e .
```

Then add this to the settings of an MCP app, such as Claude Desktop. Use full paths:

```json
{
  "mcpServers": {
    "cascade-lab": {
      "command": "/full/path/to/cascade-lab/.venv/bin/cascade",
      "args": ["mcp", "/full/path/to/cascade-lab/evidence/dec8-swarm-batch/ucl-aek1-gal-2026-12-08-gal"]
    }
  }
}
```

On Windows, install with `.venv\Scripts\python -m pip install -e .`, and use `.venv\\Scripts\\cascade.exe` as the command.

To try it, ask your agent: *"Use check_consensus. Is this agreement an echo?"*

We tested the connection with the official MCP Python client, version 2.3.0. [Test record](../../VALIDATION.md).

---

**Next:** so far, everything used predictions that already exist. [Make new predictions →](../live-predictions/README.md)
