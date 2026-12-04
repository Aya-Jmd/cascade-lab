import shutil
from pathlib import Path

import pytest

from cascade.graph import Graph

ROOT = Path(__file__).resolve().parents[1]


def test_readonly_inspection_preserves_bytes_and_refuses_writes(tmp_path):
    store = tmp_path / 'inspect.rl'
    shutil.copyfile(ROOT / 'artifacts/viral-fakeout/run.rl', store)
    original = store.read_bytes()
    graph = Graph(store, read_only=True)
    try:
        graph.scorecard()
        graph.network()
        graph.evidence_audit()
        graph.trace('Which sentiment personas flipped in round 2?')
        graph.export()
        # The engine must reject mutation even without the adapter's write hint.
        with pytest.raises(Exception, match='(?i)read.?only'):
            graph.query('CREATE (:Unwanted {id:1})')
    finally:
        graph.close()
    assert store.read_bytes() == original


def test_readonly_missing_store_is_never_created(tmp_path):
    store = tmp_path / 'absent' / 'missing.rl'
    with pytest.raises(Exception):
        Graph(store, read_only=True)
    assert not store.parent.exists()
