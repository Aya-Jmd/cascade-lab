"""Read-only SandBase Polymarket and X/Twitter gateway. Credentials never enter browser exports."""
from __future__ import annotations
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .market import classify_media_platform, fetch_clob_dynamics, fetch_comments, fetch_news_rss, market_search_query, metadata_snapshot
from .models import canonical, now, slug_from_input
from .storage import write_json

ENDPOINT = 'https://api.sandbase.ai/v1/api/'
LOCK = threading.RLock()
HTTP_SEM = threading.Semaphore(2)


@contextmanager
def reservation_lock(root):
    """Exclude simultaneous UI/CLI reservations, including across processes."""
    path=Path(root)/'data/sandbase-budget.lock'
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+b') as stream:
        stream.seek(0,2)
        if not stream.tell():stream.write(b'0');stream.flush()
        stream.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            raise ValueError('Budget SandBase utilisé par un autre processus; aucun appel envoyé') from None
        try:yield
        finally:
            stream.seek(0)
            if os.name=='nt':msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(stream,fcntl.LOCK_UN)


def stored_key(root):
    key = os.environ.get('SANDBASE_API_KEY', '').strip()
    if key:
        return key
    root = Path(root)
    json_path = root/'.secrets/sandbase.json'
    if json_path.exists():
        try:
            value = str(json.loads(json_path.read_text(encoding='utf-8')).get('api_key', '')).strip()
            if value:
                return value
        except (ValueError, OSError):
            pass
    txt_path = root/'.secrets/sandbase-api-key.txt'
    if txt_path.exists():
        try:
            lines = [line.strip() for line in txt_path.read_text(encoding='utf-8').splitlines() if line.strip()]
            if lines:
                return lines[0]
        except OSError:
            pass
    return ''


def twitter_query_for_market(market, max_len=120):
    """Derive concise X/Twitter search keywords from a Polymarket contract."""
    return market_search_query(market, max_len=max_len)


