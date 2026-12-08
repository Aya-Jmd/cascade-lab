"""Prospective, preregistered evaluation. Never turn fixtures into a track record."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import random
import tempfile
import shutil
from urllib.parse import urlparse

from .engine import effective_model_for
from .graph import Graph
from .models import ARCHETYPES, PERSONAS, canonical, fingerprint, now, numeric, slug_from_input
from .proof import seal, verify

FORECASTS = ('market', 'control', 'swarm', 'judge', 'market_blend')


def instant(value):
    parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Evaluation timestamps require an explicit timezone')
    return parsed.timestamp()


def validate_protocol(value):
    if value.get('kind') != 'prospective-evaluation-protocol' or value.get('schema_version') != 1:
        raise ValueError('Unsupported evaluation protocol')
    instant(value['created_at'])
    if value.get('primary') not in FORECASTS[1:]:
        raise ValueError('Choose a primary forecast before outcomes are known')
    numeric(value.get('market_weight'), 'market_weight')
    if type(value.get('minimum_events')) is not int or value['minimum_events'] < 2:
        raise ValueError('minimum_events must be an integer of at least two')
    if not value.get('persona_model') or not value.get('judge_model'):
        raise ValueError('Freeze exact runtime model IDs in the protocol')
    roster = value.get('model_roster')
    if roster is not None:
        valid_keys = {p['id'] for p in PERSONAS} | set(ARCHETYPES)
        if not isinstance(roster, dict) or not roster or any(k not in valid_keys or not isinstance(v, str) or not v.strip() for k, v in roster.items()):
            raise ValueError('model_roster must map valid persona IDs or archetypes to non-empty model IDs')
    markets = value.get('markets')
    if not isinstance(markets, list) or not markets or len(markets) > 500:
        raise ValueError('Predeclare 1..500 selected markets')
    seen = set()
    for market in markets:
        slug = slug_from_input(market['slug'])
        if slug in seen:
            raise ValueError('Duplicate market in protocol')
        seen.add(slug)
        if not isinstance(market.get('event_id'), str) or not market['event_id'].strip():
            raise ValueError('Each market needs an event-family ID for clustered uncertainty')
        if instant(market['cutoff_at']) <= instant(value['created_at']):
            raise ValueError('Forecast cutoffs must follow protocol creation')
    return value


def create_protocol(specification, directory):
    directory = Path(directory)
    if directory.exists():
        raise ValueError('Protocol output exists; a registered plan is immutable')
    value = validate_protocol({'schema_version': 1, 'kind': 'prospective-evaluation-protocol',
                               'created_at': now(), 'primary': 'judge', 'market_weight': .75,
                               'minimum_events': 30, **specification})
    directory.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix='.protocol-',dir=directory.parent))
    # Reuse the signed-envelope and hash-only timestamp format. The kind explicitly
    # distinguishes a protocol from a forecast despite the common payload filename.
    try:
        seal(value, temporary)
        temporary.replace(directory)
    finally:
        if temporary.exists():
            if temporary.resolve().parent != directory.parent.resolve():
                raise ValueError('Protocol staging directory escaped its owner')
            shutil.rmtree(temporary)
    return {'directory': str(directory), 'protocol_sha256': fingerprint(value),
            'status': 'sealed-locally', 'next': 'Timestamp this protocol before collecting its forecasts'}


def read_record(directory):
    directory = Path(directory)
    graph = Graph(directory / 'run.rl', read_only=True)
    try:
        export = graph.export()
        proof = verify(directory, graph_predictions=export)
        snapshot = json.loads((directory / 'snapshot.json').read_text(encoding='utf-8'))
        digest = fingerprint({k: v for k, v in snapshot.items() if k != 'snapshot_sha256'})
        if digest != export['market']['snapshot_sha256'] or digest != snapshot['snapshot_sha256']:
            raise ValueError('Frozen snapshot fingerprint mismatch')
        rows = export['decisions']
        control = [d['p_yes_ppm'] / 1_000_000 for d in rows if d['cohort'] == 'control']
        swarm = [d['p_yes_ppm'] / 1_000_000 for d in rows if d['cohort'] == 'networked' and d['round'] == 3]
        if len(control) != 10 or len(swarm) != 10 or len(rows) != 40:
            raise ValueError('Incomplete fixed-population experiment')
        outcome = graph.query('MATCH (o:Outcome) RETURN o.y AS y')
        if len(outcome) > 1:
            raise ValueError('Ambiguous recorded outcomes')
        if outcome and export['provenance'] != 'synthetic-fixture':
            from .resolution import read_resolution
            read_resolution(directory,export['market']['slug'],outcome)
        review = None
        review_path = directory / 'event-review.json'
        if review_path.exists():
            review = json.loads(review_path.read_text(encoding='utf-8'))
            name = review.get('evidence_file', '')
            evidence = (directory / name).resolve()
            if not name or not evidence.is_relative_to(directory.resolve()) or not evidence.is_file():
                raise ValueError('Timing review needs captured evidence inside the run directory')
            if hashlib.sha256(evidence.read_bytes()).hexdigest() != review.get('evidence_sha256'):
                raise ValueError('Event timing evidence fingerprint mismatch')
        decision_models = graph.query('MATCH (d:Decision) RETURN d.persona AS persona, d.model AS model, d.runtime_model_verified AS verified')
        persona_models = {p['id']: sorted({r['model'] for r in decision_models if r.get('persona') == p['id']}) for p in PERSONAS}
        return {'directory': str(directory), 'slug': export['market']['slug'],
                'provenance': export['provenance'], 'snapshot_provenance': snapshot['provenance'],
                'snapshot_at': snapshot['snapshot_at'], 'proof': proof,
                'models': sorted({d['model'] for d in rows}), 'persona_models': persona_models,
                'judge_model': export['judge']['model'],
                'runtime_models_verified': len(decision_models) == 40 and all(r['verified'] for r in decision_models),
                'forecasts': {'market': snapshot['market']['yes_price'], 'control': sum(control) / 10,
                              'swarm': sum(swarm) / 10, 'judge': export['judge']['p_yes_ppm'] / 1_000_000},
                'y': outcome[0]['y'] if outcome else None, 'timing_review': review}
    finally:
        graph.close()


def eligibility(protocol, record, registered_at):
    if record['provenance'].startswith('synthetic') or record['snapshot_provenance'] == 'synthetic-fixture':
        return 'synthetic input'
    declared = next((m for m in protocol['markets'] if m['slug'] == record['slug']), None)
    if declared is None:
        return 'market was not preregistered'
    proof = record['proof']
    if not proof.get('valid') or proof.get('graph_match') is not True:
        return 'forecast integrity or fresh graph match failed'
    if not proof.get('public_timestamp_verified'):
        return 'forecast has no verified independent timestamp'
    roster = protocol.get('model_roster')
    persona_models = record.get('persona_models')
    if roster:
        expected = {p['id']: effective_model_for(p, protocol['persona_model'], roster) for p in PERSONAS}
        if persona_models is not None:
            models_ok = all(persona_models.get(pid) == [expected_model] for pid, expected_model in expected.items())
        else:
            models_ok = sorted(set(record.get('models', []))) == sorted(set(expected.values()))
    else:
        models_ok = record.get('models') == [protocol['persona_model']]
        if models_ok and persona_models is not None:
            models_ok = all(persona_models.get(p['id']) == [protocol['persona_model']] for p in PERSONAS)
    if not record.get('runtime_models_verified') or not models_ok or record['judge_model'] != protocol['judge_model']:
        return 'runtime model configuration differs from the protocol'
    captured = instant(record['snapshot_at'])
    logged = proof['timestamp']['integrated_time']
    if not registered_at <= captured <= logged < instant(declared['cutoff_at']):
        return 'forecast timing violates registration, snapshot or cutoff order'
    if type(record['y']) is not int or record['y'] not in (0, 1):
        return 'market is unresolved'
    review = record.get('timing_review')
    if not review or review.get('reviewed') is not True:
        return 'actual outcome timing needs primary-source review'
    source = urlparse(str(review.get('source_url', '')))
    if source.scheme != 'https' or not source.hostname or not review.get('evidence_sha256'):
        return 'timing review lacks captured primary-source evidence'
    if not logged < instant(review['outcome_known_at']):
        return 'forecast was logged after the reviewed outcome-knowledge time'
    for name in FORECASTS[:4]:
        numeric(record['forecasts'][name], name)
    return None


def quantile(values, fraction):
    ordered = sorted(values)
    x = (len(ordered) - 1) * fraction
    left = math.floor(x)
    right = math.ceil(x)
    return ordered[left] + (ordered[right] - ordered[left]) * (x - left)


def paired_comparison(rows, forecast, baseline='market', *, iterations=2000, seed=1729):
    """Equal weight per event family, resampled as pairs. Never count personas as N."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[row['event_id']].append(row['losses'][forecast] - row['losses'][baseline])
    differences = [sum(v) / len(v) for _, v in sorted(grouped.items())]
    if not differences:
        return {'events': 0, 'mean_loss_difference': None, 'ci95': None}
    mean = sum(differences) / len(differences)
    interval = None
    if len(differences) >= 2:
        rng = random.Random(seed)
        samples = [sum(rng.choice(differences) for _ in differences) / len(differences) for _ in range(iterations)]
        interval = [quantile(samples, .025), quantile(samples, .975)]
    return {'events': len(differences), 'mean_loss_difference': mean, 'ci95': interval,
            'interpretation': 'Negative favors the candidate; percentile bootstrap over event families, equal weight per family'}


