import base64
import json
import os
import socket
import subprocess
import time
from pathlib import Path

import pytest

from cascade.antinuous import request_json
from cascade.graph import Graph


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]


@pytest.mark.skipif(not os.environ.get('CASCADE_RELATE_EXE'),reason='Set CASCADE_RELATE_EXE to the official Relate CLI')
def test_bolt_write_http_read_and_native_mcp(tmp_path):
    bolt,http,mcp=[free_port() for _ in range(3)]
    token=os.urandom(24).hex()
    env={**os.environ,'RELATE_AUTH':f'relate:{token}','DO_NOT_TRACK':'1'}
    # Secret supplied through the child environment, never command arguments or logs.
    p=subprocess.Popen([os.environ['CASCADE_RELATE_EXE'],'serve','-d',str(tmp_path/'transport.rl'),'--bolt',str(bolt),'--http',str(http),'--mcp',str(mcp),'--bolt-identity','Neo4j/5.26.0'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+15
        while True:
            try:
                with socket.create_connection(('127.0.0.1',bolt),timeout=.2): break
            except OSError:
                if time.monotonic()>deadline: raise RuntimeError('Relate server did not start')
                time.sleep(.1)
        g=Graph(bolt=f'bolt://127.0.0.1:{bolt}',http=f'http://127.0.0.1:{http}',auth=('relate',token))
        try:
            g.query('CREATE (:Decision {id:$id, p_yes:$p})',{'id':'smoke','p':.7},write=True)
            assert g.query('MATCH (d:Decision) RETURN d.id AS id, d.p_yes AS p')[0]=={'id':'smoke','p':.7}
        finally: g.close()
        auth=base64.b64encode(f'relate:{token}'.encode()).decode()
        headers={'Authorization':f'Basic {auth}'}
        response,_=request_json(f'http://127.0.0.1:{mcp}/mcp',{'jsonrpc':'2.0','id':1,'method':'tools/list','params':{}},headers=headers)
        assert {'read_cypher','write_cypher','get_schema'} <= {t['name'] for t in response['result']['tools']}
        response,_=request_json(f'http://127.0.0.1:{mcp}/mcp',{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'read_cypher','arguments':{'statement':'MATCH (d:Decision) RETURN d.id AS id'}}},headers=headers)
        assert 'smoke' in json.dumps(response)
    finally:
        p.terminate()
        p.wait(timeout=10)
