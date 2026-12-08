"""Prospective batches, signed forecast dossiers and a separate outcome audit."""
from __future__ import annotations
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import html
import json
from pathlib import Path
import re
import secrets
import threading
import tempfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .antinuous import Antinuous
from .engine import effective_model_for, orchestrate, persist_run, time_context
from .evaluation import create_protocol, instant
from .graph import Graph
from .market import binary_market
from .models import canonical, fingerprint, now
from .native_provider import NativeProvider
from .proof import seal, verify
from .resolution import read_resolution
from .sandbase_provider import DEFAULT_SANDBASE_MODEL, SandBaseLLMClient, SandBaseProvider
from .storage import write_json

try:
    PARIS = ZoneInfo('Europe/Paris')
except ZoneInfoNotFoundError:
    # Windows may lack an IANA database. neo4j already installs the pinned pytz
    # database; read its TZif file through the standard ZoneInfo implementation.
    import pytz
    with (Path(pytz.__file__).parent/'zoneinfo/Europe/Paris').open('rb') as zone:
        PARIS = ZoneInfo.from_file(zone,key='Europe/Paris')
MODEL = 'deepseek-v4.1-flash-1017'
ALLOWED_LIVE_PROVENANCES = {'antinuous-live-uncalibrated', 'sandbase-live-uncalibrated'}
BATCH_ID_RE = re.compile(r'\d{4}-\d{2}-\d{2}(?:_\d{4}-to-\d{4}-\d{2}-\d{2}_\d{4})?')


def validate_batch_id(batch_id):
    if not isinstance(batch_id, str) or not BATCH_ID_RE.fullmatch(batch_id):
        raise ValueError('Identifiant de lot invalide (attendu AAAA-MM-JJ ou fenêtre datée)')
    return batch_id


def date_window(day):
    if not isinstance(day, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
        raise ValueError('La date doit être au format AAAA-MM-JJ')
    start = datetime.fromisoformat(day).replace(tzinfo=PARIS)
    return start, start+timedelta(days=1)


def rolling_window(reference=None, *, start_hour=16, hours=24):
    """Window from today at start_hour (Europe/Paris) through start_hour+hours."""
    current = (reference or datetime.now(PARIS)).astimezone(PARIS)
    start = current.replace(hour=start_hour, minute=0, second=0, microsecond=0)
    return start, start + timedelta(hours=hours)


def rolling_batch_id(start, end):
    return f"{start.astimezone(PARIS).strftime('%Y-%m-%d_%H%M')}-to-{end.astimezone(PARIS).strftime('%Y-%m-%d_%H%M')}"


def batch_window_from_state(directory_name, state=None):
    if state and state.get('window_start') and state.get('window_end'):
        start = datetime.fromisoformat(str(state['window_start']).replace('Z', '+00:00'))
        end = datetime.fromisoformat(str(state['window_end']).replace('Z', '+00:00'))
        return start, end, True
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}_\d{4}-to-\d{4}-\d{2}-\d{2}_\d{4}', directory_name):
        left, right = directory_name.split('-to-')
        start = datetime.strptime(left, '%Y-%m-%d_%H%M').replace(tzinfo=PARIS)
        end = datetime.strptime(right, '%Y-%m-%d_%H%M').replace(tzinfo=PARIS)
        return start, end, True
    start, end = date_window(directory_name)
    return start, end, False


def event_family(market):
    slug = market['slug']
    # Different assets in the same short crypto window are not independent events.
    crypto = re.fullmatch(r'(?:btc|eth|sol|xrp)-updown-(5m|15m|1h|1d)-(\d+)', slug)
    if crypto:
        return 'crypto-window-'+crypto.group(1)+'-'+crypto.group(2)
    events = market.get('events') or []
    game=market.get('gameId') or (events[0].get('gameId') if events else None)
    if game:return 'sports-game-'+str(game)
    if re.search(r'\b(?:bitcoin|ethereum|solana|xrp)\b',market.get('question',''),re.I) and market.get('endDate'):
        return 'crypto-price-window-'+market['endDate']
    return str(events[0].get('id') or events[0].get('slug')) if events else slug


def select_markets(candidates, day=None, *, window=None, limit=20, at=None):
    if window is not None:
        start, end = window
        inclusive_end = True
    else:
        start, end = date_window(day)
        inclusive_end = False
    at = at or datetime.now(timezone.utc)
    eligible, rejected, seen = [], Counter(), set()
    for market in candidates:
        try:
            slug = market['slug']
            if slug in seen:
                continue
            seen.add(slug)
            _, prices, _, yes_index = binary_market(market)
            deadline = datetime.fromisoformat(market['endDate'].replace('Z','+00:00'))
            if deadline.tzinfo is None or (not (start < deadline <= end) if inclusive_end else not (start <= deadline < end)):
                rejected['hors date cible'] += 1; continue
            if deadline <= at+timedelta(minutes=30):
                rejected['délai insuffisant'] += 1; continue
            if market.get('closed') is not False or market.get('active') is not True or market.get('acceptingOrders') is not True:
                rejected['marché non ouvert'] += 1; continue
            if market.get('umaResolutionStatus') in {'proposed','disputed','resolved','settled'} or market.get('resolutionStatus') == 'resolved':
                rejected['résolution déjà engagée'] += 1; continue
            yes_p = float(prices[yes_index])
            if not 0 < yes_p < 1:
                rejected['prix déjà extrême'] += 1; continue
            # Path-dependent intraday barrier bets can already be decided while
            # still accepting orders. Do not turn them into hindsight forecasts.
            if re.search(r'\b(?:dip|reach|hit)\b',market.get('question',''),re.I):
                rejected['barrière possiblement déjà atteinte'] += 1; continue
            game_start = market.get('gameStartTime')
            if game_start and instant(game_start) <= at.timestamp():
                rejected['événement sportif déjà commencé'] += 1; continue
            # Sports endDate often means kickoff, not the final whistle. Keep a
            # conservative four-hour completion window inside the target window.
            # This is a selection assumption, never a fabricated resolution time.
            if game_start and instant(game_start)+4*3600 >= end.timestamp():
                rejected['fin sportive probablement après la date cible'] += 1; continue
            eligible.append(market)
        except (KeyError, ValueError, TypeError, OverflowError):
            rejected['format non pris en charge'] += 1
    def uncertainty_tier(m):
        _, prices, _, yi = binary_market(m)
        p = float(prices[yi])
        return 0 if 0.02 <= p <= 0.98 else 1
    # Deterministic ordering and family diversification are frozen before inference.
    eligible.sort(key=lambda m:(uncertainty_tier(m), -float(m.get('liquidityNum') or m.get('liquidity') or 0), m['endDate'], m['slug']))
    chosen, families = [], set()
    for market in eligible:
        family = event_family(market)
        if family not in families:
            chosen.append(market);families.add(family)
            if len(chosen) == limit:break
    if len(chosen) < limit:
        used={m['slug'] for m in chosen}
        chosen.extend(m for m in eligible if m['slug'] not in used)
        chosen=chosen[:limit]
    chosen.sort(key=lambda m:(m['endDate'],m['slug']))
    rule = (
        f'Open supported binary markets ending strictly after {start.isoformat()} and by {end.isoformat()}; prioritize active uncertainty (2%-98%), rank by liquidity, diversify event families, freeze selection before inference.'
        if inclusive_end else
        'Open supported binary markets with scheduled end on the target Paris date; rank by liquidity, diversify event families, freeze selection before inference. Sports must start at least four hours before the next Paris day. Actual completion and official resolution can be delayed. No outcome-based selection.'
    )
    return chosen, {'captured_candidates':len(candidates),'eligible_markets':len(eligible),
                    'selected_markets':len(chosen),'excluded':dict(rejected),
                    'window_start':start.isoformat(),'window_end':end.isoformat(),
                    'selection_rule':rule}


