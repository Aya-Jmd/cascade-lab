import json
from pathlib import Path

import pytest

from cascade.graph import Graph
from cascade.proof import verify
from scripts.publish_graphs import WITHHELD, cypher_script, full_graph, public_post

ROOT = Path(__file__).resolve().parents[1]
INDEX = json.loads((ROOT/'docs/graphs/index.json').read_text(encoding='utf-8'))
HIDDEN = (ROOT/'queries/hidden_influence.cypher').read_text(encoding='utf-8').strip().rstrip(';')


def influence(graph):
    return sorted((row['seed'], row['author'] or '', row['final_AIs_reached'], row['cite_it_directly']) for row in graph.query(HIDDEN))


@pytest.mark.parametrize('item', INDEX, ids=lambda item: item['id'][:40])
def test_public_graph_matches_signed_prediction_and_withholds_third_party_text(item):
    store = ROOT/item['store']
    graph = Graph(store, read_only=True)
    try:
        result = verify(store.parent, graph_predictions=graph.export())
        posts = graph.query('MATCH (s:SocialPost) RETURN properties(s) AS p')
        sources = graph.query('MATCH (s:Source) RETURN s.id AS id, s.url AS url')
        network, full = graph.network(), full_graph(graph)
        counts = [graph.query(q)[0]['c'] for q in ('MATCH (n) RETURN count(n) AS c', 'MATCH ()-[r]->() RETURN count(r) AS c')]
    finally:
        graph.close()
    assert result['valid'] and result['graph_match'] is True
    for post in (row['p'] for row in posts):
        assert public_post(post)['text'] == post['text'] or post['text'] == WITHHELD
        assert 'linkedin.com' not in post['url']
    assert not any('linkedin.com' in row['id'] + row['url'] for row in sources)
    # The browser viewer shows the same graph as the published store.
    assert json.loads((ROOT/f"docs/graphs/{item['id']}.json").read_text(encoding='utf-8')) == network
    # Neo4j Browser receives every node and relationship.
    assert json.loads((ROOT/f"docs/graphs/neo4j/{item['id']}.json").read_text(encoding='utf-8')) == full
    assert [len(full['nodes']), len(full['relationships'])] == counts
    # The Neo4j import script recreates the same graph.
    script = (store.parent/'graph.cypher').read_text(encoding='utf-8')
    assert script == cypher_script(full, item['title'])
    copy = Graph(':memory:')
    try:
        for statement in (line for line in script.splitlines() if not line.startswith('//')):
            copy.query(statement.rstrip(';'), write=True)
        original = Graph(store, read_only=True)
        try:
            # Tied rows have no fixed order, and the script omits blank properties.
            assert influence(copy) == influence(original)
        finally:
            original.close()
        assert [copy.query(q)[0]['c'] for q in ('MATCH (n) RETURN count(n) AS c', 'MATCH ()-[r]->() RETURN count(r) AS c')] == counts
    finally:
        copy.close()


def test_readme_links_every_graph_and_its_influence_totals_are_current():
    batch = [item for item in INDEX if item['store'].startswith('evidence/dec8-swarm-batch/')]
    assert len(batch) == 20
    reached = direct = shared = pairs = 0
    for item in batch:
        graph = Graph(ROOT/item['store'], read_only=True)
        try:
            rows = graph.query(HIDDEN)
            audit = graph.evidence_audit()
        finally:
            graph.close()
        reached += sum(row['final_AIs_reached'] for row in rows)
        direct += sum(row['cite_it_directly'] for row in rows)
        shared += audit['shared_seed_pairs']
        pairs += audit['total_pairs']
    assert (reached, direct) == (1544, 734)
    assert shared == pairs == 20*45
    for readme in ('README.md', 'evidence/dec8-swarm-batch/README.md'):
        text = (ROOT/readme).read_text(encoding='utf-8')
        for page in ('', 'browser.html'):
            assert all(f"https://aya-jmd.github.io/cascade-lab/{page}?graph={item['id']})" in text for item in batch)
        assert all(f"{item['id']}/graph.cypher)" in text for item in batch)


def test_private_text_is_removed_before_publication():
    post = {'id': 'x-1', 'platform': 'X', 'author': 'someone', 'url': 'https://x.com/someone/status/1', 'text': '@someone: original words'}
    assert 'original words' not in public_post(post)['text']
    profile = public_post({**post, 'id': 'web-1', 'platform': 'News', 'url': 'https://linkedin.com/in/someone', 'text': 'linkedin.com: Someone — job history'})
    assert (profile['text'], profile['author'], profile['url']) == (WITHHELD, '', '')
    web = public_post({**post, 'id': 'web-2', 'platform': 'News', 'url': 'https://example.com', 'text': 'example.com: Title — long excerpt'})
    assert web['text'] == 'example.com: Title'


def test_neo4j_browser_release_is_complete_and_licensed():
    folder = ROOT/'docs/neo4j'
    release = json.loads((folder/'release.json').read_text(encoding='utf-8'))
    assert release['license'] == 'GPL-3.0' and 'GNU GENERAL PUBLIC LICENSE' in (folder/'LICENSE').read_text(encoding='utf-8')
    assert all((folder/name).is_file() for name in release['scripts'])
    assert list(folder.glob('bolt-worker-*.js'))
