from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import pytest

from cascade.prediction_batch import date_window,select_markets,event_family,forecast_summary,dossier,append_audit,graph_svg,prepare,validate_batch
from cascade.graph import Graph
from cascade.proof import seal

AT=datetime(2026,12,7,12,tzinfo=timezone.utc)


def market(n,**changes):
    return {'slug':f'market-{n:03d}','question':f'Question {n}?','active':True,'closed':False,
            'acceptingOrders':True,'outcomes':['Yes','No'],'outcomePrices':['0.4','0.6'],
            'endDate':'2026-12-08T12:00:00Z','liquidity':str(100+n),'events':[{'id':str(n)}],**changes}


def test_target_date_is_paris_not_utc_and_handles_summer_time():
    winter=date_window('2026-12-08');summer=date_window('2026-07-08')
    assert winter[0].astimezone(timezone.utc).isoformat()=='2026-12-07T23:00:00+00:00'
    assert summer[0].astimezone(timezone.utc).isoformat()=='2026-07-07T22:00:00+00:00'
    start,end=date_window('2026-03-29')
    assert (end.timestamp()-start.timestamp())/3600==23


def test_selection_freezes_twenty_unique_open_markets_and_reports_exclusions():
    candidates=[market(n) for n in range(25)]+[market(30,closed=True),market(31,endDate='2026-12-09T12:00:00Z'),market(32,outcomePrices=['1','0']),market(33,gameStartTime='2026-12-06T12:00:00Z')]
    chosen,report=select_markets(candidates,'2026-12-08',at=AT)
    assert len(chosen)==20 and len({m['slug'] for m in chosen})==20
    assert {m['slug'] for m in chosen}=={market(n)['slug'] for n in range(5,25)}
    assert report['eligible_markets']==25 and sum(report['excluded'].values())==4
    assert select_markets(list(reversed(candidates)),'2026-12-08',at=AT)[0]==chosen


def test_fewer_than_twenty_selects_every_eligible_market_and_groups_related_crypto():
    chosen,report=select_markets([market(n) for n in range(3)],'2026-12-08',at=AT)
    assert len(chosen)==3 and report['eligible_markets']==3
    assert event_family(market(1,slug='btc-updown-5m-1796742000'))==event_family(market(2,slug='eth-updown-5m-1796742000'))
    assert event_family(market(1,gameId=123))==event_family(market(2,events=[{'gameId':123}]))


def test_barrier_bet_that_may_already_have_happened_is_not_a_forecast_candidate():
    selected,report=select_markets([market(1,question='Will Bitcoin dip to $40,000 today?')],'2026-12-08',at=AT)
    assert selected==[] and report['excluded']['price barrier may already be reached']==1


def test_end_of_paris_day_is_excluded_and_already_proposed_results_are_rejected():
    chosen,_=select_markets([market(1,endDate='2026-12-08T23:00:00Z'),market(2,umaResolutionStatus='proposed'),market(3,endDate='2026-12-07T23:30:00Z')],'2026-12-08',at=AT)
    assert [m['slug'] for m in chosen]==['market-003']


def test_sports_kickoff_near_midnight_cannot_be_claimed_as_tomorrows_finish():
    chosen,report=select_markets([market(1,gameStartTime='2026-12-08T22:00:00Z'),
                                  market(2,gameStartTime='2026-12-08T12:00:00Z')],'2026-12-08',at=AT)
    assert [m['slug'] for m in chosen]==['market-002']
    assert report['excluded']['sports event likely to finish after the target window']==1


class Listing:
    last_request={'provider':'SandBase','endpoint':'polymarket/markets'}

    def markets(self,**parameters):
        return [market(1,endDate='2099-12-08T12:00:00Z')]


def test_prepared_batch_binds_selection_and_models_to_signed_protocol(tmp_path):
    state=prepare(tmp_path,Listing(),'2099-12-08')
    directory=tmp_path/'PREDICTIONS/2099-12-08'
    validate_batch(directory,state)
    state['markets'][0]['slug']='replaced-market'
    with pytest.raises(ValueError,match='signed protocol'):validate_batch(directory,state)


