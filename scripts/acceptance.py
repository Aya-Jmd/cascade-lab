"""Exercise HTTP/replay boundaries and emit a reviewable validation report."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'output/acceptance.json')
    args=p.parse_args()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    cartridges={p:p.read_bytes() for p in (ROOT/'artifacts').rglob('*.rl')}
    process=subprocess.Popen([sys.executable,str(ROOT/'scripts/offline_guard.py'),'--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    results=[]
    def check(name,condition):
        if not condition: raise AssertionError(name)
        results.append({'check':name,'passed':True})
    def get(path):
        with urlopen(url+path,timeout=10) as r:return json.load(r)
    def post(path,data,*,origin=url,token=None):
        request=Request(url+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Origin':origin,'X-Cascade-Token':token or state['csrf']})
        try:
            with urlopen(request,timeout=10) as r:return r.status,json.load(r)
        except HTTPError as e:return e.code,json.load(e)
    try:
        deadline=time.monotonic()+10
        while True:
            try: state=get('/api/state');break
            except OSError:
                if time.monotonic()>deadline:raise
                time.sleep(.1)
        fixtures=[r for r in state['runs'] if r['provenance']=='synthetic-fixture']
        check('three synthetic cartridges discoverable',len(fixtures)==3)
        check('evaluation reports are readable without network',isinstance(get('/api/evaluations')['reports'],list))
        batch_state=get('/api/prediction-batches')
        check('forecast batches expose status without secrets',isinstance(batch_state['batches'],list) and 'api_key' not in json.dumps(batch_state))
        for r in fixtures:
            run=get('/api/runs/'+r['id'])
            check(r['id']+' graph and proof',len(run['graph']['nodes'])==40 and run['proof']['valid'])
            audit=run['evidence_audit']
            check(r['id']+' evidence audit',audit['final_decisions']==10 and audit['total_pairs']==45 and audit['with_seed_path']+audit['without_seed_path']==10 and 0<=audit['shared_seed_pairs']<=45)
            status,trace=post('/api/trace',{'run_id':r['id'],'question':'viral rumour sentiment'})
            check(r['id']+' trace',status==200 and len(trace['ids'])>0)
            status,proof=post('/api/verify',{'run_id':r['id'],'candidate':'tampered'})
            check(r['id']+' tamper rejected',status==200 and not proof['hash_valid'] and not proof['signature_valid'] and not proof['graph_match'] and not proof['public_timestamp_verified'])
        check('cross-site request blocked',post('/api/trace',{'run_id':'viral-fakeout','question':'x'},origin='https://evil.example')[0]==403)
        check('wrong session token blocked',post('/api/trace',{},token='wrong')[0]==403)
        for path,data in [('/api/snapshot',{'slug':'xi-jinping-out-before-2027'}),('/api/connect/start',{'email':'never-sent@example.org'}),('/api/connect/discover',{}),('/api/connect/oauth',{}),('/api/antinuous/call',{'tool':'start_run','arguments':{}}),('/api/run',{}),('/api/jobs/cancel',{'job_id':'never-started'}),('/api/sandbase/configure',{}),('/api/prediction-batches/prepare',{}),('/api/prediction-batches/start',{}),('/api/prediction-batches/cancel',{}),('/api/prediction-batches/check',{})]:
            status,body=post(path,data)
            check('offline disables '+path,status==400 and 'Offline replay' in body['error'])
        request={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'trace_influence','arguments':{'question':'viral rumour'}}}
        mcp=subprocess.run([sys.executable,'-m','cascade.cli','mcp',str(ROOT/'artifacts/viral-fakeout')],input=json.dumps(request)+'\n',capture_output=True,text=True,cwd=ROOT,timeout=10)
        answer=json.loads(mcp.stdout)
        check('read-only MCP stdio returns chain',mcp.returncode==0 and 'seed-' in answer['result']['content'][0]['text'])
        check('HTTP inspection and MCP preserve cartridge bytes',all(p.read_bytes()==original for p,original in cartridges.items()))
        files={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (ROOT/'artifacts').rglob('*') if f.is_file()}
        report={'checked_at_utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'python':sys.version.split()[0],'checks':results,'artifacts_sha256':files,'network_policy':'replay network endpoints denied before dispatch','live_antinuous':'not exercised by this offline test; see separate live evidence','public_timestamp':'not exercised on the three synthetic fixtures; see signed live evidence'}
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(f'{len(results)} acceptance checks passed. Report: {args.out}')
    finally:
        process.terminate();process.wait(timeout=10)


if __name__=='__main__':main()
