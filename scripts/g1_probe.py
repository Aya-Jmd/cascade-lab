"""Bounded Antinuous protocol probe. Data stays in ignored data/antinuous-probe/."""
import argparse
import json
import sys
from pathlib import Path
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cascade.engine import decision_prompt

BASE='http://127.0.0.1:5174'

def local_call(tool,arguments):
    with urlopen(BASE+'/api/state') as r:state=json.load(r)
    req=Request(BASE+'/api/antinuous/call',data=json.dumps({'tool':tool,'arguments':arguments}).encode(),headers={'Content-Type':'application/json','Origin':BASE,'X-Cascade-Token':state['csrf']})
    with urlopen(req,timeout=75) as r:return json.load(r)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['start','wait','read','stop'])
    p.add_argument('--model',default='auto')
    p.add_argument('--thread')
    p.add_argument('--run')
    p.add_argument('--after')
    args=p.parse_args()
    folder=ROOT/'data/antinuous-probe';folder.mkdir(parents=True,exist_ok=True)
    if args.action=='start':
        snapshot=json.loads((ROOT/'artifacts/viral-fakeout/snapshot.json').read_text(encoding='utf-8'))
        prompt=('This is a schema-integration probe with fictional input, not a real forecast. Do not delegate, browse, launch compute, create sheets, or change any files. Return ONLY the JSON array requested below, with exactly ten rows, no commentary. Keep each rationale to one sentence. The model field is the requested model alias, not a claim about runtime model introspection.\n'+decision_prompt(snapshot,'networked',1,[],args.model))
        arguments={'prompt':prompt,'model':args.model,'request_id':'cascade-g1-probe-20261204-'+args.model.replace('.','-')}
        tool='start_run'
    elif args.action=='wait':
        tool='wait_run_events';arguments={'thread_ref':args.thread,'run_ref':args.run,'wait_seconds':20}
        if args.after:arguments['after']=args.after
    elif args.action=='read':
        tool='read_thread';arguments={'thread_ref':args.thread}
    else:
        tool='stop_run';arguments={'thread_ref':args.thread,'run_ref':args.run}
    result=local_call(tool,arguments)
    (folder/(args.action+'.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True))

if __name__=='__main__':main()
