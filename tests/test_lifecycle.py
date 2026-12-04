import json

import pytest

from cascade import engine
from cascade.graph import Graph
from cascade.server import Application


def test_failed_ingest_leaves_no_partial_final_cartridge(tmp_path,monkeypatch):
    class BrokenGraph:
        def __init__(self,path):pass
        def ingest(self,*args,**kwargs):raise ValueError('ingest failed')
        def close(self):pass
    monkeypatch.setattr(engine,'Graph',BrokenGraph)
    with pytest.raises(ValueError,match='ingest failed'):
        engine.persist_run(tmp_path/'final',{},[],{},run_id='final',provenance='test',raw={})
    assert not (tmp_path/'final').exists()
    assert not list(tmp_path.iterdir())


def test_resolution_scores_and_rejects_conflicting_outcomes():
    graph=Graph(':memory:')
    try:
        graph.query("CREATE (:Market {slug:'test'}),(:Decision {id:'a',p_yes:0.8}),(:Decision {id:'b',p_yes:0.2})",write=True)
        resolution={'resolved':True,'y':1,'winner':'Yes','source':'https://example.org/resolution','checked_at':'2026-12-04T00:00:00Z'}
        graph.record_outcome(resolution)
        rows=graph.query('MATCH (d:Decision) RETURN d.id AS id,d.brier AS brier ORDER BY id')
        assert rows[0]['brier']==pytest.approx(.04) and rows[1]['brier']==pytest.approx(.64)
        with pytest.raises(ValueError,match='conflicts'):
            graph.record_outcome({**resolution,'y':0,'winner':'No'})
    finally:graph.close()


def test_only_one_live_job_and_interrupted_job_is_restored(tmp_path,monkeypatch):
    monkeypatch.setattr('threading.Thread.start',lambda self:None)
    app=Application(tmp_path);app.mapping={'kind':'native'};app.model='m';app.judge_model='j'
    monkeypatch.setattr(app,'connected',lambda:True)
    job=app.start_job({'slug':'selected-market','experimental_acknowledged':True})
    with pytest.raises(ValueError,match='already running'):
        app.start_job({'slug':'other-market','experimental_acknowledged':True})
    restored=Application(tmp_path)
    assert restored.jobs[job['id']]['state']=='authentication_required'
    assert restored.jobs[job['id']]['models']=={'persona':'m','judge':'j'}
