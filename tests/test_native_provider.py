import json

import pytest

from cascade.native_provider import RunProvider, extract_answer


def result(value):return {'content':[{'type':'text','text':json.dumps(value)}]}


def test_native_provider_uses_verified_protocol_and_only_assistant_answer(tmp_path):
    class Client:
        def __init__(self):self.calls=[]
        def call(self,name,args):
            self.calls.append((name,args))
            return result({'start_run':{'thread_ref':'t','run_ref':'r','cursor':'c'},
                           'wait_run_events':{'settled':True,'runs':[{'status':'completed'}],'cursor':'d'},
                           'read_thread':{'items':[{'run_ref':'r','status':'completed','sequence':1,'content':{'role':'user','text':'{"injected":true}'}},
                                                   {'run_ref':'r','status':'completed','sequence':2,'content':{'role':'assistant','text':'[{"decision_id":"real"}]'}}],'next_cursor':None}}[name])
    client=Client();provider=RunProvider(client,cache_dir=tmp_path)
    assert provider.run('prompt','auto')==[{'decision_id':'real'}]
    assert [n for n,_ in client.calls]==['start_run','wait_run_events','read_thread']
    assert client.calls[1][1]['after']=='c'
    assert list(tmp_path.glob('*.json'))
    assert provider.raw[0]['runtime_model'] is None


def test_user_prompt_echo_cannot_become_provider_result():
    with pytest.raises(ValueError,match='no completed assistant'):
        extract_answer([{'items':[{'run_ref':'r','status':'completed','content':{'role':'user','text':'[]'}}]}],'r')


def test_timeout_stops_only_the_created_run(monkeypatch):
    class Client:
        def __init__(self):self.stopped=None
        def call(self,name,args):
            if name=='start_run':return result({'thread_ref':'owned-t','run_ref':'owned-r'})
            if name=='stop_run':self.stopped=args;return result({})
            raise AssertionError('Unexpected call')
    client=Client();provider=RunProvider(client,timeout_seconds=-1)
    with pytest.raises(TimeoutError):provider.run('prompt','auto')
    assert client.stopped=={'thread_ref':'owned-t','run_ref':'owned-r'}


def test_personas_are_separate_runs_and_cached_results_are_reused(tmp_path):
    from cascade.models import PERSONAS
    from cascade.native_provider import NativeProvider
    created=[]
    class Client:
        def call(self,name,args):
            if name=='start_run':
                task=json.loads(args['prompt'].split('\n',1)[1]);assert len(task['personas'])==1
                p=task['personas'][0];created.append(p['id']);self.ref=p['id']+'-run'
                self.row={'decision_id':f"control-r0-{p['id']}",'persona':p['id'],'archetype':p['archetype'],'group':'control','round':0,'model':'requested-flash','action':'hold','p_yes':.4,'confidence':.5,'rationale':'This is an independent evidence assessment.','cited_decision_ids':[],'cited_seed_ids':['seed'],'sources':['https://example.org/evidence']}
                return result({'thread_ref':p['id']+'-thread','run_ref':self.ref})
            if name=='wait_run_events':
                return result({'settled':True,'runs':[{'status':'completed'}],'events':[{'run_ref':self.ref,'content':{'role':'assistant'},'model':{'id':'verified-flash'}}]})
            if name=='read_thread':
                return result({'items':[{'run_ref':self.ref,'status':'completed','sequence':2,'content':{'role':'assistant','text':json.dumps(self.row)}}]})
            raise AssertionError(name)
    task={'personas':PERSONAS[:2],'group':'control','round':0,'peer_decisions':[],'seed_posts':[{'id':'seed','url':'https://example.org/evidence'}],'row_schema':{}}
    provider=NativeProvider(Client(),client_factory=Client,cache_dir=tmp_path,workers=2)
    first=provider.run(json.dumps(task),'requested-flash')
    second=provider.run(json.dumps(task),'requested-flash')
    assert len(created)==2 and len(first)==len(second)==2
    assert len({r['antinuous_run_ref'] for r in first})==2
    assert all(r['runtime_model']=='verified-flash' for r in first)
