"""Rebuild private run.rl cartridges as public copies, and export them for the browser viewer.

Every node and relationship is kept. Third-party text is not republished: X posts and
Polymarket comments become a pointer to their source, web excerpts are cut to their title,
and personal profile pages lose their text, author and address. Each copy is written to a
new file, so removed text cannot survive in the store's history.

Usage: python scripts/publish_graphs.py            (needs the ignored PREDICTIONS/ and data/ folders)
       python scripts/publish_graphs.py --viewer   (only re-exports the published graphs)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cascade.graph import Graph
from cascade.proof import verify

BATCH = ROOT/'PREDICTIONS/2026-12-08_1600-to-2026-12-09_1600'
PUBLIC_BATCH = ROOT/'evidence/dec8-swarm-batch'
DEC4 = ROOT/'data/runs/run-6bc2883aa988'
PUBLIC_DEC4 = ROOT/'evidence/signed-live-forecast'
VIEWER = ROOT/'docs/graphs'
PROFILE = re.compile(r'^https?://([\w-]+\.)?linkedin\.com/', re.I)
WITHHELD = 'Personal profile page returned by web search. Withheld from the public copy.'


def public_post(post):
    """Return the publishable version of one SocialPost node."""
    post = dict(post)
    url, text = post.get('url') or '', post.get('text') or ''
    if PROFILE.match(url):
        return {**post, 'text': WITHHELD, 'author': '', 'url': ''}
    if post['platform'] == 'X':
        return {**post, 'text': f"X post by @{post['author']}. Text not republished; open the source link to read it."}
    if post['id'].startswith('comment-'):
        return {**post, 'text': 'Public Polymarket comment. Text not republished; see the market page.', 'author': ''}
    if post['id'].startswith('web-') or len(text) > 250:
        text = text.split(' — ')[0]
    return {**post, 'text': text[:250]}


def public_copy(source, target):
    original = Graph(source, read_only=True)
    try:
        nodes = original.query('MATCH (n) RETURN elementId(n) AS e, labels(n)[0] AS label, properties(n) AS p')
        edges = original.query('MATCH (a)-[r]->(b) RETURN elementId(a) AS a, elementId(b) AS b, type(r) AS type, properties(r) AS p')
    finally:
        original.close()
    if target.exists():
        target.unlink()
    graph = Graph(target)
    try:
        keys, profiles = {}, 0
        for label in sorted({n['label'] for n in nodes if 'id' in n['p']}):
            graph.query(f'CREATE CONSTRAINT {label.lower()}_id IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE', write=True)
        for node in nodes:
            p = dict(node['p'])
            if node['label'] == 'SocialPost':
                p = public_post(p)
            if node['label'] == 'Source' and PROFILE.match(p['url']):
                profiles += 1
                p = {'id': f'withheld-profile-{profiles}', 'url': ''}
            if 'provider_run_ref' in p:
                p['provider_run_ref'] = ''
            keys[node['e']] = (node['label'], p.get('id'))
            graph.query(f"CREATE (n:{node['label']}) SET n=$p", {'p': p}, write=True)
        for edge in edges:
            (la, a), (lb, b) = keys[edge['a']], keys[edge['b']]
            # Outcome is the only node without an id, and a run has at most one.
            match = f'MATCH (a:{la} {{id:$a}}), (b:{lb}' + (' {id:$b})' if b is not None else ')')
            graph.query(f"{match} CREATE (a)-[r:{edge['type']}]->(b) SET r=$p", {'a': a, 'b': b, 'p': edge['p']}, write=True)
        counts = [graph.query(q)[0]['c'] for q in ('MATCH (n) RETURN count(n) AS c', 'MATCH ()-[r]->() RETURN count(r) AS c')]
    finally:
        graph.close()
    if counts != [len(nodes), len(edges)]:
        raise ValueError(f'{target}: expected {len(nodes)} nodes and {len(edges)} relationships, wrote {counts}')
    return counts


def full_graph(graph):
    """Every node and relationship for Neo4j Browser. Embeddings are numbers for search, not for reading."""
    nodes = graph.query('MATCH (n) RETURN elementId(n) AS key, labels(n)[0] AS label, properties(n) AS properties')
    keys = {node['key']: i for i, node in enumerate(nodes)}
    for i, node in enumerate(nodes):
        node['key'] = i
        node['properties'] = {k: v for k, v in node['properties'].items() if k != 'embedding' and v not in (None, '')}
    edges = graph.query('MATCH (a)-[r]->(b) RETURN elementId(a) AS a, type(r) AS type, elementId(b) AS b, properties(r) AS properties')
    return {'nodes': nodes, 'relationships': [{'from': keys[e['a']], 'type': e['type'], 'to': keys[e['b']], 'properties': e['properties']} for e in edges]}


def literal(value):
    if isinstance(value, dict):
        return '{' + ', '.join(f'`{k}`: {literal(v)}' for k, v in value.items()) + '}'
    if isinstance(value, list):
        return '[' + ', '.join(map(literal, value)) + ']'
    return json.dumps(value, ensure_ascii=False)


def cypher_script(full, title):
    """A script that recreates the graph in any Neo4j database."""
    lines = [f'// Cascade Lab: {title}', '// Run this in an EMPTY Neo4j database. Running it twice creates the graph twice.']
    labels = {node['key']: node['label'] for node in full['nodes']}
    for label in sorted(set(labels.values())):
        rows = [{'key': n['key'], 'p': n['properties']} for n in full['nodes'] if n['label'] == label]
        lines.append(f'UNWIND {literal(rows)} AS row CREATE (n:{label}) SET n = row.p, n._key = row.key;')
    groups = {}
    for r in full['relationships']:
        groups.setdefault((labels[r['from']], r['type'], labels[r['to']]), []).append({'a': r['from'], 'b': r['to'], 'p': r['properties']})
    for (a, kind, b), rows in groups.items():
        lines.append(f'UNWIND {literal(rows)} AS row MATCH (a:{a} {{_key: row.a}}), (b:{b} {{_key: row.b}}) CREATE (a)-[r:{kind}]->(b) SET r = row.p;')
    lines.append('MATCH (n) WHERE n._key IS NOT NULL REMOVE n._key;')
    return '\n'.join(lines) + '\n'


def write_json(path, value, **options):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, **options), encoding='utf-8', newline='\n')


def main(viewer_only=False):
    runs = [(BATCH/item['slug'], PUBLIC_BATCH/item['slug'])
            for item in json.loads((ROOT/'docs/live-batch-validation.json').read_text(encoding='utf-8'))['markets']]
    runs.append((DEC4, PUBLIC_DEC4))
    index = []
    for source, target in runs:
        if not viewer_only:
            public_copy(source/'run.rl', target/'run.rl')
        graph = Graph(target/'run.rl', read_only=True)
        try:
            network, export, full = graph.network(), graph.export(), full_graph(graph)
        finally:
            graph.close()
        if not verify(target, graph_predictions=export)['graph_match']:
            raise ValueError(f'{target}: public graph does not match the signed predictions')
        slug = network['market']['slug']
        write_json(VIEWER/f'{slug}.json', network, separators=(',', ':'))
        write_json(VIEWER/f'neo4j/{slug}.json', full, separators=(',', ':'))
        (target/'graph.cypher').write_text(cypher_script(full, network['market']['question']), encoding='utf-8', newline='\n')
        index.append({'id': slug, 'title': network['market']['question'], 'provenance': export['provenance'],
                      'store': target.relative_to(ROOT).as_posix()+'/run.rl'})
        print(slug, len(full['nodes']), len(full['relationships']))
    write_json(VIEWER/'index.json', index, indent=1)
    if not viewer_only:
        public_copy(BATCH/'audit.rl', PUBLIC_BATCH/'audit.rl')


if __name__ == '__main__':
    main(viewer_only='--viewer' in sys.argv[1:])
