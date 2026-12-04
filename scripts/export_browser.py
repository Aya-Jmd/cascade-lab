"""Export bounded graph projections from Relate, not from cached scorecards."""
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cascade.graph import Graph

for path in sorted((ROOT/'artifacts').iterdir()):
    if not (path/'run.rl').exists():continue
    graph=Graph(path/'run.rl',read_only=True)
    try:
        value={'id':path.name,'provenance':'synthetic-fixture','graph':graph.network(),'predictions':graph.export()}
    finally:graph.close()
    (path/'browser-graph.json').write_text(json.dumps(value,indent=2),encoding='utf-8')
print('Exported three Relate graph projections for browser-only inspection.')
