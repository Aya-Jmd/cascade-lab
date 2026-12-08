import copy
import json
import shutil
from pathlib import Path

import pytest

from cascade.evaluation import (create_protocol, eligibility, evaluate, evaluate_records,
                                instant, paired_comparison, read_record, validate_protocol)


def protocol():
    return {'schema_version': 1, 'kind': 'prospective-evaluation-protocol',
            'created_at': '2026-12-04T00:00:00Z', 'primary': 'judge', 'market_weight': .75,
            'minimum_events': 2, 'persona_model': 'verified-persona', 'judge_model': 'verified-judge',
            'markets': [{'slug': 'market-a', 'event_id': 'event-a', 'cutoff_at': '2026-12-05T00:00:00Z'},
                        {'slug': 'market-b', 'event_id': 'event-b', 'cutoff_at': '2026-12-05T00:00:00Z'}]}


def record(slug='market-a'):
    return {'slug': slug, 'provenance': 'antinuous-live-uncalibrated', 'snapshot_provenance': 'polymarket-public-api',
            'snapshot_at': '2026-12-04T01:00:00Z', 'models': ['verified-persona'], 'judge_model': 'verified-judge',
            'runtime_models_verified': True, 'forecasts': {'market': .5, 'control': .6, 'swarm': .7, 'judge': .8},
            'y': 1, 'proof': {'valid': True, 'graph_match': True, 'public_timestamp_verified': True,
                              'timestamp': {'integrated_time': instant('2026-12-04T02:00:00Z')}},
            'timing_review': {'reviewed': True, 'source_url': 'https://example.org/primary-result',
                              'outcome_known_at': '2026-12-05T01:00:00Z', 'evidence_sha256': 'a'*64}}


def test_paired_loss_and_reliability_arithmetic():
    result = evaluate_records(protocol(), [record(), record('market-b')],
                              registered_at=instant('2026-12-04T00:30:00Z'), iterations=200)
    comparison = result['comparisons_vs_market']['judge']
    assert comparison['mean_loss_difference'] == pytest.approx(.04-.25)
    assert comparison['ci95'] == pytest.approx([-.21, -.21])
    assert result['swarm_vs_control']['mean_loss_difference'] == pytest.approx(.09-.16)
    assert result['status'] == 'evidence-of-improvement'
    assert result['rows'][0]['predictions']['market_blend'] == pytest.approx(.575)
    judge_bin = next(r for r in result['reliability_bins'] if r['forecast'] == 'judge')
    assert judge_bin['mean_probability'] == .8 and judge_bin['observed_rate'] == 1
    assert judge_bin['small_sample']


@pytest.mark.parametrize('case', ['synthetic', 'unregistered', 'integrity', 'graph', 'timestamp', 'model',
                                  'runtime', 'late', 'snapshot_after_log', 'unresolved', 'review', 'source',
                                  'known_before_forecast', 'invalid_probability'])
def test_invalid_or_late_records_never_enter_scores(case):
    value = record()
    if case == 'synthetic': value['provenance'] = 'synthetic-fixture'
    if case == 'unregistered': value['slug'] = 'other-market'
    if case == 'integrity': value['proof']['valid'] = False
    if case == 'graph': value['proof']['graph_match'] = None
    if case == 'timestamp': value['proof']['public_timestamp_verified'] = False
    if case == 'model': value['models'] = ['changed-model']
    if case == 'runtime': value['runtime_models_verified'] = False
    if case == 'late': value['proof']['timestamp']['integrated_time'] = instant('2026-12-05T01:00:00Z')
    if case == 'snapshot_after_log': value['snapshot_at'] = '2026-12-04T03:00:00Z'
    if case == 'unresolved': value['y'] = None
    if case == 'review': value['timing_review'] = None
    if case == 'source': value['timing_review']['source_url'] = 'file:///fake'
    if case == 'known_before_forecast': value['timing_review']['outcome_known_at'] = '2026-12-04T01:30:00Z'
    if case == 'invalid_probability': value['forecasts']['judge'] = float('nan')
    result = evaluate_records(protocol(), [value], registered_at=instant('2026-12-04T00:30:00Z'), iterations=100)
    assert result['eligible_markets'] == 0 and result['excluded']
    assert result['status'] == 'collecting-evidence'
    assert result['comparisons_vs_market']['judge']['mean_loss_difference'] is None