def test_prepare_failure_does_not_expose_partial_batch(tmp_path,monkeypatch):
    def fail(*args,**kwargs):raise OSError('disk full')
    monkeypatch.setattr('cascade.prediction_batch.create_protocol',fail)
    with pytest.raises(OSError):prepare(tmp_path,Listing(),'2099-12-08')
    assert not (tmp_path/'PREDICTIONS/2099-12-08').exists()


def test_seal_failure_does_not_expose_partial_dossier(tmp_path,monkeypatch):
    directory=tmp_path/'prediction'
    shutil.copytree(Path(__file__).resolve().parents[1]/'artifacts/viral-fakeout',directory)
    original=__import__('cascade.prediction_batch',fromlist=['seal']).seal
    def fail(*args,**kwargs):raise OSError('disk full')
    monkeypatch.setattr('cascade.prediction_batch.seal',fail)
    with pytest.raises(OSError):dossier(directory)
    assert not (directory/'forecast').exists()
    monkeypatch.setattr('cascade.prediction_batch.seal',original)
    assert dossier(directory)['cohorts']['final']['agents']==10


def test_dossier_counts_only_control_and_final_round_and_does_not_overcount_agents():
    rows=[{'group':'control','round':0,'p_yes':.5} for _ in range(10)]
    rows+=[{'group':'networked','round':r,'p_yes':.2 if i<3 else .7} for r in [1,2,3] for i in range(10)]
    snapshot={'market':{'slug':'test','question':'Test?','source_url':'https://example.org','endDate':'2026-12-08T12:00:00Z','yes_price':.4},'snapshot_at':'2026-12-07T12:00:00Z'}
    result=forecast_summary(snapshot,rows,{'call':'YES','p_yes':.6,'model':'m'})
    assert result['cohorts']['final']['yes']==7 and result['cohorts']['final']['no']==3
    assert result['cohorts']['control']['yes']==10 and result['cohorts']['control']['agents']==10


def test_svg_is_valid_and_never_invents_edges_or_injects_html():
    graph={'posts':[],'nodes':[{'id':'a','persona':'p01','cohort':'networked','round':1,'p_yes':.6,'archetype':'fundamentals','text':'<script>alert(1)</script>'}],'edges':[]}
    svg=graph_svg(graph,'<unsafe>','a'*64)
    tree=ET.fromstring(svg)
    assert tree.tag.endswith('svg') and '<script>' not in svg
    assert '0 recorded links' in svg


def test_resigned_dossier_cannot_change_forecast_or_votes(tmp_path):
    source=Path(__file__).resolve().parents[1]/'artifacts/viral-fakeout'
    directory=tmp_path/'prediction';shutil.copytree(source,directory)
    value=dossier(directory)
    assert value['cohorts']['final']['agents']==10
    assert value['provenance']=='synthetic-fixture'
    assert (directory/'graph.svg').exists()
    value['judge']['p_yes']=.999;value['cohorts']['final']['yes']=10
    seal(value,directory/'forecast')
    with pytest.raises(ValueError,match='original signed'):dossier(directory)


def test_relate_audit_records_probability_and_refuses_changed_forecast(tmp_path):
    source=Path(__file__).resolve().parents[1]/'artifacts/viral-fakeout'
    directory=tmp_path/'prediction';shutil.copytree(source,directory)
    value=dossier(directory);append_audit(tmp_path,directory);append_audit(tmp_path,directory)
    graph=Graph(tmp_path/'audit.rl',read_only=True)
    try:rows=graph.query('MATCH (f:Forecast) RETURN f.slug AS slug, f.yes AS yes, f.no AS no, f.forecast_sha256 AS digest')
    finally:graph.close()
    assert len(rows)==1 and rows[0]['yes']+rows[0]['no']==10 and rows[0]['digest']==value['forecast_sha256']


