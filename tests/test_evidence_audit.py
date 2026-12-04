from itertools import combinations
from pathlib import Path

import pytest

from cascade.graph import Graph

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('scenario', ['viral-fakeout', 'durable-consensus', 'polarised-stalemate'])
def test_evidence_footprint_matches_independent_edge_walk(scenario):
    graph = Graph(ROOT / 'artifacts' / scenario / 'run.rl', read_only=True)
    try:
        network = graph.network()
        audit = graph.evidence_audit()
        finals = [n['id'] for n in network['nodes'] if n['cohort'] == 'networked' and n['round'] == 3]
        edges = network['edges']
        direct = {node: {e['target'] for e in edges if e['source'] == node and e['type'] == 'SEEDED_BY'} for node in finals}
        footprint = {}
        for node in finals:
            frontier = {node}
            origins = set(frontier)
            for _ in range(2):
                frontier = {e['target'] for e in edges if e['source'] in frontier and e['type'] == 'INFLUENCED_BY'}
                origins |= frontier
            footprint[node] = {e['target'] for e in edges if e['source'] in origins and e['type'] == 'SEEDED_BY'}
        assert audit['final_decisions'] == 10
        assert audit['total_pairs'] == 45
        assert audit['shared_seed_pairs'] == sum(bool(a & b) for a, b in combinations(footprint.values(), 2))
        assert audit['without_seed_path'] == sum(not v for v in footprint.values())
        assert audit['inherited_only'] == sum(bool(footprint[k]) and not direct[k] for k in finals)
        for seed in audit['seeds']:
            assert seed['reach'] == sum(seed['id'] in value for value in footprint.values())
            assert seed['direct'] == sum(seed['id'] in value for value in direct.values())
    finally:
        graph.close()


def test_evidence_footprint_handles_missing_seed_paths_and_inherited_only():
    graph = Graph(':memory:')
    try:
        graph.query("CREATE (a:Decision {id:'a',group:'networked',round:3}), (b:Decision {id:'b',group:'networked',round:3}), (c:Decision {id:'c',group:'networked',round:3}), (p:Decision {id:'prior',group:'networked',round:2}), (s:SocialPost {id:'s'}), (unused:SocialPost {id:'unused'}), (a)-[:SEEDED_BY]->(s), (b)-[:INFLUENCED_BY]->(p), (p)-[:SEEDED_BY]->(s)", write=True)
        audit = graph.evidence_audit()
        assert audit['with_seed_path'] == 2
        assert audit['without_seed_path'] == 1
        assert audit['inherited_only'] == 1
        assert audit['shared_seed_pairs'] == 1 and audit['total_pairs'] == 3
        assert audit['seeds'] == [{'id': 's', 'reach': 2, 'direct': 1}, {'id': 'unused', 'reach': 0, 'direct': 0}]
    finally:
        graph.close()
