"""Reproduce the headline result from the published graphs: no key, no network, read-only."""
import json
import sys

from .graph import Graph
from .proof import verify


def run(root, bet):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')  # Windows consoles may not support every character.
    index = root/'docs/graphs/index.json'
    if not index.exists():
        print('Run this from the repository folder (docs/graphs/index.json not found).')
        return 1
    items = [item for item in json.loads(index.read_text(encoding='utf-8')) if item['store'].startswith('evidence/dec8-swarm-batch/')]
    if bet not in {item['id'] for item in items}:
        print('Unknown prediction. Choose one of:', *(item['id'] for item in items), sep='\n  ')
        return 1
    print(f'Opening {len(items)} real predictions, one Relate file each. Read-only, no network, no key.\n')
    print(f"{'Prediction':<50} {'Signature':<10} {'Cited':>6} {'Reached':>8} {'Hidden':>7}")
    direct = reached = valid = 0
    for item in items:
        store = root/item['store']
        graph = Graph(store, read_only=True)
        try:
            result = graph.check_consensus()
            proof = verify(store.parent, graph_predictions=graph.export())
        finally:
            graph.close()
        ok = bool(proof['valid'] and proof['graph_match'])
        valid += ok
        direct += result['source_links_cited_directly']
        reached += result['source_links_including_other_AIs']
        print(f"{item['title'][:49]:<50} {'valid' if ok else 'INVALID':<10} {result['source_links_cited_directly']:>6} {result['source_links_including_other_AIs']:>8} {result['hidden_share']:>7.0%}")
        if item['id'] == bet:
            detail = result
    print(f"{'Total':<50} {f'{valid}/{len(items)}':<10} {direct:>6} {reached:>8} {1-direct/reached:>7.0%}")
    print('\nCited   = source-to-answer links where the final answer cites the source itself.')
    print('Reached = the same, also following INFLUENCED_BY citations between AIs.')
    top = detail['sources'][0]
    print(f"\nDetail: {detail['question']}")
    print(f"  Final answers: {detail['answers_leaning_no']} NO, {detail['answers_leaning_yes']} YES. Pairs sharing a source: {detail['answer_pairs_sharing_a_source']} of {detail['answer_pairs']}.")
    print(f"  Most hidden source: {top['author'] or top['seed']} ({top['seed']}) reaches {top['final_AIs_reached']} of {detail['final_answers']} final answers; {top['cite_it_directly']} cite it.")
    if detail['example_hidden_path']:
        print('  One recorded path: ' + ' -> '.join(detail['example_hidden_path']))
    print('\nCitations are reported by the AIs. They show recorded influence, not causation.')
    return 0 if valid == len(items) else 1
