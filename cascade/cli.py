from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Cascade Lab / Relate + Antinuous")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project root containing artifacts/")
    sub = parser.add_subparsers(dest="command", required=True)
    web = sub.add_parser("web", help="Start the local research workspace")
    web.add_argument("--replay", action="store_true", help="Disable network operations")
    web.add_argument("--port", type=int, default=5173)
    sub.add_parser("fixtures", help="Build explicitly synthetic offline example cartridges")
    snap = sub.add_parser("snapshot", help="Freeze public market data; no social comments")
    snap.add_argument("slug")
    snap.add_argument("--rumour", default="")
    snap.add_argument("--comments", action="store_true", help="Read public comments for this selected market")
    snap.add_argument("--out", type=Path, required=True)
    proof = sub.add_parser("verify", help="Check signature, fingerprint and graph export")
    proof.add_argument("run", type=Path)
    proof.add_argument("--trusted-key")
    inspect = sub.add_parser("query", help="Run Cypher against a cartridge (CLI is a trusted local editor)")
    inspect.add_argument("store", type=Path)
    inspect.add_argument("statement")
    mcp = sub.add_parser("mcp", help="Read-only forensics tools over MCP stdio")
    mcp.add_argument("run", type=Path)
    settle=sub.add_parser('resolve',help='Read the public settled outcome and score a genuine run')
    settle.add_argument('run',type=Path)
    scores=sub.add_parser('calibrate',help='Summarize verified resolved runs without treating fixtures as evidence')
    scores.add_argument('runs',type=Path,nargs='+')
    scores.add_argument('--out',type=Path,default=Path('personas.lock.json'))
    stamp=sub.add_parser('timestamp',help='Publish ONLY a digest/signature/public key to Rekor')
    stamp.add_argument('run',type=Path)
    stamp.add_argument('--publish-hash',action='store_true',required=True,help='Explicit external-publication opt-in')
    protocol=sub.add_parser('evaluation-init',help='Seal an immutable prospective evaluation protocol')
    protocol.add_argument('specification',type=Path)
    protocol.add_argument('--out',type=Path,required=True)
    evaluation=sub.add_parser('evaluate',help='Compare preregistered, timestamped forecasts with market/control baselines')
    evaluation.add_argument('protocol',type=Path)
    evaluation.add_argument('runs',type=Path,nargs='*')
    evaluation.add_argument('--out',type=Path)
    args = parser.parse_args()
    if args.command == "web":
        from .server import serve
        serve(args.root, port=args.port, replay=args.replay)
    elif args.command == "fixtures":
        from .fixtures import build_fixtures
        build_fixtures(args.root / "artifacts")
    elif args.command == "snapshot":
        from .market import fetch_snapshot
        snapshot = fetch_snapshot(args.slug, args.rumour, include_comments=args.comments)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        print(json.dumps({"slug": snapshot["market"]["slug"], "snapshot_sha256": snapshot["snapshot_sha256"], "posts": len(snapshot["posts"]), "fetch_errors": snapshot["fetch_errors"]}))
    elif args.command == "verify":
        from .graph import Graph
        from .proof import verify
        if (args.run/'run.rl').exists():
            graph = Graph(args.run / "run.rl", read_only=True)
            try:
                result = verify(args.run, graph_predictions=graph.export(), trusted_key=args.trusted_key)
            finally:
                graph.close()
        else:
            result=verify(args.run,trusted_key=args.trusted_key)
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["valid"] else 1)
    elif args.command == "query":
        from .graph import Graph
        graph = Graph(args.store)
        try:
            print(json.dumps(graph.query(args.statement), indent=2))
        finally:
            graph.close()
    elif args.command == "mcp":
        from .forensics import run_stdio
        run_stdio(args.run)
    elif args.command=='resolve':
        from .scoring import resolve
        print(json.dumps(resolve(args.run),indent=2))
    elif args.command=='calibrate':
        from .scoring import calibration
        report=calibration(args.runs)
        args.out.write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report,indent=2))
    elif args.command=='timestamp':
        from .timestamp import publish
        print(json.dumps(publish(args.run),indent=2))
    elif args.command=='evaluation-init':
        from .evaluation import create_protocol
        print(json.dumps(create_protocol(json.loads(args.specification.read_text(encoding='utf-8')),args.out),indent=2))
    elif args.command=='evaluate':
        from .evaluation import evaluate
        from .storage import write_json
        report=evaluate(args.protocol,args.runs)
        write_json(args.out or args.protocol/'report.json',report)
        print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