def forecast_summary(snapshot, rows, judge):
    summaries={}
    for name, selected in [('control',[r for r in rows if r['group']=='control']),
                           ('final',[r for r in rows if r['group']=='networked' and r['round']==3])]:
        if len(selected)!=10:raise ValueError('Une cohorte finale doit contenir exactement dix décisions')
        yes=sum(r['p_yes']>=.5 for r in selected)
        summaries[name]={'agents':10,'yes':yes,'no':10-yes,'mean_p_yes':sum(r['p_yes'] for r in selected)/10,
                         'abstentions':0,'rule':'Vote YES si p_yes >= 0.5, sinon NO. Les égalités 0.5 sont explicitement classées YES.'}
    return {'market_slug':snapshot['market']['slug'],'question':snapshot['market']['question'],
            'market_url':snapshot['market'].get('source_url') or 'https://polymarket.com/event/'+snapshot['market']['slug'],'scheduled_end':snapshot['market']['endDate'],
            'snapshot_at':snapshot['snapshot_at'],'data_provider':snapshot.get('data_provider','Polymarket'),
            'market_p_yes':snapshot['market']['yes_price'],'judge':{'choice':judge['call'],'p_yes':judge['p_yes'],'model':judge['model']},
            'cohorts':summaries,'primary_forecast':'judge',
            'warning':'Prévision expérimentale. Les rôles peuvent partager le même modèle et les mêmes biais. Nombre d’agents et nombre de marchés ne sont pas un nombre de preuves indépendantes.'}


def graph_svg(graph, title, digest):
    """Snapshot actual queried nodes and links, including Judge synthesis when present."""
    posts=graph['posts'];nodes=[n for n in graph['nodes'] if n['cohort']=='networked']
    judge=graph.get('judge')
    market=graph.get('market')
    width=1280 if judge else 1100
    height=max(720,140+len(posts)*55)
    pos={p['id']:(75,140+(i+.5)*(height-240)/max(1,len(posts))) for i,p in enumerate(posts)}
    pos.update({n['id']:(270+(n['round']-1)*245,150+(int(n['persona'][1:])-1)*(height-250)/9) for n in nodes})
    if judge:
        pos['judge']=(1070, height/2)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<rect width="100%" height="100%" fill="#101924"/>',
           '<style>text{font-family:Arial,sans-serif;fill:#c9d7e9;font-size:13px}.heading{font-size:19px;font-weight:bold}.sub{font-size:12px;fill:#8fa6c2}</style>',
           '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10" fill="#9aaeca"/></marker></defs>',
           f'<text x="25" y="35" class="heading">{html.escape(title[:100])}</text>',
           '<text x="25" y="62" class="sub">Relate : flèches de la source citée vers son lecteur (SEEDED_BY / INFLUENCED_BY) puis synthèse WEIGHED du juge.</text>']
    columns=[('SOURCES',75),('TOUR 1',270),('TOUR 2',515),('TOUR 3',760)]
    if judge:
        columns.append(('JUGE FINAL',1070))
    for label,x in columns:
        parts.append(f'<text x="{x}" y="108" text-anchor="middle">{label}</text>')
    count=0
    for edge in graph['edges']:
        if edge.get('inferred') is True or edge['type'] not in {'INFLUENCED_BY','SEEDED_BY'} or edge['source'] not in pos or edge['target'] not in pos:continue
        x,y=pos[edge['target']];a,b=pos[edge['source']]
        parts.append(f'<path d="M{x+14},{y} C{(x+a)/2},{y} {(x+a)/2},{b} {a-18},{b}" fill="none" stroke="#6380a3" opacity=".65" marker-end="url(#arrow)"/>');count+=1
    if judge:
        jx, jy = pos['judge']
        for n in nodes:
            if n['round'] == 3 and n['id'] in pos:
                nx, ny = pos[n['id']]
                parts.append(f'<path d="M{nx+18},{ny} C{(nx+jx)/2},{ny} {(nx+jx)/2},{jy} {jx-24},{jy}" fill="none" stroke="#8fb877" stroke-dasharray="4 4" opacity=".55" marker-end="url(#arrow)"/>')
    colors={'fundamentals':'#8eb9ff','sentiment':'#d1ef86','contrarian':'#c7a1ef'}
    for node in posts+nodes:
        x,y=pos[node['id']];color=colors.get(node.get('archetype'),'#a8b7ca')
        parts.append(f'<g><title>{html.escape(str(node.get("text","")))}</title><circle cx="{x}" cy="{y}" r="16" fill="#152235" stroke="{color}" stroke-width="2"/>')
        if 'p_yes' in node:
            label=f'{node["persona"]} : {node["p_yes"]*100:.1f} %'
        else:
            plat=node.get('platform','')
            label=f'{plat}: {node["id"]}' if plat else node['id']
        parts.append(f'<text x="{x+22}" y="{y+5}">{html.escape(label[:34])}</text></g>')
    if judge:
        jx, jy = pos['judge']
        jcolor = '#d1ef86' if judge['call'] == 'YES' else '#e59f8d'
        parts.append(f'<g><title>{html.escape(str(judge.get("rationale","")))}</title><rect x="{jx-22}" y="{jy-22}" width="44" height="44" rx="10" fill="#1a2c23" stroke="{jcolor}" stroke-width="2.5"/>')
        parts.append(f'<text x="{jx}" y="{jy+4}" text-anchor="middle">{html.escape(judge["call"])}</text>')
        parts.append(f'<text x="{jx}" y="{jy+42}" text-anchor="middle">{judge["p_yes"]*100:.1f} % YES</text>')
        if market and market.get('yes_price') is not None:
            parts.append(f'<text x="{jx}" y="{jy+62}" text-anchor="middle" class="sub">Marché : {market["yes_price"]*100:.1f} %</text>')
        parts.append('</g>')
    if not posts:parts.append('<text x="25" y="180">Aucun commentaire</text><text x="25" y="202">social demandé</text>')
    parts.append(f'<text x="25" y="{height-55}">{len(nodes)} décisions et {count} liens enregistrés affichés. Les décisions témoins restent dans run.rl.</text>')
    parts.append(f'<text x="25" y="{height-25}">SHA-256 prévision : {digest}</text></svg>')
    return ''.join(parts)