class SandBase:
    # Read-only Polymarket market endpoints, X/Twitter search, and Tavily/Exa web search.
    ALLOWED = {
        'polymarket/markets',
        'polymarket/markets-slug',
        'twitter/web/search-timeline',
        'tavily/search',
        'exa/search',
    }

    def __init__(self, root, key=None, *, free_calls=0, opener=None):
        self.root = Path(root)
        self.key = key or stored_key(root)
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError('Connecter une clé SandBase dans Connexions')
        if type(free_calls) is not int or not 0 <= free_calls <= 100:
            raise ValueError('Le budget gratuit SandBase doit être un entier entre 0 et 100')
        self.free_calls = free_calls
        self.opener = opener or urlopen
        self.last_request = None

    def status(self):
        with LOCK:
            ledger = self._ledger()
            return {'configured': True, 'daily_limit': self.free_calls,
                    'reserved_calls': ledger['calls'], 'remaining_local_calls': max(0, self.free_calls-ledger['calls']),
                    'day_utc': ledger['day_utc'], 'scope': 'read-only market metadata and optional X search',
                    'notice': 'Local reservation cap only. The organization-wide free allowance must be checked in SandBase Console; other clients can consume it.'}

    def _ledger(self):
        path = self.root/'data/sandbase-budget.json'
        day = datetime.now(timezone.utc).date().isoformat()
        if not path.exists():
            return {'day_utc': day, 'calls': 0}
        value = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(value, dict) or type(value.get('calls')) is not int or value['calls'] < 0 or not isinstance(value.get('day_utc'), str):
            raise ValueError('Budget SandBase illisible : aucun appel ne sera envoyé')
        if value['day_utc'] > day:
            raise ValueError('La date du budget SandBase est dans le futur')
        return value if value['day_utc'] == day else {'day_utc': day, 'calls': 0}

    def call(self, name, parameters):
        if name not in self.ALLOWED:
            raise ValueError('Ce connecteur autorise uniquement la lecture des marchés Polymarket, X et la recherche web')
        with LOCK, reservation_lock(self.root):
            ledger = self._ledger()
            if ledger['calls'] >= self.free_calls:
                raise ValueError('Budget SandBase atteint ou quota gratuit non confirmé. Aucun appel envoyé.')
            ledger['calls'] += 1
            write_json(self.root/'data/sandbase-budget.json', ledger)
        body = canonical(parameters)
        started = now()
        for attempt in range(4):
            request = Request(ENDPOINT+name, data=body, method='POST',
                              headers={'Authorization': 'Bearer '+self.key, 'Content-Type': 'application/json', 'Accept': 'application/json'})
            try:
                with HTTP_SEM:
                    with self.opener(request, timeout=60) as response:
                        payload = json.load(response)
                break
            except HTTPError as error:
                if error.code in {429, 502, 503, 504} and attempt < 3:
                    time.sleep(min(15.0, 2.5 * (2 ** attempt)))
                    continue
                raise RuntimeError(f'SandBase HTTP {error.code}; réponse masquée pour protéger les identifiants') from None
            except URLError as error:
                if not isinstance(getattr(error, 'reason', None), socket.gaierror) and attempt < 3:
                    time.sleep(min(15.0, 2.5 * (2 ** attempt)))
                    continue
                raise RuntimeError('SandBase inaccessible; appel réservé non remboursé localement') from None
            except (TimeoutError, OSError):
                if attempt < 3:
                    time.sleep(min(15.0, 2.5 * (2 ** attempt)))
                    continue
                raise RuntimeError('SandBase inaccessible; appel réservé non remboursé localement') from None
        try:
            result = payload['outputs'][0]['data']
            if isinstance(result, str):
                result = json.loads(result)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError):
            raise ValueError('Format de réponse SandBase inattendu') from None
        self.last_request = {'provider': 'SandBase', 'endpoint': name, 'parameters': parameters,
                             'started_at': started, 'received_at': now(),
                             'response_sha256': hashlib.sha256(canonical(result)).hexdigest()}
        return result

    def markets(self, **parameters):
        clean = {k: v for k, v in parameters.items() if k != 'closed'}
        result = self.call('polymarket/markets', clean)
        if not isinstance(result, list) or any(not isinstance(m, dict) for m in result):
            raise ValueError('SandBase doit retourner une liste de marchés')
        return result

    def market(self, slug, *, include_closed=False):
        slug = slug_from_input(slug)
        if include_closed:
            result = self.call('polymarket/markets-slug', {'slug': slug})
            rows = result if isinstance(result, list) else [result] if isinstance(result, dict) else []
        else:
            rows = self.markets(slug=[slug], limit=2)
        exact = [m for m in rows if isinstance(m, dict) and m.get('slug') == slug]
        if len(exact) != 1:
            raise ValueError('Marché SandBase absent ou ambigu')
        if not include_closed and exact[0].get('closed') is True:
            raise ValueError('Le marché SandBase est déjà fermé')
        return exact[0]

    def search_twitter(self, query, *, search_type='Top', limit=8, cursor=None):
        query = str(query or '').strip()
        if not query:
            raise ValueError('Requête X/Twitter vide')
        if search_type not in {'Top', 'Latest', 'Media', 'People', 'Lists'}:
            raise ValueError('search_type X/Twitter invalide')
        if type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError('limit X/Twitter doit être entre 1 et 20')
        params = {'keyword': query, 'search_type': search_type}
        if cursor:
            params['cursor'] = str(cursor)
        result = self.call('twitter/web/search-timeline', params)
        timeline = result.get('timeline', []) if isinstance(result, dict) else result if isinstance(result, list) else []
        if not isinstance(timeline, list):
            raise ValueError('Réponse X/Twitter SandBase inattendue')
        posts, seen = [], set()
        for item in timeline:
            if not isinstance(item, dict):
                continue
            tid = str(item.get('tweet_id') or item.get('id') or '').strip()
            text = str(item.get('text') or '').strip()
            if not tid or not text or tid in seen:
                continue
            seen.add(tid)
            user_info = item.get('user_info') if isinstance(item.get('user_info'), dict) else {}
            screen_name = str(item.get('screen_name') or user_info.get('screen_name') or 'unknown').strip()
            pid = f'x-{tid}'
            posts.append({
                'id': pid,
                'text': f'@{screen_name}: {text}'[:4000],
                'url': f'https://x.com/{screen_name}/status/{tid}',
                'platform': 'X',
                'author': screen_name,
                'created_at': str(item.get('created_at') or ''),
                'likes': int(item.get('favorites') or 0),
                'retweets': int(item.get('retweets') or 0),
                'replies': int(item.get('replies') or 0),
            })
            if len(posts) >= limit:
                break
        return posts

    def search_web(self, query, *, engine='tavily', limit=5):
        query = str(query or '').strip()
        if not query:
            raise ValueError('Requête web vide')
        if engine not in {'tavily', 'exa'}:
            raise ValueError('Moteur web SandBase invalide (tavily ou exa)')
        if type(limit) is not int or not 1 <= limit <= 10:
            raise ValueError('limit recherche web doit être entre 1 et 10')
        if engine == 'tavily':
            result = self.call('tavily/search', {'query': query, 'max_results': limit, 'search_depth': 'basic', 'topic': 'news'})
        else:
            result = self.call('exa/search', {'query': query, 'numResults': limit})
        items = result.get('results', []) if isinstance(result, dict) else result if isinstance(result, list) else []
        if not isinstance(items, list):
            raise ValueError('Réponse recherche web SandBase inattendue')
        posts, seen = [], set()
        for item in items:
            if not isinstance(item, dict):
                continue
            url = str(item.get('url') or '').strip()
            title = re.sub(r'\s+', ' ', str(item.get('title') or '')).strip()
            snippet = re.sub(r'\s+', ' ', str(item.get('content') or item.get('text') or '')).strip()
            if not url.startswith('https://') or (not title and not snippet) or url in seen:
                continue
            seen.add(url)
            author = str(item.get('author') or '').strip() or re.sub(r'^www\.', '', (url.split('/')[2] if '/' in url[8:] else url[8:])).lower()
            pub = str(item.get('publishedDate') or item.get('published_date') or '')
            platform = classify_media_platform(url, f"{author} {title}")
            prefix = 'newsletter' if platform == 'Newsletter' else 'web'
            pid = f"{prefix}-{hashlib.sha256(url.encode('utf-8')).hexdigest()[:12]}"
            body = f"{author}: {title}" + (f" — {snippet[:450]}" if snippet else '')
            posts.append({
                'id': pid,
                'text': body[:4000],
                'url': url,
                'platform': platform,
                'author': author,
                'published_at': pub,
            })
            if len(posts) >= limit:
                break
        return posts

    def snapshot(self, slug, rumour='', *, include_x=False, x_query=None, x_limit=6, include_news=False, include_web=False, web_limit=4, include_comments=False, include_market_dynamics=False):
        raw = self.market(slug)
        market_request = self.last_request
        if not include_x and not include_news and not include_web and not include_comments and not include_market_dynamics:
            return metadata_snapshot(raw, provider='SandBase', rumour=rumour, request_evidence=market_request)
        posts, errors, notes, extra = [], {}, [], {}
        if include_x:
            query = x_query or twitter_query_for_market(raw)
            try:
                x_posts = self.search_twitter(query, limit=x_limit)
                posts.extend(x_posts)
                extra['twitter'] = self.last_request
                notes.append(f'X/Twitter posts captured via SandBase (query={query!r}, count={len(x_posts)}).')
            except Exception as exc:
                errors['x'] = str(exc)
                notes.append('X/Twitter capture requested but failed; recorded in fetch_errors.')
        if include_web:
            query = market_search_query(raw)
            try:
                web_posts = self.search_web(query, limit=web_limit)
                posts.extend(web_posts)
                extra['web'] = self.last_request
                notes.append(f'Web/newsletter search captured via SandBase (query={query!r}, count={len(web_posts)}).')
            except Exception as exc:
                errors['web'] = str(exc)
                notes.append('Web search requested but failed; recorded in fetch_errors.')
        if include_news:
            try:
                news_posts = fetch_news_rss(raw, limit=web_limit + 2)
                posts.extend(news_posts)
                notes.append(f'Public news/newsletter RSS spots captured (count={len(news_posts)}).')
            except Exception as exc:
                errors['news'] = str(exc)
        if include_comments:
            try:
                comments = fetch_comments(raw)
                posts.extend(comments)
                notes.append(f'Public Polymarket comments captured (count={len(comments)}).')
            except Exception as exc:
                errors['comments'] = str(exc)
        book, history = None, []
        if include_market_dynamics:
            try:
                book, history, dyn_errors = fetch_clob_dynamics(raw)
                errors.update(dyn_errors)
                notes.append('Polymarket CLOB order book and price history requested.')
            except Exception as exc:
                errors['dynamics'] = str(exc)
        if not notes:
            notes.append('Market metadata captured via SandBase.')
        return metadata_snapshot(raw, provider='SandBase', rumour=rumour, request_evidence=market_request,
                                 posts=posts, book=book, history=history, fetch_errors=errors,
                                 capture_notes=notes, extra_requests=extra or None)
