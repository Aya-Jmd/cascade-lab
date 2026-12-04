import copy
import json
from pathlib import Path

import pytest

from cascade.engine import decision_prompt, orchestrate
from cascade.graph import Graph
from cascade.market import binary_market, outcome
from cascade.models import canonical, fingerprint, slug_from_input, validate_rows
from cascade.proof import verify

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def fixture():
    p = ROOT / "artifacts/viral-fakeout"
    snapshot = json.loads((p / "snapshot.json").read_text())
    decisions = json.loads((p / "decisions.json").read_text())
    return snapshot, decisions


def test_all_persistent_cartridges_and_metrics():
    expected = {"viral-fakeout": "FRAGILE CASCADE", "durable-consensus": "CROSS-TYPE CONSENSUS", "polarised-stalemate": "POLARISED STALEMATE"}
    for name, verdict in expected.items():
        path = ROOT / "artifacts" / name
        g = Graph(path / "run.rl", read_only=True)
        try:
            network = g.network()
            assert len(network["nodes"]) == 40
            assert len([n for n in network["nodes"] if n["cohort"] == "control"]) == 10
            assert all(not e["source"].startswith('control-') for e in network["edges"] if e['type']=='INFLUENCED_BY')
            assert all(not e['inferred'] for e in network['edges'])
            s = g.scorecard()
            assert s["verdict"] == verdict
            control = sum(n["p_yes"] for n in network["nodes"] if n["cohort"] == "control") / 10
            swarm = sum(n["p_yes"] for n in network["nodes"] if n["round"] == 3) / 10
            assert s["herding_lift"] == pytest.approx(swarm-control)
            assert verify(path, graph_predictions=g.export())["valid"]
            assert len(g.rankings()) == 6
            # Recalculate Brier independently from stored fixture outcomes.
            snapshot = json.loads((path/'snapshot.json').read_text())
            for row in g.rankings():
                ds = [n for n in network['nodes'] if n['cohort']==row['cohort'] and n['archetype']==row['archetype']]
                assert row['brier'] == pytest.approx(sum((d['p_yes']-snapshot['outcome']['y'])**2 for d in ds)/len(ds))
            chain = g.trace("viral rumour sentiment")
            assert chain["ids"] and chain['chains']
            assert all(not i.startswith('control-') for i in chain['ids'])
            assert set(chain['ids']) <= {n['id'] for n in network['nodes']+network['posts']}
        finally:
            g.close()


def test_tamper_rejects_byte_graph_and_identity(tmp_path):
    import shutil
    source = ROOT / "artifacts/viral-fakeout"
    for name in ['predictions.json','proof.json']:
        shutil.copyfile(source/name,tmp_path/name)
    assert verify(tmp_path)['valid']
    assert not verify(tmp_path, trusted_key='wrong')['valid']
    altered = json.loads((tmp_path/'predictions.json').read_text())
    altered['judge']['p_yes_ppm'] += 1
    assert not verify(tmp_path, graph_predictions=altered)['valid']
    with (tmp_path/'predictions.json').open('ab') as f:
        f.write(b' ')
    result = verify(tmp_path)
    assert not result['hash_valid'] and not result['signature_valid'] and not result['valid']


@pytest.mark.parametrize('mutation', ['probability','nan','bool','group','archetype','duplicate','peer','seed','missing'])
def test_decision_boundary_rejects_bad_rows(fixture,mutation):
    snap,data = fixture
    rows = copy.deepcopy(data['decisions'][:10])
    if mutation=='probability': rows[0]['p_yes']=1.01
    if mutation=='nan': rows[0]['confidence']=float('nan')
    if mutation=='bool': rows[0]['p_yes']=True
    if mutation=='group': rows[0]['group']='networked'
    if mutation=='archetype': rows[0]['archetype']='sentiment'
    if mutation=='duplicate': rows[1]=copy.deepcopy(rows[0])
    if mutation=='peer': rows[0]['cited_decision_ids']=['networked-r1-p01']
    if mutation=='seed': rows[0]['cited_seed_ids']=['invented-post']
    if mutation=='missing': del rows[0]['rationale']
    with pytest.raises(ValueError):
        validate_rows(rows,group='control',round_n=0,peers=set(),seeds={p['id'] for p in snap['posts']})


def test_control_prompt_contains_no_peer_or_resolved_outcome(fixture):
    snap,data = fixture
    prompt = json.loads(decision_prompt(snap,'control',0,[], 'test'))
    assert prompt['peer_decisions']==[]
    assert 'outcome' not in prompt and 'outcome' not in prompt['market']
    assert 'outcomePrices' not in prompt['market']
    assert snap['raw_market'] if 'raw_market' in snap else True


def test_round_scheduler_with_validated_provider(fixture):
    snap,data = fixture
    class Provider:
        def __init__(self): self.calls=[]
        def run(self,prompt,model):
            self.calls.append(json.loads(prompt))
            if 'row_schema' not in self.calls[-1]:
                return {**data['judge'],'model':model}
            p=self.calls[-1]
            return [{**d,'model':model} for d in data['decisions'] if d['group']==p['group'] and d['round']==p['round']]
    provider=Provider()
    rows,judge=orchestrate(snap,provider,model='test-persona',judge_model='test-judge')
    assert len(rows)==40 and len(provider.calls)==5
    assert provider.calls[0]['peer_decisions']==[]
    assert provider.calls[1]['peer_decisions']==[]
    assert all(p['group']=='networked' and p['round']==1 for p in provider.calls[2]['peer_decisions'])
    assert all(p['round']==2 for p in provider.calls[3]['peer_decisions'])


def test_market_input_and_outcome_mapping():
    assert slug_from_input('https://polymarket.com/event/some-event/specific-market')=='specific-market'
    for value in ['https://evil.test/m','../foo','x?q=1','file:///etc/passwd']:
        with pytest.raises(ValueError): slug_from_input(value)
    m={'slug':'test','outcomes':'["No","Yes"]','outcomePrices':'["0","1"]','closed':True,'umaResolutionStatus':'resolved'}
    assert outcome(m)['y']==1
    m['umaResolutionStatus']='disputed'
    assert not outcome(m)['resolved']
    m['umaResolutionStatus']='resolved';m['outcomePrices']='["0.01","0.99"]'
    assert not outcome(m)['resolved']
    m.update(outcomes=['Down','Up'],outcomePrices=['1','0'])
    assert outcome(m)['y']==0


def test_canonicalization_is_order_independent():
    assert canonical({'b':2,'a':1})==canonical({'a':1,'b':2})
    assert fingerprint({'a':1})!=fingerprint({'a':2})


def test_forensics_filters_actual_flips_and_preserves_intermediate_path_ids():
    graph=Graph(ROOT/'artifacts/viral-fakeout/run.rl', read_only=True)
    try:
        flips=graph.trace('Which sentiment personas flipped in round 2?')
        assert {r['decision'] for r in flips['chains']}=={'networked-r2-p05','networked-r2-p06','networked-r2-p07'}
        assert all(r['archetype']=='sentiment' and r['round']==2 for r in flips['chains'])
        third=graph.trace('sentiment in round 3')
        assert any(any('r2-' in node for node in row['path']) for row in third['chains'])
    finally:graph.close()