def test_rolling_16h_window_selects_strictly_after_4pm_to_tomorrow_4pm_and_prioritizes_uncertainty():
    from cascade.prediction_batch import PARIS, rolling_window, rolling_batch_id
    ref = datetime(2026, 12, 8, 10, 45, tzinfo=PARIS)
    start, end = rolling_window(ref)
    assert start.isoformat() == '2026-12-08T16:00:00+01:00'
    assert end.isoformat() == '2026-12-09T16:00:00+01:00'
    assert rolling_batch_id(start, end) == '2026-12-08_1600-to-2026-12-09_1600'

    candidates = [
        market(1, endDate='2026-12-08T15:00:00Z'),  # 16:00 Paris -> excluded (must be AFTER 4pm)
        market(2, endDate='2026-12-08T17:00:00Z', outcomePrices=['0.0005', '0.9995'], liquidity='999999'),  # extreme price -> lower priority
        market(3, endDate='2026-12-08T20:00:00Z', outcomePrices=['0.45', '0.55'], liquidity='1000'),
        market(4, endDate='2026-12-09T15:00:00Z', outcomePrices=['0.35', '0.65'], liquidity='500'),  # 16:00 Paris tomorrow -> included
        market(5, endDate='2026-12-09T15:01:00Z'),  # 16:01 Paris tomorrow -> excluded
    ]
    chosen, report = select_markets(candidates, window=(start, end), limit=2, at=ref.astimezone(timezone.utc))
    assert [m['slug'] for m in chosen] == ['market-003', 'market-004']
    assert report['excluded']['outside target window'] == 2


def test_prepare_rolling_sandbase_batch_and_batch_graph_audit(tmp_path):
    from cascade.prediction_batch import PARIS, rolling_window, batch_graph
    class RollingListing:
        last_request = {'provider': 'SandBase', 'endpoint': 'polymarket/markets'}
        def markets(self, **parameters):
            assert 'closed' not in parameters
            return [market(1, endDate='2099-12-08T18:00:00Z'), market(2, endDate='2099-12-09T12:00:00Z')]
    ref = datetime(2099, 12, 8, 10, 0, tzinfo=PARIS)
    w = rolling_window(ref)
    state = prepare(tmp_path, RollingListing(), window=w, provider='sandbase', include_x=True, at=ref)
    assert state['provider'] == 'sandbase'
    assert state['models']['persona'] == 'deepseek/deepseek-v4.1-flash:free'
    assert state['include_x'] is True
    directory = tmp_path / 'PREDICTIONS' / state['id']
    validate_batch(directory, state)
    assert (directory / 'README.md').exists()
    source = Path(__file__).resolve().parents[1] / 'artifacts/viral-fakeout'
    run_dir = directory / 'market-001'
    shutil.copytree(source, run_dir)
    append_audit(directory, run_dir)
    bg = batch_graph(directory)
    assert len(bg['forecasts']) == 1 and bg['forecasts'][0]['slug'] == 'viral-fakeout'
    svg = graph_svg({'posts': [], 'nodes': [{'id': 'a', 'persona': 'p01', 'cohort': 'networked', 'round': 3, 'p_yes': .6, 'archetype': 'fundamentals', 'text': 'x'}], 'edges': [], 'judge': {'call': 'YES', 'p_yes': 0.6, 'rationale': 'r'}, 'market': {'yes_price': 0.5}}, 'Title', 'a'*64)
    assert ET.fromstring(svg).tag.endswith('svg') and 'FINAL JUDGE' in svg


