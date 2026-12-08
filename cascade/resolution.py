"""Bind a recorded settlement to the captured provider response before scoring."""
import json
from datetime import datetime
from pathlib import Path

from .market import outcome
from .models import fingerprint, now


def evidence(raw, slug, *, provider='Polymarket Gamma', request=None):
    if not isinstance(raw, dict) or raw.get('slug') != slug:
        raise ValueError('La réponse de résolution appartient à un autre marché')
    normalized = outcome(raw)
    return {'schema_version': 1, 'kind': 'captured-market-resolution', 'market_slug': slug,
            'captured_at': now(), 'provider': provider, 'provider_request': request or {},
            'raw_market_sha256': fingerprint(raw), 'normalized': normalized, 'raw_market': raw}


def validate(value, slug):
    if not isinstance(value, dict) or value.get('schema_version') != 1 or value.get('kind') != 'captured-market-resolution':
        raise ValueError('Preuve de résolution absente ou ancien format non vérifiable')
    if value.get('market_slug') != slug or value.get('raw_market', {}).get('slug') != slug:
        raise ValueError('La preuve de résolution appartient à un autre marché')
    if fingerprint(value['raw_market']) != value.get('raw_market_sha256'):
        raise ValueError('Empreinte de la réponse de résolution incorrecte')
    parsed = datetime.fromisoformat(str(value['captured_at']).replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('La capture de résolution doit préciser son fuseau horaire')
    expected = outcome(value['raw_market'])
    recorded = value.get('normalized', {})
    if not expected['resolved'] or type(recorded.get('y')) is not int or any(expected[k] != recorded.get(k) for k in ['resolved','y','winner','status','source']):
        raise ValueError('La résolution normalisée ne correspond pas à une réponse finale confirmée')
    if not recorded.get('checked_at'):
        raise ValueError('Heure de vérification de la résolution absente')
    return recorded


def read_resolution(directory, slug, rows):
    if not rows:
        return None
    if len(rows) != 1:
        raise ValueError('Plusieurs résultats de résolution dans le graphe')
    path = Path(directory)/'outcome.json'
    if not path.exists():
        raise ValueError('Le résultat du graphe ne possède pas de capture de résolution')
    value = validate(json.loads(path.read_text(encoding='utf-8')), slug)
    if type(rows[0].get('y')) is not int or rows[0]['y'] != value['y']:
        raise ValueError('Le résultat du graphe diffère de la capture de résolution')
    for key in ['winner','source','checked_at']:
        if key in rows[0] and rows[0][key] != value[key]:
            raise ValueError('Les métadonnées du graphe diffèrent de la capture de résolution')
    return value
