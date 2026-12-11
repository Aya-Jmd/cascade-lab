from __future__ import annotations

import argparse
import json
from pathlib import Path


def _sandbase_client(root, *, free_calls=100):
    from .sandbase import SandBase, stored_key
    key = stored_key(root)
    if not key:
        raise ValueError('No SandBase key found (SANDBASE_API_KEY, .secrets/sandbase.json or .secrets/sandbase-api-key.txt)')
    config_path = Path(root) / '.secrets/sandbase.json'
    cap = free_calls
    if config_path.exists():
        try:
            cap = int(json.loads(config_path.read_text(encoding='utf-8')).get('free_calls', free_calls))
        except (ValueError, OSError):
            pass
    return SandBase(root, key, free_calls=cap)


def main():
    parser = argparse.ArgumentParser(description="Cascade Lab / Relate + Antinuous + SandBase")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project root containing artifacts/")
    sub = parser.add_subparsers(dest="command", required=True)
    web = sub.add_parser("web", help="Start the local research workspace")
    web.add_argument("--replay", action="store_true", help="Disable network operations")
    web.add_argument("--port", type=int, default=5173)
    demo = sub.add_parser("demo", help="Offline, no key: check the 20 published predictions and measure hidden influence")
    demo.add_argument("--bet", default="ucl-aek1-gal-2026-12-08-gal", help="Prediction to show in detail")
    sub.add_parser("fixtures", help="Build explicitly synthetic offline example cartridges")
    snap = sub.add_parser("snapshot", help="Freeze public market data; optional X/comments")
    snap.add_argument("slug")
    snap.add_argument("--rumour", default="")
    snap.add_argument("--comments", action="store_true", help="Read public comments for this selected market")
    snap.add_argument("--x", action="store_true", help="Read X/Twitter posts via SandBase for this selected market")
    snap.add_argument("--news", action="store_true", help="Read public news and newsletter RSS headlines")
    snap.add_argument("--web", action="store_true", help="Read Tavily/Exa web/newsletter search via SandBase")
    snap.add_argument("--x-query", default=None, help="Explicit X/Twitter search query")
    snap.add_argument("--provider", choices=["auto", "gamma", "sandbase"], default="auto")
    snap.add_argument("--out", type=Path, required=True)
    run_cmd = sub.add_parser("run", help="Run 40-persona SWARM + judge forecast into a Relate cartridge")
    run_cmd.add_argument("target", help="Market slug/URL or path to an existing frozen snapshot.json")
    run_cmd.add_argument("--provider", choices=["sandbase", "antinuous"], default="sandbase")
    run_cmd.add_argument("--model", default=None, help="Persona model ID")
    run_cmd.add_argument("--judge-model", default=None, help="Judge model ID")
    run_cmd.add_argument("--model-roster", default=None, help="JSON object or path mapping p01..p10/archetype to SandBase model IDs")
    run_cmd.add_argument("--rumour", default="")
    run_cmd.add_argument("--x", action="store_true", help="Include X/Twitter search posts via SandBase")
    run_cmd.add_argument("--news", action=argparse.BooleanOptionalAction, default=True, help="Include public news and newsletter RSS spots (default: enabled)")
    run_cmd.add_argument("--web", action="store_true", help="Include SandBase Tavily/Exa web/newsletter search")
    run_cmd.add_argument("--comments", action="store_true", help="Include public Polymarket comments")
    run_cmd.add_argument("--run-id", default=None)
    run_cmd.add_argument("--out", type=Path, required=True)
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
    prep=sub.add_parser('predictions-prepare',help='Prepare a prospective market selection through SandBase')
    prep.add_argument('--date',default=None,help='Target date YYYY-MM-DD (Paris time)')
    prep.add_argument('--rolling16',action='store_true',help='Rolling window from 16:00 today to 16:00 tomorrow (Paris time)')
    prep.add_argument('--limit',type=int,default=20)
    prep.add_argument('--provider',choices=['sandbase','antinuous'],default='sandbase')
    prep.add_argument('--model',default=None)
    prep.add_argument('--judge-model',default=None)
    prep.add_argument('--model-roster',default=None)
    prep.add_argument('--x',action='store_true',help='Also capture X/Twitter posts through SandBase')
    prep.add_argument('--news',action=argparse.BooleanOptionalAction,default=True,help='Capture public news and newsletter RSS (on by default)')
    prep.add_argument('--web',action='store_true',help='Also capture Tavily/Exa web search through SandBase')
    prep.add_argument('--comments',action='store_true')
    batch_run=sub.add_parser('predictions-run',help='Run a prepared batch with SandBase or Antinuous')
    batch_run.add_argument('batch_id')
    batch_run.add_argument('--publish-hash',action='store_true')
    batch_run.add_argument('--local-only',action='store_true')
    batch_run.add_argument('--confirm-allowance',action='store_true',required=True)
    batch=sub.add_parser('predictions-check',help='Check batch results without new AI forecasts')
    batch.add_argument('date')
    batch.add_argument('--source',choices=['auto','gamma','sandbase'],default='auto',help='Resolution source (auto uses SandBase if available, otherwise public Polymarket Gamma)')
    batch.add_argument('--require-public-timestamp',action='store_true')
    connect=sub.add_parser('sandbase-connect',help='Configure SandBase locally; the key is typed hidden')
    connect.add_argument('--free-calls',type=int,required=True)
    connect.add_argument('--from-file',type=Path,default=None,help='Read the key from an existing local file')
    args = parser.parse_args()
    if args.command=='sandbase-connect':
        import getpass
        from .sandbase import SandBase
        from .storage import write_json
        if args.from_file:
            key = [l.strip() for l in args.from_file.read_text(encoding='utf-8').splitlines() if l.strip()][0]
        else:
            key=getpass.getpass('SandBase key (hidden): ')
        client=SandBase(args.root,key,free_calls=args.free_calls)
        write_json(args.root/'.secrets/sandbase.json',{'api_key':key,'free_calls':args.free_calls})
        print(json.dumps(client.status(),ensure_ascii=False))
    elif args.command=='predictions-prepare':
        from .prediction_batch import prepare, rolling_window
        client = _sandbase_client(args.root)
        window = rolling_window() if args.rolling16 else None
        if not args.rolling16 and not args.date:
            raise ValueError('Use --rolling16 or --date YYYY-MM-DD')
        roster = None
        if args.model_roster:
            p = Path(args.model_roster)
            roster = json.loads(p.read_text(encoding='utf-8')) if p.exists() else json.loads(args.model_roster)
        state = prepare(
            args.root, client, args.date, window=window, limit=args.limit,
            provider=args.provider, model=args.model, judge_model=args.judge_model,
            model_roster=roster, include_x=args.x, include_news=args.news, include_web=args.web, include_comments=args.comments,
        )
        print(json.dumps({'id': state['id'], 'provider': state['provider'], 'models': state['models'], 'markets': len(state['markets']), 'protocol_sha256': state['protocol_sha256']}, ensure_ascii=False, indent=2))
    elif args.command=='predictions-run':
        import time
        from .server import Application
        app = Application(args.root)
        if not app.sandbase:
            app.sandbase = _sandbase_client(args.root)
        app.batch_runner.start(args.batch_id, publish_hashes=args.publish_hash, included_allowance_confirmed=args.confirm_allowance, local_only=args.local_only)
        last_msg = ''
        batch_file = args.root / 'PREDICTIONS' / args.batch_id / 'batch.json'
        while app.batch_runner.thread and app.batch_runner.thread.is_alive():
            try:
                cur = json.loads(batch_file.read_text(encoding='utf-8'))
                if cur.get('message') != last_msg:
                    last_msg = cur.get('message', '')
                    done_n = sum(m['state'] == 'complete' for m in cur.get('markets', []))
                    print(f"[{done_n}/{len(cur.get('markets', []))}] {last_msg}", flush=True)
            except (ValueError, OSError):
                pass
            time.sleep(5)
        state = json.loads(batch_file.read_text(encoding='utf-8'))
        print(json.dumps({'id': state['id'], 'state': state['state'], 'message': state['message'], 'complete': sum(m['state'] == 'complete' for m in state['markets']), 'total': len(state['markets'])}, ensure_ascii=False, indent=2))
    elif args.command=='predictions-check':
        from .prediction_batch import check_results
        from .sandbase import stored_key
        if args.source == 'gamma':
            client = None
        elif args.source == 'sandbase':
            client = _sandbase_client(args.root)
        else:
            client = _sandbase_client(args.root) if stored_key(args.root) else None
        print(json.dumps(check_results(args.root,args.date,client=client,source=args.source,require_public_timestamp=args.require_public_timestamp),ensure_ascii=False,indent=2))
    elif args.command == "demo":
        from .demo import run
        raise SystemExit(run(args.root, args.bet))
    elif args.command == "web":
        from .server import serve
        serve(args.root, port=args.port, replay=args.replay)
    elif args.command == "fixtures":
        from .fixtures import build_fixtures
        build_fixtures(args.root / "artifacts")
    elif args.command == "snapshot":
        from .market import fetch_snapshot
        sb = _sandbase_client(args.root) if (args.provider == 'sandbase' or (args.provider == 'auto' and args.x)) else None
        if args.provider == 'sandbase':
            snapshot = sb.snapshot(args.slug, args.rumour, include_x=args.x, x_query=args.x_query, include_news=args.news, include_web=args.web, include_comments=args.comments, include_market_dynamics=True)
        else:
            snapshot = fetch_snapshot(args.slug, args.rumour, include_comments=args.comments, sandbase_client=sb, include_x=args.x, x_query=args.x_query, include_news=args.news, include_web=args.web)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        print(json.dumps({"slug": snapshot["market"]["slug"], "snapshot_sha256": snapshot["snapshot_sha256"], "posts": len(snapshot["posts"]), "fetch_errors": snapshot["fetch_errors"]}))
    elif args.command == "run":
        import secrets
        from .engine import orchestrate, persist_run
        from .market import fetch_snapshot
        from .models import fingerprint
        from .prediction_batch import dossier
        target_path = Path(args.target)
        if target_path.exists() and target_path.is_file():
            snapshot = json.loads(target_path.read_text(encoding="utf-8"))
            if fingerprint({k: v for k, v in snapshot.items() if k != "snapshot_sha256"}) != snapshot["snapshot_sha256"]:
                raise ValueError("Frozen snapshot fingerprint mismatch")
        else:
            sb = _sandbase_client(args.root) if (args.provider == "sandbase" or args.x or args.web) else None
            if sb and args.provider == "sandbase":
                snapshot = sb.snapshot(args.target, args.rumour, include_x=args.x, include_news=args.news, include_web=args.web, include_comments=args.comments, include_market_dynamics=True)
            else:
                snapshot = fetch_snapshot(args.target, args.rumour, include_comments=args.comments, sandbase_client=sb, include_x=args.x, include_news=args.news, include_web=args.web)
        run_id = args.run_id or ("run-" + secrets.token_hex(6))
        cache_dir = args.root / "data/provider-calls" / run_id
        roster = None
        if args.model_roster:
            rp = Path(args.model_roster)
            roster = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else json.loads(args.model_roster)
        if args.provider == "sandbase":
            from .sandbase_provider import DEFAULT_SANDBASE_MODEL, SandBaseLLMClient, SandBaseProvider
            model = args.model or DEFAULT_SANDBASE_MODEL
            judge_model = args.judge_model or model
            provider = SandBaseProvider(SandBaseLLMClient(root=args.root), cache_dir=cache_dir, model_roster=roster, progress=lambda m: print(m, flush=True))
            provenance = "sandbase-live-uncalibrated"
            raw_meta = {"provider": "SandBase", "calls": provider.raw}
        else:
            from .antinuous import Antinuous
            from .native_provider import NativeProvider
            model = args.model or "deepseek-v4.1-flash-1017"
            judge_model = args.judge_model or model
            provider = NativeProvider(Antinuous(), cache_dir=cache_dir, progress=lambda m: print(m, flush=True))
            provenance = "antinuous-live-uncalibrated"
            raw_meta = {"provider": "Antinuous", "calls": provider.raw}
        rows, judge = orchestrate(snapshot, provider, model=model, judge_model=judge_model, model_roster=roster, on_progress=lambda m: print(m, flush=True))
        persist_run(args.out, snapshot, rows, judge, run_id=run_id, provenance=provenance, raw=raw_meta)
        summary = dossier(args.out)
        print(json.dumps({"run_id": run_id, "out": str(args.out), "judge": summary["judge"], "cohorts": summary["cohorts"]}, ensure_ascii=False, indent=2))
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
