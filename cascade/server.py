from __future__ import annotations

import json
import mimetypes
import os
import re
import secrets
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse, parse_qs

from .antinuous import AgentIdentity, Antinuous, SwarmProvider, unpack
from .engine import orchestrate, persist_run
from .graph import Graph
from .market import fetch_snapshot, get_json, outcome, GAMMA
from .models import now
from .proof import verify


class Application:
    def __init__(self, root, replay=False):
        self.root = Path(root).resolve()
        self.replay = replay
        self.csrf = secrets.token_urlsafe(32)
        self.graph_lock = threading.RLock()
        self.identity = AgentIdentity()
        self.jobs = {}
        self.published_runs = None
        self.tools = []
        self.mapping = None
        self.model = ""
        self.judge_model = ""
        self.antinuous_runs = {}
        self.job_lock = threading.RLock()
        self.cancel_events = {}
        from .prediction_batch import BatchRunner
        from .sandbase import SandBase, stored_key
        from .sandbase_provider import DEFAULT_SANDBASE_MODEL
        self.batch_runner = BatchRunner(self)
        self.sandbase = None
        self.sandbase_models = []
        self.sandbase_model = DEFAULT_SANDBASE_MODEL
        self.sandbase_judge_model = DEFAULT_SANDBASE_MODEL
        self.active_provider = 'antinuous'
        config_path=self.root/'.secrets/sandbase.json'
        if stored_key(self.root):
            try:
                config=json.loads(config_path.read_text(encoding='utf-8')) if config_path.exists() else {}
                default_cap = 100 if (os.environ.get('SANDBASE_API_KEY') or (self.root/'.secrets/sandbase-api-key.txt').exists()) else 0
                self.sandbase=SandBase(self.root,free_calls=config.get('free_calls', default_cap))
                self.sandbase_model = config.get('persona_model', DEFAULT_SANDBASE_MODEL)
                self.sandbase_judge_model = config.get('judge_model', DEFAULT_SANDBASE_MODEL)
                self.active_provider = config.get('provider', 'sandbase')
            except (ValueError,OSError):
                pass
        for path in (self.root/'data/pending').glob('*/job.json'):
            job=json.loads(path.read_text(encoding='utf-8'))
            if re.fullmatch(r'run-[a-f0-9]{12}',job.get('id','')):
                if job['state'] in {'running','cancelling'}:
                    job.update(state='authentication_required',message='Server restarted; renew sign-in and resume saved results')
                self.jobs[job['id']]=job

    def runs(self):
        result = []
        for parent in [self.root / "artifacts", self.root / "data/runs"]:
            if parent.exists():
                for p in sorted(parent.iterdir()):
                    if not p.is_dir() or p.name.startswith('.'):
                        continue
                    if (p / "summary.json").exists():
                        result.append(json.loads((p / "summary.json").read_text(encoding="utf-8")))
        for path in sorted((self.root/'PREDICTIONS').glob('*/*/summary.json')):
            if any(part.startswith('.') for part in path.relative_to(self.root/'PREDICTIONS').parts):
                continue
            result.append(json.loads(path.read_text(encoding='utf-8')))
        # A fresh clone has no local originals, so list the public copies of the real predictions.
        titles = {r.get('title') for r in result}
        return [r['summary'] for r in self.published().values() if r['summary']['title'] not in titles] + result

    def published(self):
        """Real predictions committed under evidence/, read once and never modified."""
        with self.graph_lock:
            if self.published_runs is None:
                self.published_runs = {}
                index = self.root/'docs/graphs/index.json'
                for item in json.loads(index.read_text(encoding='utf-8')) if index.exists() else []:
                    store = self.root/item['store']
                    if not store.exists():
                        continue
                    graph = Graph(store, read_only=True)
                    try:
                        self.published_runs[item['id']] = {'directory': store.parent, 'summary': {
                            'id': item['id'], 'title': item['title'], 'provenance': item['provenance'],
                            'published': True, 'scorecard': graph.scorecard()}}
                    finally:
                        graph.close()
            return self.published_runs

    def run_snapshot(self, run_id):
        path = self.directory(run_id)/'snapshot.json'
        if path.exists():
            return json.loads(path.read_text(encoding='utf-8'))
        # Public copies omit the raw capture; the graph holds the frozen market fields.
        market = self.with_graph(run_id, lambda g: g.network())['market']
        return {'provenance': self.published()[run_id]['summary']['provenance'], 'snapshot_at': market['snapshot_at'],
                'market': {'slug': market['slug'], 'question': market['question'], 'yes_price': market['yes_price'],
                           'endDate': market['end_date'], 'closed': market['closed']}}

    def directory(self, run_id):
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,200}", run_id):
            raise ValueError("Invalid run id")
        for parent in [self.root / "artifacts", self.root / "data/runs"]:
            candidate = parent / run_id
            if (candidate / "summary.json").exists():
                return candidate
        for path in (self.root/'PREDICTIONS').glob('*/*/summary.json'):
            if any(part.startswith('.') for part in path.relative_to(self.root/'PREDICTIONS').parts):
                continue
            if json.loads(path.read_text(encoding='utf-8')).get('id')==run_id:
                return path.parent
        if run_id in self.published():
            return self.published()[run_id]['directory']
        raise FileNotFoundError("Run not found")

    def with_graph(self, run_id, fn):
        with self.graph_lock:
            graph = Graph(self.directory(run_id) / "run.rl", read_only=True)
            try:
                return fn(graph)
            finally:
                graph.close()

    def connected(self):
        return bool(os.environ.get("ANTINUOUS_ACCESS_TOKEN") or (self.identity.token and time.time()<self.identity.expires_at-10))

    def swarm_roster(self):
        from .sandbase_provider import DEFAULT_SWARM_ROSTER
        path = self.root / 'data/swarm-roster.json'
        if path.exists():
            try:
                value = json.loads(path.read_text(encoding='utf-8'))
                if isinstance(value, dict) and isinstance(value.get('model_roster'), dict):
                    return {
                        'persona_default': str(value.get('persona_default') or DEFAULT_SWARM_ROSTER['persona_default']),
                        'judge': str(value.get('judge') or DEFAULT_SWARM_ROSTER['judge']),
                        'model_roster': {str(k): str(v) for k, v in value['model_roster'].items() if str(v).strip()},
                    }
            except (ValueError, OSError):
                pass
        return DEFAULT_SWARM_ROSTER

    def snapshot(self, slug, rumour='', *, include_comments=False, include_x=False, include_news=False, include_web=False, x_query=None):
        if self.sandbase:
            return self.sandbase.snapshot(slug, rumour, include_x=include_x, x_query=x_query, include_news=include_news, include_web=include_web, include_comments=include_comments, include_market_dynamics=True)
        return fetch_snapshot(slug, rumour, include_comments=include_comments, include_x=include_x, x_query=x_query, include_news=include_news, include_web=include_web)

    def evaluation_reports(self):
        reports=[]
        paths=sorted((self.root/'data/evaluations').glob('*/report.json'), key=lambda p:p.stat().st_mtime, reverse=True)
        for path in paths[:20]:
            try:
                if path.stat().st_size > 2_000_000:
                    raise ValueError('Report exceeds the display limit')
                report=json.loads(path.read_text(encoding='utf-8'))
                required={'schema_version','status','primary','planned_markets','eligible_markets','independent_event_groups','missing_markets','excluded','comparisons_vs_market','reliability_bins','limitations'}
                if not isinstance(report,dict) or not required.issubset(report) or report['schema_version']!=1:
                    raise ValueError('Incomplete evaluation report')
                if any(not isinstance(report[k],list) for k in ['missing_markets','excluded','reliability_bins','limitations']) or not isinstance(report['comparisons_vs_market'],dict):
                    raise ValueError('Invalid evaluation report collections')
                reports.append({'id':path.parent.name,'report':report})
            except (ValueError,OSError):
                reports.append({'id':path.parent.name,'error':'Report could not be read; inspect the local evaluation output'})
        return reports

    def cancel_job(self, job_id):
        with self.job_lock:
            if job_id not in self.jobs or self.jobs[job_id]['state'] != 'running' or job_id not in self.cancel_events:
                raise ValueError('No running experiment with that ID')
            self.cancel_events[job_id].set()
            self.jobs[job_id].update(state='cancelling',message='Stopping owned requests; completed answers stay cached')
            self.save_job(self.jobs[job_id])
            return self.jobs[job_id]

    def save_job(self,job):
        with self.job_lock:
            path=self.root/'data/pending'/job['id']/'job.json'
            path.parent.mkdir(parents=True,exist_ok=True)
            temp=path.with_suffix('.tmp')
            temp.write_text(json.dumps(job,indent=2),encoding='utf-8')
            temp.replace(path)

    def start_job(self, data):
        if self.replay:
            raise ValueError("Offline replay mode disables network operations")
        if self.batch_runner.thread and self.batch_runner.thread.is_alive():
            raise ValueError('A forecast batch is already running')
        provider_kind = data.get("provider") or self.active_provider
        if provider_kind not in {"antinuous", "sandbase"}:
            raise ValueError("Unsupported provider")
        if provider_kind == "antinuous":
            if not self.mapping or not self.connected():
                raise ValueError("Connect Antinuous and configure its discovered tools first")
            persona_model = self.model
            judge_model = self.judge_model
        else:
            if not self.sandbase:
                raise ValueError("Configure SandBase API key first")
            persona_model = data.get("model") or self.sandbase_model
            judge_model = data.get("judge_model") or self.sandbase_judge_model
            if not persona_model or not judge_model:
                raise ValueError("Choose SandBase persona and judge model identifiers")
        if not data.get("experimental_acknowledged"):
            raise ValueError("Acknowledge that the model assignments have not been calibrated")
        with self.job_lock:
            if self.batch_runner.thread and self.batch_runner.thread.is_alive():
                raise ValueError('A forecast batch is already running')
            if any(j['state'] in {'running','cancelling'} for j in self.jobs.values()):
                raise ValueError('A live experiment is already running; wait before starting another')
            if data.get('resume_id'):
                job_id=data['resume_id']
                if job_id not in self.jobs or self.jobs[job_id]['state']=='complete':
                    raise ValueError('No interrupted experiment with that id')
                job=self.jobs[job_id]
                provider_kind = job.get('provider', 'antinuous')
                job.update(state='running',message='Resuming the frozen snapshot and completed persona results')
            else:
                job_id = "run-" + secrets.token_hex(6)
                job={"id":job_id,"created_at":now(),"state":"running","message":"Freezing public market snapshot","events":[],
                     "provider":provider_kind,"models":{"persona":persona_model,"judge":judge_model},
                     "model_roster":data.get("model_roster") if isinstance(data.get("model_roster"), dict) else None,"completed_slots":[]}
                self.jobs[job_id]=job
            self.save_job(job)
            cancellation=threading.Event()
            self.cancel_events[job_id]=cancellation
        def work():
            job = self.jobs[job_id]
            def progress(message):
                with self.job_lock:
                    job["message"] = message
                    job["events"].append({"at": now(), "message": message})
                    if re.fullmatch(r'(control|networked) round [0-3]: p[0-9]{2} complete',message) and message not in job['completed_slots']:
                        job['completed_slots'].append(message)
                    job['completed_personas']=len(job['completed_slots'])
                    self.save_job(job)
            try:
                snapshot_path=self.root/'data/pending'/job_id/'snapshot.json'
                if snapshot_path.exists():
                    snapshot=json.loads(snapshot_path.read_text(encoding='utf-8'))
                    from .models import fingerprint
                    if fingerprint({k:v for k,v in snapshot.items() if k!='snapshot_sha256'})!=snapshot['snapshot_sha256']:
                        raise ValueError('Saved snapshot fingerprint does not match')
                elif data.get('snapshot_run_id'):
                    source_snap = self.directory(data['snapshot_run_id']) / 'snapshot.json'
                    snapshot = json.loads(source_snap.read_text(encoding='utf-8'))
                    from .models import fingerprint
                    if fingerprint({k:v for k,v in snapshot.items() if k!='snapshot_sha256'})!=snapshot['snapshot_sha256']:
                        raise ValueError('Source snapshot fingerprint does not match')
                    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
                    snapshot_path.write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
                else:
                    snapshot = self.snapshot(
                        data["slug"],
                        data.get("rumour", ""),
                        include_comments=data.get("include_comments") is True,
                        include_x=data.get("include_x") is True,
                        include_news=data.get("include_news") is not False,
                        include_web=data.get("include_web") is True,
                        x_query=data.get("x_query"),
                    )
                    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
                    snapshot_path.write_text(json.dumps(snapshot,indent=2),encoding='utf-8')
                if job.get('provider', 'antinuous') == 'sandbase':
                    from .sandbase_provider import SandBaseLLMClient, SandBaseProvider
                    provider = SandBaseProvider(SandBaseLLMClient(root=self.root), progress=progress, cache_dir=self.root / "data/provider-calls" / job_id, cancel_event=cancellation, model_roster=job.get('model_roster'))
                    provenance = "sandbase-live-uncalibrated"
                    raw_payload = {"provider": "SandBase", "calls": provider.raw}
                else:
                    client = Antinuous(self.identity.access_token)
                    if self.mapping.get("kind") == "native":
                        from .native_provider import NativeProvider
                        provider = NativeProvider(client, progress=progress, cache_dir=self.root / "data/provider-calls" / job_id, cancel_event=cancellation)
                    else:
                        if cancellation.is_set():
                            from .native_provider import RunCancelled
                            raise RunCancelled('Research cancelled')
                        provider = SwarmProvider(client, self.mapping)
                    provenance = "antinuous-live-uncalibrated"
                    raw_payload = {"provider": "Antinuous", "calls": provider.raw}
                rows, judge = orchestrate(snapshot, provider, model=job['models']['persona'], judge_model=job['models']['judge'], model_roster=job.get('model_roster'), on_progress=progress)
                if cancellation.is_set():
                    from .native_provider import RunCancelled
                    raise RunCancelled('Research cancelled before final persistence')
                progress("Writing Relate cartridge and signing graph export")
                persist_run(self.root / "data/runs" / job_id, snapshot, rows, judge, run_id=job_id, provenance=provenance, raw=raw_payload)
                job.update(state="complete", message="Run complete", run_id=job_id)
            except Exception as e:
                from .native_provider import RunCancelled
                job.update(state='cancelled' if isinstance(e,RunCancelled) else 'authentication_required' if 'HTTP 401' in str(e) else 'failed',message=str(e))
            finally:
                self.save_job(job)
        threading.Thread(target=work, daemon=True).start()
        return self.jobs[job_id]


