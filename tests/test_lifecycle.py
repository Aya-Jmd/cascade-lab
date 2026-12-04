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


def test_cancellation_is_owned_persisted_and_blocks_overlapping_jobs(tmp_path,monkeypatch):
    monkeypatch.setattr('threading.Thread.start',lambda self:None)
    app=Application(tmp_path);app.mapping={'kind':'native'};app.model='m';app.judge_model='j'
    monkeypatch.setattr(app,'connected',lambda:True)
    job=app.start_job({'slug':'selected-market','experimental_acknowledged':True})
    with pytest.raises(ValueError,match='No running'):app.cancel_job('unrelated-job')
    assert app.cancel_job(job['id'])['state']=='cancelling'
    assert app.cancel_events[job['id']].is_set()
    with pytest.raises(ValueError,match='already running'):
        app.start_job({'slug':'another-market','experimental_acknowledged':True})
    assert Application(tmp_path).jobs[job['id']]['state']=='authentication_required'


@pytest.mark.parametrize('damaged',['broken','{}','[]'])
def test_report_reader_handles_a_damaged_report_without_losing_good_reports(tmp_path,damaged):
    good=tmp_path/'data/evaluations/good/report.json';good.parent.mkdir(parents=True)
    bad=tmp_path/'data/evaluations/bad/report.json';bad.parent.mkdir(parents=True)
    good.write_text(json.dumps({'schema_version':1,'status':'collecting-evidence','primary':'judge','planned_markets':2,'eligible_markets':0,'independent_event_groups':0,'missing_markets':[],'excluded':[],'comparisons_vs_market':{},'reliability_bins':[],'limitations':[]}))
    bad.write_text(damaged)
    reports=Application(tmp_path).evaluation_reports()
    assert len(reports)==2
    assert next(r for r in reports if r['id']=='good')['report']['status']=='collecting-evidence'
    assert 'error' in next(r for r in reports if r['id']=='bad')


def test_calibration_excludes_untimestamped_rows_before_aggregation(monkeypatch,tmp_path):
    from cascade import scoring
    class ReadGraph:
        def __init__(self,*args,**kwargs):pass
        def export(self):return {'provenance':'test-live','market':{'slug':'test-market'}}
        def query(self,statement):
            if 'Outcome' in statement:return [{'y':1}]
            raise AssertionError('Untimed forecasts must not reach ranking aggregation')
        def close(self):pass
    monkeypatch.setattr(scoring,'Graph',ReadGraph)
    monkeypatch.setattr(scoring,'verify',lambda *a,**k:{'valid':True,'public_timestamp_verified':False,'timestamp':{}})
    result=scoring.calibration([tmp_path])
    assert result['rankings']==[] and result['markets']==[]
    assert result['status']=='insufficient-evidence'


@pytest.mark.parametrize('failure',['open','close'])
def test_failed_graph_lifecycle_cannot_publish_a_partial_cartridge(tmp_path,monkeypatch,failure):
    class Broken:
        def __init__(self,path):
            if failure=='open':raise RuntimeError('open failed')
        def ingest(self,*a,**k):pass
        def scorecard(self):return {}
        def export(self):return {}
        def close(self):raise RuntimeError('close failed')
    monkeypatch.setattr(engine,'Graph',Broken)
    snapshot={'market':{'question':'Test'},'snapshot_sha256':'test'}
    with pytest.raises(RuntimeError,match=failure+' failed'):
        engine.persist_run(tmp_path/'final',snapshot,[],{},run_id='final',provenance='test',raw={})
    assert not list(tmp_path.iterdir())


def test_hidden_staging_cartridges_do_not_appear_as_completed_runs(tmp_path):
    hidden=tmp_path/'data/runs/.run-writing/summary.json';hidden.parent.mkdir(parents=True)
    hidden.write_text('{"id":"unfinished"}')
    complete=tmp_path/'data/runs/complete/summary.json';complete.parent.mkdir(parents=True)
    complete.write_text('{"id":"complete"}')
    assert Application(tmp_path).runs()==[{'id':'complete'}]


def test_successful_atomic_cartridge_reopens_with_matching_signed_export(tmp_path):
    from pathlib import Path
    from cascade.proof import verify
    source=Path(__file__).resolve().parents[1]/'artifacts/viral-fakeout'
    snapshot=json.loads((source/'snapshot.json').read_text())
    data=json.loads((source/'decisions.json').read_text())
    output=engine.persist_run(tmp_path/'final',snapshot,data['decisions'],data['judge'],run_id='final',provenance='synthetic-fixture',raw={'synthetic':True})
    graph=Graph(output/'run.rl',read_only=True)
    try:assert verify(output,graph_predictions=graph.export())['valid']
    finally:graph.close()
    assert [p.name for p in tmp_path.iterdir()]==['final']
