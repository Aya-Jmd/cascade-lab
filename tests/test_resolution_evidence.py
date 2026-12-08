import copy
import json
from pathlib import Path

import pytest

from cascade.market import outcome
from cascade.resolution import evidence, validate, read_resolution
from cascade.storage import write_json


def market():
    return {'slug':'settled-test','closed':True,'outcomes':['No','Yes'],
            'outcomePrices':['0','1'],'umaResolutionStatus':'resolved'}


@pytest.mark.parametrize('status',[None,'','requested','proposed','disputed','unknown',True])
def test_prices_and_closed_flag_never_replace_final_status(status):
    value=market();value['umaResolutionStatus']=status
    assert outcome(value)['resolved'] is False


def test_final_v2_legacy_and_void_settlement_boundaries():
    value=market();value.pop('umaResolutionStatus');value['resolutionStatus']='resolved'
    assert outcome(value)['y']==1
    value['umaResolutionStatus']='disputed'
    assert not outcome(value)['resolved']
    value=market();value['umaResolutionStatus']='settled'
    assert outcome(value)['resolved']
    value['closed']='true'
    assert not outcome(value)['resolved']
    value=market();value['outcomePrices']=['0.5','0.5']
    assert not outcome(value)['resolved']


@pytest.mark.parametrize('mutation',['raw','normalized','slug','unresolved','timezone'])
def test_captured_resolution_rejects_inconsistency(mutation):
    value=evidence(market(),'settled-test')
    if mutation=='raw':value['raw_market']['outcomePrices']=['1','0']
    if mutation=='normalized':value['normalized']['y']=0
    if mutation=='slug':value['market_slug']='another-market'
    if mutation=='unresolved':value=evidence({**market(),'umaResolutionStatus':'proposed'},'settled-test')
    if mutation=='timezone':value['captured_at']='2026-12-07T12:00:00'
    with pytest.raises(ValueError):validate(value,'settled-test')


def test_graph_outcome_requires_matching_captured_evidence(tmp_path):
    value=evidence(market(),'settled-test')
    with pytest.raises(ValueError,match='capture'):read_resolution(tmp_path,'settled-test',[{'y':1}])
    write_json(tmp_path/'outcome.json',value)
    assert read_resolution(tmp_path,'settled-test',[{'y':1}])['y']==1
    with pytest.raises(ValueError,match='diffère'):read_resolution(tmp_path,'settled-test',[{'y':0}])
    with pytest.raises(ValueError,match='Plusieurs'):read_resolution(tmp_path,'settled-test',[{'y':1},{'y':1}])


def test_atomic_write_recovers_transient_reader_lock_without_truncation(tmp_path,monkeypatch):
    target=tmp_path/'state.json';write_json(target,{'old':True})
    replace=Path.replace;attempts=[]
    def locked_once(path,destination):
        attempts.append(1)
        if len(attempts)<3:
            assert json.loads(target.read_text())=={'old':True}
            raise PermissionError('transient reader lock')
        return replace(path,destination)
    monkeypatch.setattr(Path,'replace',locked_once)
    write_json(target,{'new':True})
    assert json.loads(target.read_text())=={'new':True}
    assert len(attempts)==3


def test_resolution_evidence_failure_never_mutates_graph(tmp_path,monkeypatch):
    from cascade import scoring
    writes=[]
    class ReadGraph:
        def __init__(self,path,**kwargs):
            if not kwargs.get('read_only'):writes.append('opened writer')
        def export(self):return {'provenance':'live-test','market':{'slug':'settled-test'}}
        def query(self,q):return []
        def close(self):pass
    monkeypatch.setattr(scoring,'Graph',ReadGraph)
    monkeypatch.setattr(scoring,'verify',lambda *a,**k:{'valid':True})
    monkeypatch.setattr(scoring,'get_json',lambda *a:market())
    def fail(*a):raise OSError('disk failure')
    monkeypatch.setattr(scoring,'write_json',fail)
    with pytest.raises(OSError,match='disk failure'):scoring.resolve(tmp_path)
    assert writes==[]