def test_related_markets_count_as_one_event_and_no_confidence_interval():
    value = protocol()
    value['markets'][1]['event_id'] = 'event-a'
    result = evaluate_records(value, [record(), record('market-b')],
                              registered_at=instant('2026-12-04T00:30:00Z'), iterations=100)
    assert result['eligible_markets'] == 2 and result['independent_event_groups'] == 1
    assert result['comparisons_vs_market']['judge']['ci95'] is None
    assert result['status'] == 'collecting-evidence'


def test_duplicate_markets_fail_instead_of_inflating_sample():
    with pytest.raises(ValueError, match='Duplicate market'):
        evaluate_records(protocol(), [record(), record()], registered_at=instant('2026-12-04T00:30:00Z'))


def test_reordered_records_give_identical_bootstrap_and_no_success_when_worse():
    a, b = record(), record('market-b')
    a['forecasts']['judge'] = .1
    b['forecasts']['judge'] = .2
    kwargs = {'registered_at': instant('2026-12-04T00:30:00Z'), 'iterations': 200}
    first = evaluate_records(protocol(), [a, b], **kwargs)
    second = evaluate_records(protocol(), [b, a], **kwargs)
    assert first == second
    assert first['status'] == 'no-demonstrated-improvement'


def test_protocol_creation_is_sealed_and_cannot_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr('cascade.evaluation.now', lambda: '2026-12-04T00:00:00Z')
    spec = protocol()
    created = create_protocol(spec, tmp_path/'plan')
    assert created['status'] == 'sealed-locally'
    with pytest.raises(ValueError, match='exists'):
        create_protocol(spec, tmp_path/'plan')
    # A locally signed plan cannot establish preregistration without a public receipt.
    with pytest.raises(ValueError, match='independent timestamp'):
        evaluate(tmp_path/'plan', [])


def test_committed_fixture_is_never_eligible_as_a_live_evaluation():
    path = Path(__file__).resolve().parents[1]/'artifacts/viral-fakeout'
    value = read_record(path)
    assert eligibility(protocol(), value, instant('2026-12-04T00:30:00Z')) == 'synthetic input'


@pytest.mark.parametrize('mutation', ['naive_time', 'past_cutoff', 'duplicate', 'weight', 'model', 'events'])
def test_invalid_protocols_are_rejected(mutation):
    value = protocol()
    if mutation == 'naive_time': value['created_at'] = '2026-12-04T00:00:00'
    if mutation == 'past_cutoff': value['markets'][0]['cutoff_at'] = '2026-12-03T00:00:00Z'
    if mutation == 'duplicate': value['markets'].append(copy.deepcopy(value['markets'][0]))
    if mutation == 'weight': value['market_weight'] = 2
    if mutation == 'model': value['persona_model'] = ''
    if mutation == 'events': value['minimum_events'] = True
    with pytest.raises(ValueError): validate_protocol(value)


