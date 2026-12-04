"""Resolution scoring and cautious model/persona summaries from stored predictions."""
import json
from pathlib import Path

from .graph import Graph
from .market import GAMMA,get_json,outcome
from .models import now
from .proof import verify


def resolve(directory):
    directory=Path(directory)
    graph=Graph(directory/'run.rl')
    try:
        prediction=graph.export()
        if prediction['provenance']=='synthetic-fixture':
            raise ValueError('Synthetic cases cannot be resolved through the live API')
        if not verify(directory,graph_predictions=prediction)['valid']:
            raise ValueError('Prediction integrity must pass before resolution scoring')
        raw=get_json(GAMMA+'/markets/slug/'+prediction['market']['slug'])
        resolved=outcome(raw)
        if resolved['resolved']:
            graph.record_outcome(resolved)
            (directory/'outcome.json').write_text(json.dumps({'normalized':resolved,'raw_market':raw},indent=2),encoding='utf-8')
        return {**resolved,'rankings':graph.rankings() if resolved['resolved'] else []}
    finally:graph.close()


def calibration(directories):
    groups={};markets=[];unverified=[]
    for path in map(Path,directories):
        graph=Graph(path/'run.rl',read_only=True)
        try:
            export=graph.export()
            proof=verify(path,graph_predictions=export)
            if export['provenance']=='synthetic-fixture' or not proof['valid']:
                unverified.append({'path':str(path),'reason':'synthetic or failed integrity'});continue
            resolved=graph.query('MATCH (o:Outcome) RETURN o.y AS y')
            if not resolved:
                unverified.append({'path':str(path),'reason':'unresolved'});continue
            if not proof['public_timestamp_verified'] or not proof['timestamp'].get('before_scheduled_end'):
                unverified.append({'path':str(path),'reason':'independent timing before scheduled end not verified'});continue
            slug=export['market']['slug']
            if slug in markets:raise ValueError('Duplicate market would over-count the evaluation')
            markets.append(slug)
            for d in graph.query("MATCH (d:Decision {group:'networked',round:3}),(o:Outcome) RETURN d.archetype AS archetype,d.model AS model,d.p_yes AS p_yes,d.brier AS brier,o.y AS y"):
                key=(d['archetype'],d['model'])
                bucket=groups.setdefault(key,{'brier':[],'hits':[],'markets':set()})
                bucket['brier'].append(d['brier']);bucket['hits'].append(int((d['p_yes']>=.5)==bool(d['y'])));bucket['markets'].add(slug)
        finally:graph.close()
    rows=[{'archetype':kind,'model':model,'mean_brier':sum(v['brier'])/len(v['brier']),'hit_rate':sum(v['hits'])/len(v['hits']),'decisions':len(v['brier']),'markets':len(v['markets'])} for (kind,model),v in groups.items()]
    rows.sort(key=lambda r:r['mean_brier'])
    enough=len(markets)>=3 and not unverified and {r['archetype'] for r in rows}=={'fundamentals','sentiment','contrarian'}
    assignments={kind:next(r['model'] for r in rows if r['archetype']==kind) for kind in ['fundamentals','sentiment','contrarian']} if enough else None
    return {'created_at':now(),'status':'provisional-smoke-lock' if enough else 'insufficient-evidence','markets':markets,'rankings':rows,'assignments':assignments,'excluded_or_unverified':unverified,
            'limitation':'Three markets can test the plumbing; they cannot establish predictive skill or independence. Timing is checked against scheduled end, not an independently established real-world event time.'}