def serve(root, *, host="127.0.0.1", port=5173, replay=False):
    app = Application(root, replay=replay)
    web = Path(__file__).parent / "web"

    class Handler(BaseHTTPRequestHandler):
        server_version = "CascadeLab/0.1"

        def log_message(self, format, *args):
            # Authentication fields and user input are never logged.
            pass

        def send(self, status, data, content_type="application/json"):
            payload = json.dumps(data, allow_nan=False).encode() if content_type == "application/json" else data
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
            self.end_headers()
            self.wfile.write(payload)

        def allowed_host(self):
            return self.headers.get("Host", "") in {f"127.0.0.1:{port}", f"localhost:{port}"}

        def do_GET(self):
            if not self.allowed_host():
                return self.send(403, {"error": "Localhost access only"})
            path = unquote(urlparse(self.path).path)
            try:
                if path == "/api/state":
                    return self.send(200, {
                        "csrf": app.csrf,
                        "replay": app.replay,
                        "connected": app.connected(),
                        "configured": bool(app.mapping),
                        "active_provider": app.active_provider,
                        "sandbase": app.sandbase.status() if app.sandbase else {"configured": False},
                        "sandbase_models": {"persona": app.sandbase_model, "judge": app.sandbase_judge_model},
                        "default_swarm_roster": app.swarm_roster(),
                        "runs": app.runs(),
                        "jobs": list(app.jobs.values()),
                        "models": {"persona": app.model, "judge": app.judge_model},
                    })
                if path == '/api/evaluations':
                    return self.send(200, {'reports':app.evaluation_reports()})
                if path == "/oauth/callback":
                    if app.replay:
                        raise ValueError("Offline replay disables OAuth")
                    params = {key: values[0] for key, values in parse_qs(urlparse(self.path).query).items()}
                    app.identity.oauth_complete(params)
                    return self.send(200, b'<!doctype html><html lang="en"><meta charset="utf-8"><title>Cascade Lab authorization</title><body><h1>Antinuous authorization received.</h1><p>Return to Cascade Lab to discover and verify the MCP connection.</p><a href="/">Open workspace</a></body></html>', "text/html; charset=utf-8")
                parts = path.strip("/").split("/")
                if len(parts) == 3 and parts[:2] == ["api", "runs"]:
                    run_id = parts[2]
                    snapshot = app.run_snapshot(run_id)
                    return self.send(200, app.with_graph(run_id, lambda g: {"snapshot": snapshot, "scorecard": g.scorecard(), "evidence_audit": g.evidence_audit(), "graph": g.network(), "rankings": g.rankings(), "proof": verify(app.directory(run_id), graph_predictions=g.export())}))
                if len(parts) == 4 and parts[:2] == ["api", "download"]:
                    run_id, name = parts[2:]
                    if name not in {"run.rl", "snapshot.json", "predictions.json", "proof.json", "antinuous.json", "decisions.json", "rekor.json", "rekor-log-key.pem"}:
                        raise FileNotFoundError()
                    return self.send(200, (app.directory(run_id) / name).read_bytes(), "application/octet-stream")
                if path == '/api/sandbase/models':
                    if app.replay:
                        raise ValueError('Offline replay disables network operations')
                    from .sandbase_provider import SUGGESTED_SANDBASE_MODELS, SandBaseLLMClient
                    if not app.sandbase:
                        return self.send(200, {'models': [{'id': m} for m in SUGGESTED_SANDBASE_MODELS], 'suggested': SUGGESTED_SANDBASE_MODELS, 'live': False})
                    if not app.sandbase_models:
                        app.sandbase_models = SandBaseLLMClient(key=app.sandbase.key).models()
                    return self.send(200, {'models': app.sandbase_models, 'suggested': SUGGESTED_SANDBASE_MODELS, 'live': True})
                if path == '/api/prediction-batches':
                    from .prediction_batch import inspect_batches
                    return self.send(200,{'batches':inspect_batches(app.root),'sandbase':app.sandbase.status() if app.sandbase else {'configured':False}})
                if path.startswith('/api/prediction-batches/graph/'):
                    batch_id = path.removeprefix('/api/prediction-batches/graph/').strip('/')
                    from .prediction_batch import batch_graph, validate_batch_id
                    return self.send(200, batch_graph(app.root / 'PREDICTIONS' / validate_batch_id(batch_id)))
                if path.startswith('/api/prediction-batches/file/'):
                    _,_,_,_,day,slug,name=path.split('/')
                    from .prediction_batch import validate_batch_id
                    validate_batch_id(day)
                    from .models import slug_from_input
                    slug_from_input(slug)
                    if name not in {'graph.svg','README.md','predictions.json','proof.json','run.rl','summary.json'}:raise FileNotFoundError()
                    return self.send(200,(app.root/'PREDICTIONS'/day/slug/name).read_bytes(),'image/svg+xml' if name=='graph.svg' else 'application/octet-stream')
                if path == "/api/jobs":
                    return self.send(200, list(app.jobs.values()))
                asset = (web / path.lstrip("/")).resolve()
                if not asset.is_relative_to(web.resolve()):
                    return self.send(403, {"error": "Invalid path"})
                if path == "/" or (not asset.exists() and "." not in Path(path).name):
                    asset = web / "index.html"
                return self.send(200, asset.read_bytes(), mimetypes.guess_type(asset)[0] or "application/octet-stream")
            except FileNotFoundError:
                self.send(404, {"error": "Not found"})
            except Exception as e:
                self.send(400, {"error": str(e)})

        def do_POST(self):
            expected = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
            if not self.allowed_host() or self.headers.get("Origin", "") not in expected or self.headers.get("X-Cascade-Token") != app.csrf:
                return self.send(403, {"error": "Invalid request origin or session token"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2_000_000:
                    raise ValueError("Request body must be 1 byte to 2 MB")
                data = json.loads(self.rfile.read(length))
                if not isinstance(data,dict):
                    raise ValueError('Request body must be a JSON object')
                path = urlparse(self.path).path
                if path == "/api/trace":
                    return self.send(200, app.with_graph(data["run_id"], lambda g: g.trace(str(data["question"])[:1000])))
                if path == "/api/verify":
                    run_id = data["run_id"]
                    result = app.with_graph(run_id, lambda g: verify(app.directory(run_id), graph_predictions=g.export()))
                    if "candidate" in data:
                        import base64, hashlib
                        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
                        proof = json.loads((app.directory(run_id) / "proof.json").read_text(encoding="utf-8"))
                        candidate = data["candidate"].encode("utf-8")
                        result["hash_valid"] = hashlib.sha256(candidate).hexdigest() == proof["sha256"]
                        try:
                            Ed25519PublicKey.from_public_bytes(base64.b64decode(proof["public_key"])).verify(base64.b64decode(proof["signature"]), candidate)
                            result["signature_valid"] = True
                        except Exception:
                            result["signature_valid"] = False
                        result["valid"] = result["hash_valid"] and result["signature_valid"] and result["graph_match"]
                        result['graph_match']=result['graph_match'] and result['hash_valid']
                        if not result['hash_valid']:
                            result['public_timestamp_verified']=False
                            result['timestamp']={'verified':False,'reason':'Candidate differs from the original logged digest'}
                    return self.send(200, result)
                if app.replay:
                    raise ValueError("Offline replay disables all network operations")
                if path == '/api/sandbase/configure':
                    from .sandbase import SandBase
                    from .sandbase_provider import DEFAULT_SANDBASE_MODEL
                    from .storage import write_json
                    if data.get('free_allowance_confirmed') is not True and not (app.sandbase and data.get('api_key') is None and 'free_calls' not in data):
                        raise ValueError('Confirm the free quota in SandBase Console')
                    free_calls = int(data.get('free_calls', app.sandbase.free_calls if app.sandbase else 0))
                    app.sandbase = SandBase(app.root, data.get('api_key') or (app.sandbase.key if app.sandbase else None), free_calls=free_calls)
                    if data.get('persona_model'):
                        app.sandbase_model = str(data['persona_model']).strip()
                    if data.get('judge_model'):
                        app.sandbase_judge_model = str(data['judge_model']).strip()
                    if data.get('provider') in {'antinuous', 'sandbase'}:
                        app.active_provider = data['provider']
                    if data.get('persist') is True:
                        write_json(app.root/'.secrets/sandbase.json', {
                            'api_key': app.sandbase.key,
                            'free_calls': app.sandbase.free_calls,
                            'persona_model': app.sandbase_model or DEFAULT_SANDBASE_MODEL,
                            'judge_model': app.sandbase_judge_model or DEFAULT_SANDBASE_MODEL,
                            'provider': app.active_provider,
                        })
                    return self.send(200, {**app.sandbase.status(), 'provider': app.active_provider, 'models': {'persona': app.sandbase_model, 'judge': app.sandbase_judge_model}})
                if path == '/api/prediction-batches/prepare':
                    from .prediction_batch import prepare, rolling_window
                    if not app.sandbase:raise ValueError('Connect SandBase before selecting markets')
                    provider_kind = data.get('provider') or ('sandbase' if app.active_provider == 'sandbase' or not (app.mapping and app.connected()) else 'antinuous')
                    if provider_kind == 'antinuous':
                        if not app.model or not app.judge_model or app.judge_model=='auto':raise ValueError('Configure two exact models in Connections, not the auto alias')
                        p_model, j_model = app.model, app.judge_model
                    else:
                        p_model = data.get('persona_model') or app.sandbase_model
                        j_model = data.get('judge_model') or app.sandbase_judge_model
                        if not p_model or not j_model:
                            raise ValueError('Configure the SandBase models in Connections')
                    window = rolling_window() if data.get('mode') == 'rolling16' else None
                    day = None if window is not None else data['date']
                    return self.send(200, prepare(
                        app.root, app.sandbase, day, window=window, limit=int(data.get('limit', 20)),
                        provider=provider_kind, model=p_model, judge_model=j_model,
                        model_roster=data.get('model_roster') if isinstance(data.get('model_roster'), dict) else None,
                        include_x=bool(data.get('include_x', True)),
                        include_news=bool(data.get('include_news', True)),
                        include_web=bool(data.get('include_web', False)),
                        include_comments=bool(data.get('include_comments', False)),
                    ))
                if path == '/api/prediction-batches/start':
                    if not app.sandbase:raise ValueError('Connect SandBase')
                    return self.send(202, app.batch_runner.start(
                        data['date'],
                        publish_hashes=bool(data.get('publish_hashes')),
                        included_allowance_confirmed=bool(data.get('included_allowance_confirmed')),
                        local_only=bool(data.get('local_only')),
                    ))
                if path == '/api/prediction-batches/cancel':
                    app.batch_runner.cancel.set()
                    return self.send(200,{'state':'cancellation-requested'})
                if path == '/api/prediction-batches/check':
                    from .prediction_batch import check_results
                    source = str(data.get('source') or 'auto')
                    if source not in {'auto', 'gamma', 'sandbase'}:
                        raise ValueError('Invalid resolution source')
                    if source == 'sandbase' and not app.sandbase:
                        raise ValueError('Connect SandBase before checking results')
                    if app.batch_runner.thread and app.batch_runner.thread.is_alive():raise ValueError('Wait for the batch to finish')
                    return self.send(200, check_results(
                        app.root, data['date'], client=None if source == 'gamma' else app.sandbase,
                        source=source,
                        require_public_timestamp=bool(data.get('require_public_timestamp', False)),
                    ))
                if path == "/api/connect/start":
                    return self.send(200, app.identity.start(str(data["email"])))
                if path == "/api/connect/oauth":
                    config_path = app.root / "data/oauth-client.json"
                    public_client = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
                    result = app.identity.oauth_start(f"http://127.0.0.1:{port}/oauth/callback", client_id=public_client.get("client_id"))
                    config_path.parent.mkdir(parents=True, exist_ok=True)
                    config_path.write_text(json.dumps({"client_id": app.identity.oauth["client_id"]}), encoding="utf-8")
                    return self.send(200, result)
                if path == "/api/connect/complete":
                    app.identity.complete(str(data["code"]))
                    app.tools = Antinuous(app.identity.access_token).tools()
                    return self.send(200, {"connected": True, "tools": app.tools})
                if path == "/api/connect/discover":
                    app.tools = Antinuous(app.identity.access_token).tools()
                    return self.send(200, {"tools": app.tools})
                if path == "/api/connect/configure":
                    mapping = data["mapping"]
                    if mapping.get("kind") == "native":
                        names = {t["name"] for t in Antinuous(app.identity.access_token).tools()}
                        if not {"start_run", "wait_run_events", "read_thread", "stop_run"} <= names:
                            raise ValueError("Native run tools were not advertised")
                    else:
                        SwarmProvider(Antinuous(app.identity.access_token), mapping)
                    if not data.get("model") or not data.get("judge_model"):
                        raise ValueError("Choose explicit persona and judge model identifiers")
                    app.mapping, app.model, app.judge_model = mapping, data["model"], data["judge_model"]
                    return self.send(200, {"configured": True})
                if path == "/api/antinuous/call":
                    name, arguments = data["tool"], data.get("arguments", {})
                    if name not in {"start_run", "wait_run_events", "read_thread", "stop_run"}:
                        raise ValueError("Only project research-run tools are allowed")
                    if name == "start_run":
                        if not str(arguments.get("request_id", "")).startswith("cascade-"):
                            raise ValueError("Project requests require a cascade- idempotency key")
                        arguments["prompt"] = ("Project boundary: use only the supplied public or synthetic evidence. Do not browse social platforms or use account integrations, GPU jobs, pools, payments, subscriptions, messages to people, or external writes. Keep this a minimal bounded research response.\n" + arguments["prompt"])
                    elif arguments.get("thread_ref") not in app.antinuous_runs:
                        raise ValueError("Only threads created by this project session may be read or stopped")
                    client = Antinuous(app.identity.access_token)
                    result = client.rpc("tools/call", {"name": name, "arguments": arguments})
                    if name == "start_run" and not result.get("isError"):
                        started = unpack(result)
                        ref = started.get("threadRef") or started.get("thread_ref")
                        if ref:
                            app.antinuous_runs[ref] = started
                    return self.send(200, result)
                if path == "/api/snapshot":
                    snapshot = app.snapshot(
                        data["slug"],
                        data.get("rumour", ""),
                        include_comments=data.get("include_comments") is True,
                        include_x=data.get("include_x") is True,
                        include_news=data.get("include_news") is True,
                        include_web=data.get("include_web") is True,
                        x_query=data.get("x_query"),
                    )
                    target = app.root / "data/snapshots" / (snapshot["market"]["slug"] + ".json")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
                    return self.send(200, snapshot)
                if path == "/api/outcome":
                    if data["run_id"] in app.published():
                        raise ValueError("This published prediction is read-only. Its result, if settled, is already in the graph and in outcome.json")
                    snapshot = app.run_snapshot(data["run_id"])
                    if snapshot["provenance"] == "synthetic-fixture":
                        raise ValueError("Synthetic markets have no live Gamma outcome")
                    from .scoring import resolve
                    with app.graph_lock:
                        return self.send(200,resolve(app.directory(data['run_id']),client=app.sandbase))
                if path == "/api/run":
                    return self.send(202, app.start_job(data))
                if path == '/api/jobs/cancel':
                    return self.send(202, app.cancel_job(data['job_id']))
                self.send(404, {"error": "Unknown operation"})
            except (ValueError, KeyError, RuntimeError, FileNotFoundError) as e:
                self.send(400, {"error": str(e)})
            except Exception:
                traceback.print_exc()
                self.send(500, {"error": "Operation failed. Check the local server for details."})

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Cascade Lab: http://{host}:{port} ({'offline replay' if replay else 'local workspace'})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
