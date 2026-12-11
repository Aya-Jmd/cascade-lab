"""A small MCP stdio facade; every answer reads the persistent Relate graph."""
import json
import sys

from .graph import Graph

TOOLS = [
    {"name": "check_consensus", "description": "Is this agreement strong evidence or an echo? For one multi-agent prediction, returns how the final answers lean, how many source links they cite themselves versus reach through other AIs, how many answer pairs share a source, every source's reach, and an example hidden path.", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "trace_influence", "description": "Lexical-vector retrieval of seed posts followed by Relate influence traversal. Returns exact IDs for the graph UI.", "inputSchema": {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"], "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "scorecard", "description": "Read control, swarm, herding contrast and recorded citation centrality from Relate.", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
]


def run_stdio(directory):
    graph = Graph(directory / "run.rl", read_only=True)
    try:
        for line in sys.stdin:
            request = None
            try:
                request = json.loads(line)
                if "id" not in request:
                    continue
                method = request.get("method")
                if method == "initialize":
                    result = {"protocolVersion": request.get("params", {}).get("protocolVersion", "2024-11-05"), "capabilities": {"tools": {}}, "serverInfo": {"name": "cascade-forensics", "version": "0.1.0"}}
                elif method == "tools/list":
                    result = {"tools": TOOLS}
                elif method == "ping":
                    result = {}
                elif method == "tools/call":
                    params = request["params"]
                    if params["name"] == "trace_influence":
                        value = graph.trace(params["arguments"]["question"])
                    elif params["name"] == "scorecard":
                        value = graph.scorecard()
                    elif params["name"] == "check_consensus":
                        value = graph.check_consensus()
                    else:
                        raise ValueError("Unknown tool")
                    result = {"content": [{"type": "text", "text": json.dumps(value)}], "isError": False}
                else:
                    raise ValueError("Unknown method")
                response = {"jsonrpc": "2.0", "id": request["id"], "result": result}
            except Exception as e:
                response = {"jsonrpc": "2.0", "id": request.get("id") if isinstance(request, dict) else None, "error": {"code": -32602, "message": str(e)}}
            print(json.dumps(response), flush=True)
    finally:
        graph.close()