def evaluate_records(protocol, records, *, registered_at, iterations=2000):
    validate_protocol(protocol)
    if type(iterations) is not int or not 100 <= iterations <= 10000:
        raise ValueError('Bootstrap iterations must be an integer in 100..10000')
    if registered_at < instant(protocol['created_at']):
        raise ValueError('Protocol timestamp predates its declared creation')
    seen = set()
    rows, excluded = [], []
    for record in records:
        slug = record['slug']
        if slug in seen:
            raise ValueError('Duplicate market would over-count the evaluation')
        seen.add(slug)
        try:
            reason = eligibility(protocol, record, registered_at)
        except (KeyError, ValueError, TypeError) as error:
            reason = 'Invalid evaluation record: ' + str(error)
        if reason:
            excluded.append({'slug': slug, 'reason': reason})
            continue
        declared = next(m for m in protocol['markets'] if m['slug'] == slug)
        predictions = dict(record['forecasts'])
        predictions['market_blend'] = protocol['market_weight'] * predictions['market'] + (1-protocol['market_weight']) * predictions['judge']
        rows.append({'slug': slug, 'event_id': declared['event_id'], 'y': record['y'], 'predictions': predictions,
                     'losses': {k: (p-record['y'])**2 for k, p in predictions.items()}})
    rows.sort(key=lambda r: r['slug'])
    missing = sorted({m['slug'] for m in protocol['markets']} - seen)
    comparisons = {name: paired_comparison(rows, name, iterations=iterations) for name in FORECASTS[1:]}
    control_comparison = paired_comparison(rows, 'swarm', 'control', iterations=iterations)
    bins = []
    for name in FORECASTS:
        for index in range(5):
            bucket = [r for r in rows if min(4, int(r['predictions'][name] * 5)) == index]
            if bucket:
                events = len({r['event_id'] for r in bucket})
                bins.append({'forecast': name, 'lower': index/5, 'upper': (index+1)/5,
                             'markets': len(bucket), 'events': events,
                             'mean_probability': sum(r['predictions'][name] for r in bucket)/len(bucket),
                             'observed_rate': sum(r['y'] for r in bucket)/len(bucket), 'small_sample': events < 20})
    primary = comparisons[protocol['primary']]
    complete = not missing and not excluded
    enough = complete and primary['events'] >= protocol['minimum_events']
    status = 'collecting-evidence'
    if enough:
        status = 'evidence-of-improvement' if primary['ci95'] and primary['ci95'][1] < 0 else 'no-demonstrated-improvement'
    return {'schema_version': 1, 'status': status, 'protocol_sha256': fingerprint(protocol),
            'primary': protocol['primary'], 'planned_markets': len(protocol['markets']), 'eligible_markets': len(rows),
            'independent_event_groups': primary['events'], 'missing_markets': missing, 'excluded': excluded,
            'comparisons_vs_market': comparisons, 'swarm_vs_control': control_comparison,
            'reliability_bins': bins, 'rows': rows,
            'limitations': ['Event-family bootstrap cannot remove dependence between incorrectly grouped events.',
                            'Timing evidence reflects explicit operator review of captured primary sources.',
                            'Small reliability bins and a minimum-event threshold do not establish universal calibration.',
                            'Only the preregistered primary comparison supports the status; other comparisons are exploratory.',
                            'Forecast-score improvement does not establish trading profitability.']}


def evaluate(protocol_directory, run_directories, *, iterations=2000):
    protocol_directory = Path(protocol_directory)
    protocol = json.loads((protocol_directory / 'predictions.json').read_bytes())
    proof = verify(protocol_directory)
    if not proof['valid'] or not proof['public_timestamp_verified']:
        raise ValueError('Protocol needs intact signature and verified independent timestamp before evaluation')
    records, failures = [], []
    for directory in run_directories:
        try:
            records.append(read_record(directory))
        except (ValueError, KeyError, OSError) as error:
            failures.append({'directory': str(directory), 'reason': str(error)})
    report = evaluate_records(protocol, records, registered_at=proof['timestamp']['integrated_time'], iterations=iterations)
    report['load_failures'] = failures
    if failures:
        report['status'] = 'collecting-evidence'
    return report