def test_failed_protocol_seal_leaves_no_registered_partial_plan(tmp_path,monkeypatch):
    monkeypatch.setattr('cascade.evaluation.seal',lambda *args:(_ for _ in ()).throw(ValueError('seal failed')))
    with pytest.raises(ValueError,match='seal failed'):create_protocol(protocol(),tmp_path/'plan')
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize('case',['snapshot_tamper','evidence_tamper','evidence_escape'])
def test_loaded_records_bind_baselines_and_review_to_captured_files(tmp_path,case):
    source=Path(__file__).resolve().parents[1]/'artifacts/viral-fakeout'
    directory=tmp_path/'run';shutil.copytree(source,directory)
    if case=='snapshot_tamper':
        snapshot=json.loads((directory/'snapshot.json').read_text())
        snapshot['market']['yes_price']=.99
        (directory/'snapshot.json').write_text(json.dumps(snapshot))
    else:
        (directory/'evidence.txt').write_text('captured primary-source response')
        (directory/'event-review.json').write_text(json.dumps({'evidence_file':'../outside.txt' if case=='evidence_escape' else 'evidence.txt','evidence_sha256':'0'*64}))
    with pytest.raises(ValueError,match='fingerprint|inside the run directory'):read_record(directory)


def test_model_roster_protocol_verifies_per_persona_models_and_rejects_drift():
    from cascade.models import PERSONAS
    roster = {'p01': 'vendor-a/m1', 'p02': 'vendor-b/m2', 'contrarian': 'vendor-c/m3'}
    spec = {**protocol(), 'persona_model': 'vendor-d/default', 'judge_model': 'vendor-j/judge', 'model_roster': roster}
    validate_protocol(spec)
    from cascade.engine import effective_model_for
    persona_models = {p['id']: [effective_model_for(p, spec['persona_model'], roster)] for p in PERSONAS}
    rec = {
        **record(),
        'models': sorted({m[0] for m in persona_models.values()}),
        'persona_models': persona_models,
        'judge_model': 'vendor-j/judge',
    }
    assert eligibility(spec, rec, instant('2026-12-04T00:30:00Z')) is None
    drifted = copy.deepcopy(rec)
    drifted['persona_models']['p02'] = ['vendor-d/default']
    assert eligibility(spec, drifted, instant('2026-12-04T00:30:00Z')) == 'runtime model configuration differs from the protocol'
    with pytest.raises(ValueError, match='model_roster'):
        validate_protocol({**spec, 'model_roster': {'unknown-role': 'x'}})
    with pytest.raises(ValueError, match='model_roster'):
        validate_protocol({**spec, 'model_roster': {'p01': ''}})


def test_read_record_extracts_per_persona_models_for_roster_check(tmp_path):
    from cascade.engine import effective_model_for, persist_run
    from cascade.models import PERSONAS
    source = Path(__file__).resolve().parents[1] / 'artifacts/viral-fakeout'
    snapshot = json.loads((source / 'snapshot.json').read_text())
    snapshot.pop('outcome', None)
    snapshot['provenance'] = 'polymarket-public-api'
    snapshot['market']['slug'] = 'market-a'
    snapshot['snapshot_at'] = '2026-12-04T01:00:00Z'
    from cascade.models import fingerprint
    snapshot['snapshot_sha256'] = fingerprint({k: v for k, v in snapshot.items() if k != 'snapshot_sha256'})
    decisions = json.loads((source / 'decisions.json').read_text())
    roster = {'p01': 'vendor-a/m1', 'contrarian': 'vendor-c/m3'}
    rows = []
    for d in decisions['decisions']:
        assigned = effective_model_for({'id': d['persona'], 'archetype': d['archetype']}, 'vendor-d/default', roster)
        rows.append({**d, 'model': assigned, 'requested_model': assigned, 'runtime_model_verified': True})
    judge = {**decisions['judge'], 'model': 'vendor-j/judge', 'requested_model': 'vendor-j/judge', 'runtime_model_verified': True}
    run_dir = persist_run(tmp_path / 'run-roster', snapshot, rows, judge, run_id='run-roster', provenance='sandbase-live-uncalibrated', raw={})
    loaded = read_record(run_dir)
    assert loaded['persona_models']['p01'] == ['vendor-a/m1']
    assert loaded['persona_models']['p02'] == ['vendor-d/default']
    assert loaded['persona_models']['p08'] == ['vendor-c/m3']
    assert loaded['judge_model'] == 'vendor-j/judge'
    assert loaded['runtime_models_verified'] is True
