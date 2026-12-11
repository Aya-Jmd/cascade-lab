"""What someone sees from a fresh clone: the demo command, the MCP answer and the dashboard list."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from cascade.graph import HIDDEN_INFLUENCE
from cascade.server import Application

ROOT = Path(__file__).resolve().parents[1]
GALATASARAY = 'ucl-aek1-gal-2026-12-08-gal'


def test_published_query_is_the_one_the_code_runs():
    text = (ROOT/'queries/hidden_influence.cypher').read_text(encoding='utf-8')
    statement = '\n'.join(line for line in text.splitlines() if not line.startswith('//'))
    assert statement.strip().rstrip(';') == HIDDEN_INFLUENCE.strip()


def test_demo_reproduces_the_readme_numbers_without_changing_the_graphs():
    stores = {p: p.read_bytes() for p in (ROOT/'evidence/dec8-swarm-batch').rglob('*.rl')}
    done = subprocess.run([sys.executable, '-m', 'cascade.cli', 'demo'], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    total = next(line for line in done.stdout.splitlines() if line.startswith('Total'))
    assert total.split() == ['Total', '20/20', '734', '1544', '52%']
    assert 'BBC (news-d81b4c328ef4) reaches 10 of 10 final answers; 0 cite it.' in done.stdout
    assert all(p.read_bytes() == original for p, original in stores.items())


def test_mcp_client_can_ask_whether_a_consensus_is_an_echo():
    requests = [{'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'},
                {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'check_consensus', 'arguments': {}}}]
    done = subprocess.run([sys.executable, '-m', 'cascade.cli', 'mcp', str(ROOT/'evidence/dec8-swarm-batch'/GALATASARAY)],
                          input='\n'.join(map(json.dumps, requests))+'\n', cwd=ROOT, capture_output=True, text=True, timeout=30)
    tools, call = map(json.loads, done.stdout.splitlines())
    assert {t['name'] for t in tools['result']['tools']} == {'check_consensus', 'trace_influence', 'scorecard'}
    answer = json.loads(call['result']['content'][0]['text'])
    assert (answer['source_links_cited_directly'], answer['source_links_including_other_AIs']) == (42, 101)
    assert (answer['answers_leaning_no'], answer['answers_leaning_yes']) == (9, 1)
    assert answer['sources'][0]['author'] == 'BBC' and answer['sources'][0]['cite_it_directly'] == 0
    assert answer['example_hidden_path'][-1] == answer['sources'][0]['seed']


def test_fresh_clone_dashboard_lists_the_real_predictions(tmp_path):
    for folder in ('artifacts', 'docs/graphs', 'evidence/dec8-swarm-batch', 'evidence/signed-live-forecast'):
        shutil.copytree(ROOT/folder, tmp_path/folder)
    app = Application(tmp_path, replay=True)
    runs = app.runs()
    assert sum(r.get('published', False) for r in runs) == 21
    assert sum(r['provenance'] == 'synthetic-fixture' for r in runs) == 3
    for run in runs:
        assert app.directory(run['id']).is_dir() and 0 <= run['scorecard']['swarm'] <= 1
    snapshot = app.run_snapshot(GALATASARAY)
    assert snapshot['market']['question'] == 'Will Galatasaray SK win on 2026-12-08?' and snapshot['provenance'] == 'sandbase-live-uncalibrated'
    with pytest.raises(FileNotFoundError):
        app.directory('no-such-prediction')