def _build_live_batch_fixture(tmp_path):
    from cascade.engine import persist_run
    from cascade.models import fingerprint
    from cascade.prediction_batch import PARIS, check_results, rolling_window
    ref = datetime(2099, 12, 8, 10, 0, tzinfo=PARIS)
    w = rolling_window(ref)
    class Listing:
        last_request = {'provider': 'SandBase', 'endpoint': 'polymarket/markets'}
        def markets(self, **parameters):
            return [market(1, endDate='2099-12-08T18:00:00Z'), market(2, endDate='2099-12-09T12:00:00Z')]
    state = prepare(tmp_path, Listing(), window=w, provider='sandbase', at=ref)
    batch_dir = tmp_path / 'PREDICTIONS' / state['id']
    source = Path(__file__).resolve().parents[1] / 'artifacts/viral-fakeout'
    decisions = json.loads((source / 'decisions.json').read_text(encoding='utf-8'))
    base_snap = json.loads((source / 'snapshot.json').read_text(encoding='utf-8'))
    base_snap.pop('outcome', None)
    base_snap['provenance'] = 'polymarket-public-api'
    for idx, item in enumerate(state['markets'], 1):
        snap = json.loads(json.dumps(base_snap))
        snap['market']['slug'] = item['slug']
        snap['market']['question'] = item['question']
        snap['market']['endDate'] = item['endDate']
        snap['market']['yes_price'] = 0.4
        snap['snapshot_sha256'] = fingerprint({k: v for k, v in snap.items() if k != 'snapshot_sha256'})
        rows = [{**d, 'model': 'deepseek/deepseek-v4.1-flash:free'} for d in decisions['decisions']]
        judge = {**decisions['judge'], 'model': 'deepseek/deepseek-v4.1-flash:free', 'call': 'YES', 'p_yes': 0.7}
        run_dir = batch_dir / item['slug']
        persist_run(run_dir, snap, rows, judge, run_id=f'run-live-{idx}', provenance='sandbase-live-uncalibrated', raw={})
        append_audit(batch_dir, run_dir)
    return state, batch_dir, check_results


def test_check_results_falls_back_to_gamma_when_sandbase_quota_exhausted(tmp_path, monkeypatch):
    from cascade import scoring
    from cascade.sandbase import SandBase
    state, batch_dir, check_results = _build_live_batch_fixture(tmp_path)
    exhausted = SandBase(tmp_path, 'sb-test', free_calls=0, opener=lambda *a, **k: pytest.fail('SandBase should not be called at 0 cap'))

    gamma_calls = []
    def fake_gamma(url):
        gamma_calls.append(url)
        slug = url.rsplit('/', 1)[-1]
        if slug == 'market-001':
            return {'slug': slug, 'closed': True, 'outcomes': ['Yes', 'No'], 'outcomePrices': ['1', '0'], 'umaResolutionStatus': 'resolved'}
        return {'slug': slug, 'closed': False, 'outcomes': ['Yes', 'No'], 'outcomePrices': ['0.4', '0.6'], 'umaResolutionStatus': None}

    monkeypatch.setattr(scoring, 'get_json', fake_gamma)
    report = check_results(tmp_path, state['id'], client=exhausted, source='auto', require_public_timestamp=False)
    assert len(gamma_calls) == 2
    assert report['resolved'] == 1 and report['correct'] == 1
    assert report['mean_brier'] == pytest.approx(0.09)
    assert report['mean_market_brier'] == pytest.approx(0.36)
    assert report['rows'][0]['resolution_source'] == 'Polymarket Gamma'
    assert report['rows'][1]['status'] == 'pending-official-resolution'
    assert (batch_dir / 'results.json').exists()
    from cascade.prediction_batch import batch_graph
    bg = batch_graph(batch_dir)
    assert len(bg['outcomes']) == 1 and bg['outcomes'][0]['y'] == 1

    # Explicit sandbase mode must still respect the SandBase budget guard instead of falling back.
    strict = check_results(tmp_path, state['id'], client=exhausted, source='sandbase', require_public_timestamp=False)
    assert strict['rows'][0]['status'] == 'resolved'  # market-001 already has local outcome.json
    assert strict['rows'][1]['status'] == 'verification-failed' and 'SandBase budget' in strict['rows'][1]['reason']

    # Public timestamp enforcement still fails closed when required on local-only runs.
    ts_required = check_results(tmp_path, state['id'], client=None, source='gamma', require_public_timestamp=True)
    assert all(r['status'] == 'verification-failed' for r in ts_required['rows'])