def dossier(directory):
    directory=Path(directory)
    snapshot=json.loads((directory/'snapshot.json').read_text(encoding='utf-8'))
    graph=Graph(directory/'run.rl',read_only=True)
    try:
        export=graph.export();proof=verify(directory,graph_predictions=export)
        if not proof['valid']:raise ValueError('La prévision doit être intacte avant son export')
        if fingerprint({k:v for k,v in snapshot.items() if k!='snapshot_sha256'})!=export['market']['snapshot_sha256']:
            raise ValueError('Capture différente de la prévision signée')
        view=graph.network()
    finally:graph.close()
    path=directory/'forecast'
    signed_rows=[{**d,'group':d['cohort'],'p_yes':d['p_yes_ppm']/1_000_000} for d in export['decisions']]
    signed_judge={**export['judge'],'p_yes':export['judge']['p_yes_ppm']/1_000_000}
    summary=forecast_summary(snapshot,signed_rows,signed_judge)
    summary['provenance']=export['provenance']
    summary.update({'schema_version':1,'kind':'forecast-dossier','generated_at':now(),
                    'forecast_sha256':proof['sha256'],'run_graph_sha256':hashlib.sha256((directory/'run.rl').read_bytes()).hexdigest(),
                    'independent_timestamp_verified':proof['public_timestamp_verified'],
                    'timestamp':proof.get('timestamp')})
    if path.exists():
        previous=json.loads((path/'predictions.json').read_text(encoding='utf-8'))
        if not verify(path)['valid'] or any(previous[k]!=summary[k] for k in ['forecast_sha256','provenance','question','market_slug','market_url','scheduled_end','snapshot_at','data_provider','market_p_yes','judge','cohorts','primary_forecast']):
            raise ValueError('Dossier différent des valeurs de la prévision originale signée')
        summary=previous
    else:
        temporary=Path(tempfile.mkdtemp(prefix='.forecast-',dir=directory))
        # Leave an interrupted hidden staging directory for inspection; never
        # expose a partially sealed dossier as the completed forecast directory.
        seal(summary,temporary)
        temporary.replace(path)
    (directory/'graph.svg').write_text(graph_svg(view,summary['question'],proof['sha256']),encoding='utf-8')
    posts = snapshot.get('posts', [])
    platforms = sorted({str(p.get('platform', 'Unknown')) for p in posts})
    judge_rationale = (view.get('judge') or {}).get('rationale', '')
    lines=['# '+summary['question'],'','Provenance : '+summary['provenance'],'',f"Prévision principale : **{summary['judge']['choice']}**, probabilité YES **{summary['judge']['p_yes']*100:.2f} %** (marché figé : **{summary['market_p_yes']*100:.2f} %**).",'',
           '- Marché : '+summary['market_url'],'- Capture UTC : '+summary['snapshot_at'],'- Fin prévue : '+summary['scheduled_end'],
           f'- Sources sociales capturées : {len(posts)}' + (f" ({', '.join(platforms)})" if platforms else ''),
           '- Modèle juge : '+summary['judge']['model'],
           '- Prévision complète SHA-256 : '+summary['forecast_sha256'],
           '- Horodatage indépendant vérifié : '+str(summary['independent_timestamp_verified']),'',
           '| Cohorte | YES | NO | Moyenne YES |','|---|---:|---:|---:|']
    for name,c in summary['cohorts'].items():lines.append(f"| {name} | {c['yes']} | {c['no']} | {c['mean_p_yes']*100:.2f} % |")
    if judge_rationale:
        lines += ['', '## Raisonnement du juge', '', judge_rationale]
    if posts:
        lines += ['', '## Extraits sociaux capturés (données figées)', '']
        for p in posts[:8]:
            lines.append(f"- `{p['id']}` ({p.get('platform', '')}): {str(p.get('text',''))[:220]} — {p.get('url','')}")
    lines+=['','![Graphe de citations](graph.svg)','',summary['warning'],'','Les dates de clôture prévues ne prouvent pas le moment où le résultat est devenu connu.']
    (directory/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return summary


def append_audit(batch_root, run_directory):
    batch_root=Path(batch_root);directory=Path(run_directory)
    summary=dossier(directory)
    proof=verify(directory)
    record={'id':summary['market_slug'],'slug':summary['market_slug'],'question':summary['question'],'forecast_sha256':summary['forecast_sha256'],
            'snapshot_at':summary['snapshot_at'],'sealed_at':summary['generated_at'],
            'scheduled_end':summary['scheduled_end'],'market_p_yes_ppm':round(summary['market_p_yes']*1_000_000),
            'p_yes_ppm':round(summary['judge']['p_yes']*1_000_000),
            'choice':summary['judge']['choice'],'yes':summary['cohorts']['final']['yes'],'no':summary['cohorts']['final']['no'],
            'control_mean_ppm':round(summary['cohorts']['control']['mean_p_yes']*1_000_000),
            'final_mean_ppm':round(summary['cohorts']['final']['mean_p_yes']*1_000_000)}
    graph=Graph(batch_root/'audit.rl')
    try:
        graph.query('CREATE CONSTRAINT forecast_id IF NOT EXISTS FOR (n:Forecast) REQUIRE n.id IS UNIQUE',write=True)
        fields=['forecast_sha256','slug','snapshot_at','sealed_at','scheduled_end','p_yes_ppm','choice','yes','no']
        existing=graph.query('MATCH (f:Forecast {id:$id}) RETURN '+','.join('f.'+k+' AS '+k for k in fields),record)
        if existing:
            if any(existing[0].get(k)!=record[k] for k in fields):raise ValueError('Le registre refuse une autre prévision pour ce marché')
            graph.query('MATCH (f:Forecast {id:$id}) SET f.question=$question, f.market_p_yes_ppm=$market_p_yes_ppm, f.control_mean_ppm=$control_mean_ppm, f.final_mean_ppm=$final_mean_ppm',record,write=True)
        else:
            graph.query('CREATE (:Forecast {id:$id,slug:$slug,question:$question,forecast_sha256:$forecast_sha256,snapshot_at:$snapshot_at,sealed_at:$sealed_at,scheduled_end:$scheduled_end,market_p_yes_ppm:$market_p_yes_ppm,p_yes_ppm:$p_yes_ppm,choice:$choice,yes:$yes,no:$no,control_mean_ppm:$control_mean_ppm,final_mean_ppm:$final_mean_ppm})',record,write=True)
        if proof.get('public_timestamp_verified'):
            t=proof['timestamp'];params={**record,'timestamp':int(t['integrated_time']),'url':t['url']}
            graph.query('MATCH (f:Forecast {id:$id}) MERGE (p:PublicTimestamp {id:$forecast_sha256}) SET p.integrated_time=$timestamp,p.url=$url MERGE (f)-[:TIMESTAMPED_BY]->(p)',params,write=True)
    finally:graph.close()


def write_batch_readme(directory, state):
    directory = Path(directory)
    lines = [
        f"# Lot de prévisions SWARM : {state['id']}",
        '',
        f"- Fournisseur : **{state.get('provider', 'antinuous')}**",
        f"- Modèles figés : persona `{state['models']['persona']}`, juge `{state['models']['judge']}`"
        + (f" (roster SWARM multi-modèles : `{len(state['model_roster'])}` rôles)" if state.get('model_roster') else ''),
        f"- Fenêtre cible : `{state.get('window_start', state['target_date_paris'])}` -> `{state.get('window_end', state['target_date_paris'])}`",
        f"- Sources capturées : X/Twitter=`{state.get('include_x', False)}` · News/Newsletters RSS=`{state.get('include_news', False)}` · Web/Newsletters SandBase=`{state.get('include_web', False)}` · Commentaires=`{state.get('include_comments', False)}`",
        f"- Empreinte protocole SHA-256 : `{state['protocol_sha256']}`",
        '',
        '| # | Marché | Fin UTC | Prix marché | Juge | Prob. YES | Témoin | Tour 3 | État |',
        '|---:|---|---|---:|---|---:|---:|---:|---|',
    ]
    for idx, item in enumerate(state.get('markets', []), 1):
        folder = directory / item['slug']
        market_p = judge_call = judge_p = ctrl_p = final_p = '—'
        if (folder / 'forecast/predictions.json').exists():
            try:
                f = json.loads((folder / 'forecast/predictions.json').read_text(encoding='utf-8'))
                market_p = f"{f['market_p_yes']*100:.1f}%"
                judge_call = f['judge']['choice']
                judge_p = f"{f['judge']['p_yes']*100:.1f}%"
                ctrl_p = f"{f['cohorts']['control']['mean_p_yes']*100:.1f}%"
                final_p = f"{f['cohorts']['final']['mean_p_yes']*100:.1f}%"
            except (ValueError, KeyError, OSError):
                pass
        lines.append(f"| {idx} | [{item['question']}]({item['slug']}/README.md) | {item['endDate']} | {market_p} | {judge_call} | {judge_p} | {ctrl_p} | {final_p} | {item['state']} |")
    lines += [
        '',
        '## Processus SWARM documenté',
        '',
        '1. Sélection déterministe des marchés binaires ouverts dans la fenêtre cible, diversifiée par famille d’événements et priorisant l’incertitude puis la liquidité.',
        '2. Protocole signé (`protocol/predictions.json`, `protocol/proof.json`) avant toute inférence.',
        '3. Capture multi-sources figée (`snapshot.json`) : règles Polymarket + carnet CLOB + tendances X/Twitter + journaux/newsletters RSS/Web.',
        '4. Simulation cognitive SWARM anti-consensus-plat : Contrôle isolé (`r0`, températures et grilles d’analyse distinctes) → Phase 1 Brainstorm (`r1`) → Phase 2 Débat contradictoire & audit d’écho (`r2`) → Phase 3 Re-brainstorm (`r3`) → Arbitre Juge SWARM.',
        '5. Stockage natif dans Relate (`run.rl` par marché et `audit.rl` pour le lot), signature Ed25519 et export SVG (`graph.svg`).',
    ]
    (directory / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def prepare(root, client, day=None, *, window=None, limit=20, provider='antinuous', model=None, judge_model=None,
            model_roster=None, include_x=False, include_news=True, include_web=False, include_comments=False, include_market_dynamics=True, at=None):
    root=Path(root)
    if provider not in {'antinuous', 'sandbase'}:
        raise ValueError('Fournisseur de lot inconnu')
    if model is None:
        model = DEFAULT_SANDBASE_MODEL if provider == 'sandbase' else MODEL
    if judge_model is None:
        judge_model = model
    if window is not None:
        start, end = window
        batch_id = day or rolling_batch_id(start, end)
        validate_batch_id(batch_id)
        now_paris = (at or datetime.now(PARIS)).astimezone(PARIS)
        if end <= now_paris or start.date() < now_paris.date():
            raise ValueError('Choisir une fenêtre future à partir d’aujourd’hui pour éviter une sélection rétrospective')
        target_date_paris = start.astimezone(PARIS).date().isoformat()
    else:
        start, end = date_window(day)
        batch_id = day
        if start.date() <= datetime.now(PARIS).date():
            raise ValueError('Choisir une date future pour éviter une sélection rétrospective')
        target_date_paris = day
    parent=root/'PREDICTIONS'/batch_id
    if parent.exists():raise ValueError('Un lot existe pour cette fenêtre; reprendre le lot existant sans le remplacer')
    raw=[];requests=[]
    listing_complete=False
    for offset in range(0,1000,100):
        page=client.markets(limit=100,offset=offset,active=True,
                            end_date_min=start.astimezone(timezone.utc).isoformat(),end_date_max=end.astimezone(timezone.utc).isoformat(),
                            order='liquidity',ascending=False)
        raw.extend(page);requests.append(client.last_request)
        selected,selection=select_markets(raw,day if window is None else None,window=window,limit=limit,at=at)
        if len(page)<100:
            listing_complete=True;break
        if len({event_family(m) for m in selected})>=limit:break
    selected,selection=select_markets(raw,day if window is None else None,window=window,limit=limit,at=at)
    if not listing_complete and len(selected)<limit:
        raise ValueError('Liste incomplète au plafond de dix pages; impossible de prétendre avoir trouvé tous les marchés')
    selection.update(listing_complete=listing_complete,listing_pages=len(requests),
                     capture_scope=f'Liquidity-descending prefix, at most ten pages; stop after {limit} eligible event families or end of listing. Counts describe captured candidates only.')
    if not selected:raise ValueError('Aucun marché binaire ouvert pris en charge ne finit dans cette fenêtre')
    parent.parent.mkdir(parents=True,exist_ok=True)
    temporary=Path(tempfile.mkdtemp(prefix='.batch-',dir=parent.parent))
    write_json(temporary/'selection.json',{'schema_version':1,'selected_at':now(),'day_paris':target_date_paris,
                                         'window_start':start.isoformat(),'window_end':end.isoformat(),
                                         'summary':selection,'requests':requests,'raw_candidates':raw,
                                         'markets':[{'slug':m['slug'],'question':m['question'],'endDate':m['endDate'],'event_id':event_family(m)} for m in selected]})
    spec={'primary':'judge','market_weight':.75,'minimum_events':30,'persona_model':model,'judge_model':judge_model,
          'markets':[{'slug':m['slug'],'event_id':event_family(m),'cutoff_at':m['endDate']} for m in selected]}
    normalized_roster = {str(k): str(v).strip() for k, v in model_roster.items() if str(v).strip()} if isinstance(model_roster, dict) else None
    if normalized_roster:
        spec['model_roster'] = normalized_roster
    create_protocol(spec,temporary/'protocol')
    state={'schema_version':1,'id':batch_id,'state':'prepared','created_at':now(),'target_date_paris':target_date_paris,
           'window_start':start.isoformat(),'window_end':end.isoformat(),
           'provider':provider,'include_x':bool(include_x),'include_news':bool(include_news),'include_web':bool(include_web),
           'include_comments':bool(include_comments),
           'include_market_dynamics':bool(include_market_dynamics),
           'models':{'persona':model,'judge':judge_model},
           'model_roster':normalized_roster,
           'markets':[{**m,'state':'pending'} for m in json.loads((temporary/'selection.json').read_text(encoding='utf-8'))['markets']],
           'message':'Sélection fixée; lancement prêt après vérification des modèles et autorisation',
           'nominal_model_calls':len(selected)*41,'maximum_model_request_slots':len(selected)*51,
           'selection':selection,'protocol_sha256':fingerprint(json.loads((temporary/'protocol/predictions.json').read_bytes()))}
    write_json(temporary/'batch.json',state)
    write_batch_readme(temporary,state)
    temporary.replace(parent)
    return state


def validate_batch(directory, state):
    """Mutable progress must never change the signed market/model selection."""
    directory=Path(directory)
    validate_batch_id(directory.name)
    protocol=json.loads((directory/'protocol/predictions.json').read_text(encoding='utf-8'))
    if not verify(directory/'protocol')['valid'] or fingerprint(protocol)!=state['protocol_sha256']:
        raise ValueError('Protocole endommagé ou empreinte différente')
    planned=[{'slug':m['slug'],'event_id':m['event_id'],'cutoff_at':m['endDate']} for m in state['markets']]
    if planned!=protocol['markets'] or state['models']!={'persona':protocol['persona_model'],'judge':protocol['judge_model']} or state.get('model_roster')!=protocol.get('model_roster'):
        raise ValueError('La sélection ou les modèles diffèrent du protocole signé')
    if state['id']!=directory.name:
        raise ValueError('Le lot ne correspond pas à son dossier daté')
    start,end,inclusive_end=batch_window_from_state(directory.name,state)
    if not inclusive_end and state.get('target_date_paris')!=directory.name:
        raise ValueError('Le lot ne correspond pas à son dossier daté')
    for m in state['markets']:
        t=instant(m['endDate'])
        if inclusive_end:
            if not start.timestamp() < t <= end.timestamp():
                raise ValueError('Un marché est hors de la fenêtre cible')
        elif not start.timestamp() <= t < end.timestamp():
            raise ValueError('Un marché est hors de la journée cible')
    return protocol


def inspect_batches(root):
    values=[]
    for path in sorted((Path(root)/'PREDICTIONS').glob('*/batch.json'),reverse=True):
        try:
            value=json.loads(path.read_text(encoding='utf-8'));values.append(value)
        except (ValueError,OSError):values.append({'id':path.parent.name,'state':'unreadable','message':'Lot illisible; aucun résultat inventé'})
    return values


def batch_graph(batch_root):
    """Read-only Relate audit.rl + batch market projection for graph visualization."""
    batch_root = Path(batch_root)
    state = json.loads((batch_root / 'batch.json').read_text(encoding='utf-8'))
    validate_batch(batch_root, state)
    forecasts, timestamps, outcomes = [], [], []
    audit_path = batch_root / 'audit.rl'
    if audit_path.exists():
        graph = Graph(audit_path, read_only=True)
        try:
            forecasts = graph.query('MATCH (f:Forecast) RETURN f.id AS id, f.slug AS slug, f.question AS question, f.forecast_sha256 AS forecast_sha256, f.choice AS choice, f.p_yes_ppm AS p_yes_ppm, f.market_p_yes_ppm AS market_p_yes_ppm, f.control_mean_ppm AS control_mean_ppm, f.final_mean_ppm AS final_mean_ppm, f.yes AS yes, f.no AS no, f.scheduled_end AS scheduled_end')
            timestamps = graph.query('MATCH (f:Forecast)-[:TIMESTAMPED_BY]->(p:PublicTimestamp) RETURN f.id AS forecast_id, p.id AS id, p.integrated_time AS integrated_time, p.url AS url')
            outcomes = graph.query('MATCH (f:Forecast)-[:SCORED_AGAINST]->(o:ObservedOutcome) RETURN f.id AS forecast_id, o.id AS id, o.y AS y, o.checked_at AS checked_at')
        finally:
            graph.close()
    return {'batch': state, 'forecasts': forecasts, 'timestamps': timestamps, 'outcomes': outcomes}


class BatchRunner:
    def __init__(self, app):
        self.app=app;self.thread=None;self.cancel=threading.Event()

    def start(self, day, *, publish_hashes=False, included_allowance_confirmed=False, local_only=False):
        if publish_hashes is not True and local_only is not True:
            raise ValueError('Autoriser explicitement la publication des empreintes ou activer le scellement local uniquement')
        if included_allowance_confirmed is not True:
            raise ValueError('Confirmer le quota fournisseur avant les appels')
        if not self.app.sandbase:
            raise ValueError('Connecter SandBase pour la capture de données')
        validate_batch_id(day)
        directory=self.app.root/'PREDICTIONS'/day
        state=json.loads((directory/'batch.json').read_text(encoding='utf-8'))
        validate_batch(directory,state)
        provider_kind = state.get('provider', 'antinuous')
        if provider_kind == 'antinuous':
            if not self.app.connected() or not self.app.mapping or self.app.mapping.get('kind')!='native':
                raise ValueError('Connecter et configurer Antinuous dans Connexions')
            if state['models']!={'persona':self.app.model,'judge':self.app.judge_model}:
                raise ValueError('Les modèles configurés diffèrent du protocole figé')
        elif provider_kind == 'sandbase':
            SandBaseLLMClient(root=self.app.root)
        else:
            raise ValueError('Fournisseur inconnu dans le protocole')
        if self.thread and self.thread.is_alive():raise ValueError('Un lot est déjà en cours')
        if any(j['state'] in {'running','cancelling'} for j in self.app.jobs.values()):raise ValueError('Attendre la fin de l’autre expérience')
        self.cancel.clear()
        journal_lock=threading.RLock()
        audit_lock=threading.RLock()
        def progress(message):
            with journal_lock:
                state['message']=message;state['updated_at']=now();write_json(directory/'batch.json',state)
        def work():
            from concurrent.futures import ThreadPoolExecutor, as_completed
            from .timestamp import publish
            try:
                with journal_lock:
                    state['state']='running'
                if publish_hashes:
                    progress('Horodatage public du protocole')
                    if not verify(directory/'protocol')['public_timestamp_verified']:publish(directory/'protocol')
                    protocol_proof=verify(directory/'protocol')
                    if not protocol_proof['valid'] or not protocol_proof['public_timestamp_verified']:raise ValueError('Protocole non vérifié')
                    min_snapshot_time = protocol_proof['timestamp']['integrated_time']
                else:
                    progress('Vérification locale du protocole signé')
                    protocol_proof=verify(directory/'protocol')
                    if not protocol_proof['valid']:raise ValueError('Protocole local non valide')
                    min_snapshot_time = instant(json.loads((directory/'protocol/predictions.json').read_bytes())['created_at'])

                def ensure_snapshot(item):
                    folder=directory/item['slug']
                    if folder.exists() and (folder/'predictions.json').exists():
                        return
                    if instant(item['endDate']) <= datetime.now(timezone.utc).timestamp()+600:
                        return
                    with journal_lock:
                        run_id=item.setdefault('run_id','run-'+secrets.token_hex(6))
                    pending=self.app.root/'data/pending'/run_id;pending.mkdir(parents=True,exist_ok=True)
                    snapshot_path=pending/'snapshot.json'
                    if snapshot_path.exists():
                        return
                    try:
                        progress('Capture figée : '+item['slug'])
                        snapshot=self.app.sandbase.snapshot(
                            item['slug'],
                            include_x=bool(state.get('include_x')),
                            include_news=bool(state.get('include_news', True)),
                            include_web=bool(state.get('include_web')),
                            include_comments=bool(state.get('include_comments')),
                            include_market_dynamics=bool(state.get('include_market_dynamics', True)),
                        )
                        write_json(snapshot_path,snapshot)
                    except Exception as snap_error:
                        if self.cancel.is_set() or 'SandBase inaccessible' in str(snap_error):
                            raise
                        with journal_lock:
                            item.update(state='failed', error=str(snap_error))
                            write_batch_readme(directory, state)
                        progress('Échec capture ' + item['slug'] + ': ' + str(snap_error))

                if provider_kind == 'sandbase':
                    for item in state['markets']:
                        if self.cancel.is_set():
                            break
                        ensure_snapshot(item)

                def process_item(item):
                    if self.cancel.is_set():
                        return
                    try:
                        folder=directory/item['slug']
                        if folder.exists() and (folder/'predictions.json').exists():
                            owned=Graph(folder/'run.rl',read_only=True)
                            try:checked=verify(folder,graph_predictions=owned.export())
                            finally:owned.close()
                            if not checked['valid']:raise ValueError('Prévision existante endommagée')
                            if publish_hashes:
                                if not checked['public_timestamp_verified']:
                                    if instant(item['endDate'])<=datetime.now(timezone.utc).timestamp():
                                        with journal_lock:
                                            item['state']='missed-timestamp'
                                        progress('Empreinte non enregistrée à temps : '+item['slug']);return
                                    publish(folder);checked=verify(folder)
                                if checked['timestamp']['integrated_time']>=instant(item['endDate']):raise ValueError('Prévision existante horodatée trop tard')
                            with audit_lock:
                                dossier(folder);append_audit(directory,folder)
                            with journal_lock:
                                item.update(state='complete',forecast_sha256=checked['sha256'],
                                            timestamp_url=(checked.get('timestamp') or {}).get('url',''))
                                write_batch_readme(directory,state)
                            progress('Prévision existante vérifiée : '+item['slug']);return
                        if instant(item['endDate']) <= datetime.now(timezone.utc).timestamp()+600:
                            with journal_lock:
                                item['state']='missed-cutoff'
                            progress('Marché trop proche de sa fin : '+item['slug']);return
                        with journal_lock:
                            item['state']='running'
                            run_id=item.setdefault('run_id','run-'+secrets.token_hex(6))
                        progress('Collecte et prévision : '+item['slug'])
                        pending=self.app.root/'data/pending'/run_id;pending.mkdir(parents=True,exist_ok=True)
                        snapshot_path=pending/'snapshot.json'
                        if snapshot_path.exists():
                            snapshot=json.loads(snapshot_path.read_text(encoding='utf-8'))
                            if fingerprint({k:v for k,v in snapshot.items() if k!='snapshot_sha256'})!=snapshot['snapshot_sha256']:raise ValueError('Capture modifiée')
                        else:
                            snapshot=self.app.sandbase.snapshot(
                                item['slug'],
                                include_x=bool(state.get('include_x')),
                                include_news=bool(state.get('include_news', True)),
                                include_web=bool(state.get('include_web')),
                                include_comments=bool(state.get('include_comments')),
                                include_market_dynamics=bool(state.get('include_market_dynamics', True)),
                            )
                            write_json(snapshot_path,snapshot)
                        if (snapshot.get('data_provider')!='SandBase' or snapshot['market']['slug']!=item['slug']
                                or instant(snapshot['market']['endDate'])!=instant(item['endDate'])):
                            raise ValueError('La capture SandBase diffère du marché ou de la date figés')
                        raw_market=snapshot.get('raw_market',{})
                        if raw_market.get('closed') is not False or raw_market.get('acceptingOrders') is not True:
                            raise ValueError('Le marché de la capture n’est plus ouvert')
                        if not min_snapshot_time <= instant(snapshot['snapshot_at']):raise ValueError('Capture antérieure à l’enregistrement du protocole')
                        if time_context(snapshot)['days_to_scheduled_end']<=0:raise ValueError('Marché déjà terminé')
                        cache_dir = self.app.root/'data/provider-calls'/run_id
                        roster = state.get('model_roster')
                        if provider_kind == 'sandbase':
                            provider = SandBaseProvider(SandBaseLLMClient(root=self.app.root), progress=lambda msg: None, cache_dir=cache_dir, workers=4, cancel_event=self.cancel, model_roster=roster)
                            provenance = 'sandbase-live-uncalibrated'
                            raw_meta = {'provider': 'SandBase', 'calls': provider.raw}
                        else:
                            provider = NativeProvider(Antinuous(self.app.identity.access_token), progress=progress, cache_dir=cache_dir, cancel_event=self.cancel)
                            provenance = 'antinuous-live-uncalibrated'
                            raw_meta = {'provider': 'Antinuous', 'calls': provider.raw}
                        rows,judge=orchestrate(snapshot,provider,model=state['models']['persona'],judge_model=state['models']['judge'],model_roster=roster,on_progress=lambda msg: None)
                        if self.cancel.is_set():raise ValueError('Annulation avant scellement')
                        if instant(item['endDate'])<=datetime.now(timezone.utc).timestamp():raise ValueError('Le marché a terminé pendant le calcul; aucune prévision prospective publiée')
                        if not all(r.get('runtime_model_verified') and r['model']==effective_model_for({'id':r['persona'],'archetype':r['archetype']},state['models']['persona'],roster) for r in rows) or not judge.get('runtime_model_verified') or judge['model']!=state['models']['judge']:raise ValueError('Modèle réel différent du protocole; arrêt sans changement silencieux')
                        persist_run(folder,snapshot,rows,judge,run_id=run_id,provenance=provenance,raw=raw_meta)
                        if publish_hashes:
                            publish(folder)
                            checked=verify(folder)
                            if not checked['public_timestamp_verified'] or checked['timestamp']['integrated_time']>=instant(item['endDate']):raise ValueError('Horodatage trop tardif; prévision exclue')
                        else:
                            checked=verify(folder)
                        with audit_lock:
                            dossier(folder);append_audit(directory,folder)
                        with journal_lock:
                            item.update(state='complete',forecast_sha256=checked['sha256'],completed_at=now(),
                                        timestamp_url=(checked.get('timestamp') or {}).get('url',''),
                                        timestamp_status='rekor-verified' if checked.get('public_timestamp_verified') else 'local-ed25519-only')
                            item.pop('error', None)
                            write_batch_readme(directory,state)
                        progress('Prévision scellée : '+item['slug'])
                    except Exception as item_error:
                        if self.cancel.is_set():
                            raise
                        with journal_lock:
                            item.update(state='failed', error=str(item_error))
                            write_batch_readme(directory, state)
                        progress('Échec marché ' + item['slug'] + ': ' + str(item_error))

                market_workers = 2 if provider_kind == 'sandbase' else 1
                with ThreadPoolExecutor(max_workers=market_workers) as pool:
                    futures = [pool.submit(process_item, item) for item in state['markets']]
                    for future in as_completed(futures):
                        future.result()
                if self.cancel.is_set():
                    with journal_lock:
                        state['state']='cancelled'
                    progress('Lot suspendu; prévisions déjà scellées conservées');return
                with journal_lock:
                    state['state']='complete' if all(m['state']=='complete' for m in state['markets']) else 'incomplete'
                    write_batch_readme(directory,state)
                progress('Collecte terminée; résultats attendus après résolution officielle')
            except Exception as error:
                with journal_lock:
                    state['state']='cancelled' if self.cancel.is_set() else 'authentication_required' if '401' in str(error) else 'failed'
                progress(str(error))
        with self.app.job_lock:
            if self.thread and self.thread.is_alive() or any(j['state'] in {'running','cancelling'} for j in self.app.jobs.values()):
                raise ValueError('Une expérience est déjà en cours')
            self.thread=threading.Thread(target=work,daemon=True);self.thread.start()
        return state


def check_results(root, day, *, client=None, source='auto', require_public_timestamp=True):
    from .scoring import resolve
    if source not in {'auto', 'gamma', 'sandbase'}:
        raise ValueError('Source de résolution invalide (auto, gamma ou sandbase)')
    if source == 'sandbase' and client is None:
        raise ValueError('Connecter SandBase avant la vérification')
    root=Path(root);validate_batch_id(day);parent=root/'PREDICTIONS'/day
    state=json.loads((parent/'batch.json').read_text(encoding='utf-8'))
    validate_batch(parent,state)
    rows=[]
    for item in state['markets']:
        folder=parent/item['slug']
        if not (folder/'forecast/predictions.json').exists():
            rows.append({'slug':item['slug'],'status':'no-completed-forecast'});continue
        try:
            graph=Graph(folder/'run.rl',read_only=True)
            try:
                exported=graph.export()
                if exported['provenance'] not in ALLOWED_LIVE_PROVENANCES:raise ValueError('Seules les prévisions réelles sont évaluées')
                proof=verify(folder,graph_predictions=exported)
            finally:graph.close()
            if not proof['valid']:
                raise ValueError('Intégrité de la prévision invalide')
            if require_public_timestamp and (not proof['public_timestamp_verified'] or proof['timestamp']['integrated_time']>=instant(item['endDate'])):
                raise ValueError('Intégrité ou date indépendante invalide')
            forecast=dossier(folder)
            if not verify(folder/'forecast')['valid'] or forecast['forecast_sha256']!=proof['sha256'] or forecast['market_slug']!=item['slug']:raise ValueError('Dossier incohérent avec la prévision scellée')
            if (folder/'outcome.json').exists() or source == 'gamma':
                use_client = None
            elif source == 'sandbase':
                use_client = client
            else:
                use_client = client if (client is not None and client.status().get('remaining_local_calls', 0) > 0) else None
            result=resolve(folder,client=use_client)
            if not result['resolved']:
                rows.append({'slug':item['slug'],'question':item.get('question',''),'status':'pending-official-resolution','public_timestamp_verified':proof['public_timestamp_verified'],'resolution_source':'SandBase' if use_client else 'Polymarket Gamma'});continue
            y=result['y'];p=forecast['judge']['p_yes'];market=forecast['market_p_yes']
            ctrl=forecast['cohorts']['control']['mean_p_yes'];swarm=forecast['cohorts']['final']['mean_p_yes']
            row={'slug':item['slug'],'question':item.get('question',''),'status':'resolved','y':y,'prediction':forecast['judge']['choice'],'p_yes':p,
                 'market_p_yes':market,'control_p_yes':ctrl,'swarm_p_yes':swarm,
                 'correct':(p>=.5)==bool(y),'brier':(p-y)**2,'market_brier':(market-y)**2,
                 'control_brier':(ctrl-y)**2,'swarm_brier':(swarm-y)**2,'event_id':item['event_id'],
                 'forecast_sha256':proof['sha256'],'public_timestamp_verified':proof['public_timestamp_verified'],
                 'timestamp_url':(proof.get('timestamp') or {}).get('url',''),
                 'resolution_source':'SandBase' if use_client else 'Polymarket Gamma'}
            rows.append(row)
            audit=Graph(parent/'audit.rl')
            try:
                audit.query('MATCH (f:Forecast {id:$id}) MERGE (o:ObservedOutcome {id:$id}) SET o.y=$y,o.checked_at=$checked MERGE (f)-[:SCORED_AGAINST]->(o)',{'id':item['slug'],'y':y,'checked':now()},write=True)
            finally:audit.close()
        except (ValueError,KeyError,OSError,RuntimeError) as error:rows.append({'slug':item['slug'],'question':item.get('question',''),'status':'verification-failed','reason':str(error)})
    resolved=[r for r in rows if r['status']=='resolved']
    report={'schema_version':1,'checked_at':now(),'batch_id':day,'date_paris':state.get('target_date_paris',day),'resolution_source_mode':source,'planned':len(state['markets']),'resolved':len(resolved),
            'correct':sum(r['correct'] for r in resolved),'hit_rate':sum(r['correct'] for r in resolved)/len(resolved) if resolved else None,
            'mean_brier':sum(r['brier'] for r in resolved)/len(resolved) if resolved else None,
            'mean_market_brier':sum(r['market_brier'] for r in resolved)/len(resolved) if resolved else None,
            'mean_control_brier':sum(r['control_brier'] for r in resolved)/len(resolved) if resolved else None,
            'mean_swarm_brier':sum(r['swarm_brier'] for r in resolved)/len(resolved) if resolved else None,'rows':rows,
            'limitations':['Évaluation descriptive. Les marchés d’un même événement ne sont pas indépendants.',
                           'Une date de clôture et un horodatage ne prouvent pas le moment réel où le résultat est devenu connu.',
                           'Le score prospectif strict exige aussi une revue de la source primaire et du moment du résultat.',
                           'Aucune rentabilité ni supériorité générale ne découle de ce petit lot.']}
    history=parent/'checks'/re.sub('[^0-9]','',report['checked_at'])
    write_json(history/'report.json',report);write_json(parent/'results.json',report)
    return report
