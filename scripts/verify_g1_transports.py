"""Real Antinuous rows -> Bolt -> HTTP -> native MCP -> portable Relate store."""
import base64
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cascade.graph import Graph
from cascade.antinuous import request_json

def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]

folder=ROOT/'evidence/antinuous-g1'
rows=json.loads((folder/'decisions.json').read_text(encoding='utf-8'))
validation=json.loads((folder/'validation.json').read_text(encoding='utf-8'))
snapshot=json.loads((ROOT/'artifacts/viral-fakeout/snapshot.json').read_text(encoding='utf-8'))
store=folder/'probe.rl'
ports=set()
while len(ports)<3:ports.add(free_port())
bolt,http,mcp=list(ports)
token=os.urandom(24).hex()
exe=ROOT/'.tools/relate.exe'
proc=subprocess.Popen([str(exe),'serve','-d',str(store),'--bolt',str(bolt),'--http',str(http),'--mcp',str(mcp),'--bolt-identity','Neo4j/5.26.0'],env={**os.environ,'RELATE_AUTH':'relate:'+token,'DO_NOT_TRACK':'1'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    deadline=time.monotonic()+15
    while True:
        try:
            with socket.create_connection(('127.0.0.1',bolt),timeout=.2):break
        except OSError:
            if time.monotonic()>deadline:raise RuntimeError('Relate did not start')
            time.sleep(.1)
    graph=Graph(bolt=f'bolt://127.0.0.1:{bolt}',http=f'http://127.0.0.1:{http}',auth=('relate',token))
    try:
        for post in snapshot['posts']:
            graph.query('MERGE (s:SocialPost {id:$id}) SET s.text=$text,s.provenance=$provenance',{**post,'provenance':'synthetic-input'},write=True)
        actual_model=validation['runtime_models'][0]
        for row in rows:
            graph.query('MERGE (d:Decision {id:$id}) SET d.p_yes=$p_yes,d.model=$actual_model,d.requested_model=$model,d.persona=$persona,d.archetype=$archetype,d.rationale=$rationale,d.provenance=$provenance',{**row,'id':row['decision_id'],'actual_model':actual_model,'provenance':'genuine-antinuous-output-on-synthetic-input'},write=True)
            for seed in row['cited_seed_ids']:
                graph.query('MATCH (d:Decision {id:$id}),(s:SocialPost {id:$seed}) MERGE (d)-[:SEEDED_BY]->(s)',{'id':row['decision_id'],'seed':seed},write=True)
        http_rows=graph.query('MATCH (d:Decision) RETURN d.id AS id,d.p_yes AS p_yes,d.model AS model ORDER BY id')
        assert len(http_rows)==10
        assert [(r['id'],r['p_yes']) for r in http_rows]==[(r['decision_id'],r['p_yes']) for r in sorted(rows,key=lambda d:d['decision_id'])]
    finally:graph.close()
    auth=base64.b64encode(('relate:'+token).encode()).decode()
    result,_=request_json(f'http://127.0.0.1:{mcp}/mcp',{'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'read_cypher','arguments':{'statement':'MATCH (d:Decision) RETURN count(d) AS decisions'}}},headers={'Authorization':'Basic '+auth})
    assert not result['result'].get('isError')
    assert '10' in json.dumps(result)
finally:
    proc.terminate();proc.wait(timeout=10)
graph=Graph(store)
try:assert graph.query('MATCH (d:Decision) RETURN count(d) AS n')[0]['n']==10
finally:graph.close()
report={'gate':'G1','valid_antinuous_rows':10,'bolt_write':True,'http_read':True,'native_mcp_read':True,'persistent_reopen':True,'store_sha256':hashlib.sha256(store.read_bytes()).hexdigest(),'input':'synthetic protocol test; not a real-market forecast','runtime_model':actual_model}
(folder/'transports.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
