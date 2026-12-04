"""Validate real provider output on synthetic input; no forecast claim."""
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cascade.antinuous import unpack
from cascade.models import validate_rows
from cascade.native_provider import extract_answer

folder=ROOT/'data/antinuous-probe'
started=unpack(json.loads((folder/'start.json').read_text(encoding='utf-8')))
events=unpack(json.loads((folder/'wait.json').read_text(encoding='utf-8')))
rows=extract_answer([{'items':events['events']}],started['run_ref'])
snapshot=json.loads((ROOT/'artifacts/viral-fakeout/snapshot.json').read_text(encoding='utf-8'))
validate_rows(rows,group='networked',round_n=1,peers=set(),seeds={s['id'] for s in snapshot['posts']},model='auto',allowed_sources={s['url'] for s in snapshot['posts']})
models={i['model']['id'] for i in events['events'] if i.get('model',{}).get('id')}
out=ROOT/'evidence/antinuous-g1';out.mkdir(parents=True,exist_ok=True)
for name in ['start.json','wait.json']:
    (out/name).write_bytes((folder/name).read_bytes())
(out/'decisions.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
report={'gate':'G1a','valid_rows':len(rows),'source':'Antinuous MCP','input':'synthetic protocol test, not a real forecast','requested_model':'auto','runtime_models':sorted(models),'thread_ref':started['thread_ref'],'run_ref':started['run_ref'],'separate_persona_runs':False}
(out/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
