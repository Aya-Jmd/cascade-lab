import io
import json
from urllib.error import HTTPError

import pytest

from cascade.sandbase import SandBase
from cascade.models import fingerprint


def response(data):return io.StringIO(json.dumps({'outputs':[{'data':data}]}))


def test_sandbase_scope_budget_and_restart_do_not_bypass_limit(tmp_path):
    calls=[]
    def opener(request,**kwargs):calls.append(request);return response([])
    client=SandBase(tmp_path,'test-key',free_calls=1,opener=opener)
    with pytest.raises(ValueError,match='only allows'):client.call('polymarket/positions',{})
    assert not calls
    assert client.markets(limit=1)==[]
    assert calls[0].full_url=='https://api.sandbase.ai/v1/api/polymarket/markets'
    restarted=SandBase(tmp_path,'test-key',free_calls=1,opener=opener)
    with pytest.raises(ValueError,match='budget'):restarted.markets(limit=1)
    assert len(calls)==1
    assert 'test-key' not in (tmp_path/'data/sandbase-budget.json').read_text()


def test_metadata_snapshot_binds_exact_provider_data(tmp_path):
    market={'slug':'real-market','question':'Will it happen?','outcomes':['Yes','No'],
            'outcomePrices':['0.4','0.6'],'closed':False,'endDate':'2026-12-08T12:00:00Z'}
    client=SandBase(tmp_path,'test-key',free_calls=1,opener=lambda *a,**k:response([market]))
    value=client.snapshot('real-market')
    assert value['data_provider']=='SandBase' and value['raw_market']==market
    assert value['snapshot_sha256']==fingerprint({k:v for k,v in value.items() if k!='snapshot_sha256'})
    assert value['provider_request']['response_sha256']==fingerprint([market])
    assert value['posts']==[] and value['book'] is None


def test_sandbase_http_errors_never_echo_provider_secret(tmp_path):
    def opener(*a,**k):raise HTTPError('https://api.sandbase.ai',401,'unauthorized',{},io.BytesIO(b'secret-body'))
    client=SandBase(tmp_path,'secret-key',free_calls=1,opener=opener)
    with pytest.raises(RuntimeError) as error:client.markets(limit=1)
    assert 'secret-body' not in str(error.value) and 'secret-key' not in str(error.value)
    assert client.status()['reserved_calls']==1


def test_corrupt_budget_fails_closed(tmp_path):
    path=tmp_path/'data/sandbase-budget.json';path.parent.mkdir();path.write_text('{bad')
    client=SandBase(tmp_path,'key',free_calls=100,opener=lambda *a,**k:pytest.fail('network called'))
    with pytest.raises(ValueError):client.markets(limit=1)


def test_ui_and_separate_cli_cannot_reserve_the_same_free_call(tmp_path):
    import subprocess,sys
    from cascade.sandbase import reservation_lock
    code='''from pathlib import Path
import sys
from cascade.sandbase import SandBase
client=SandBase(Path(sys.argv[1]),'test-key',free_calls=1,opener=lambda *a,**k:(_ for _ in ()).throw(AssertionError('network called')))
try:client.markets(limit=1)
except ValueError as error:
    assert 'another process' in str(error)
else:raise AssertionError('reservation unexpectedly permitted')
'''
    with reservation_lock(tmp_path):
        result=subprocess.run([sys.executable,'-c',code,str(tmp_path)],capture_output=True,text=True,timeout=10)
    assert result.returncode==0,result.stderr
    assert not (tmp_path/'data/sandbase-budget.json').exists()


def test_stored_key_reads_sandbase_api_key_txt(tmp_path, monkeypatch):
    from cascade.sandbase import stored_key
    monkeypatch.delenv('SANDBASE_API_KEY', raising=False)
    secret = tmp_path / '.secrets/sandbase-api-key.txt'
    secret.parent.mkdir(parents=True)
    secret.write_text('  sk-test-from-txt  \n', encoding='utf-8')
    assert stored_key(tmp_path) == 'sk-test-from-txt'


def test_sandbase_twitter_search_and_snapshot_with_x_posts(tmp_path):
    market = {'slug': 'ucl-fcb-mnc-2026-12-08-draw', 'question': 'Will FC Barcelona vs. Manchester City FC end in a draw?',
              'outcomes': ['Yes', 'No'], 'outcomePrices': ['0.25', '0.75'], 'closed': False, 'endDate': '2026-12-08T20:00:00Z',
              'events': [{'id': '1', 'slug': 'ucl-fcb-mnc', 'title': 'FC Barcelona vs. Manchester City FC'}]}
    twitter_payload = {
        'status': 'ok',
        'timeline': [
            {'tweet_id': '999001', 'screen_name': 'footballanalyst', 'text': 'Barcelona lineup rotation ahead of tonight.', 'created_at': 'Tue Dec 08 09:00:00 +0000 2026', 'favorites': 42, 'retweets': 5, 'replies': 2},
            {'tweet_id': '999002', 'screen_name': 'citywatch', 'text': 'Man City training update.', 'created_at': 'Tue Dec 08 09:15:00 +0000 2026', 'favorites': 10, 'retweets': 1, 'replies': 0},
        ],
    }
    seen_urls = []
    def opener(request, **kwargs):
        seen_urls.append((request.full_url, json.loads(request.data.decode('utf-8'))))
        if request.full_url.endswith('polymarket/markets'):
            return response([market])
        if request.full_url.endswith('twitter/web/search-timeline'):
            return response(twitter_payload)
        raise AssertionError('Unexpected URL ' + request.full_url)

    client = SandBase(tmp_path, 'test-key', free_calls=5, opener=opener)
    snap = client.snapshot('ucl-fcb-mnc-2026-12-08-draw', include_x=True, x_limit=5)
    assert len(snap['posts']) == 2
    assert snap['posts'][0]['id'] == 'x-999001'
    assert snap['posts'][0]['platform'] == 'X'
    assert snap['posts'][0]['url'] == 'https://x.com/footballanalyst/status/999001'
    assert 'closed' not in seen_urls[0][1]
    assert seen_urls[1][1]['keyword'] == 'Barcelona Manchester City'
    assert snap['snapshot_sha256'] == fingerprint({k: v for k, v in snap.items() if k != 'snapshot_sha256'})


def test_sandbase_closed_market_uses_markets_slug(tmp_path):
    market = {'slug': 'settled-slug', 'closed': True, 'outcomes': ['Yes', 'No'], 'outcomePrices': ['1', '0']}
    seen = []
    def opener(request, **kwargs):
        seen.append(request.full_url)
        return response(market)
    client = SandBase(tmp_path, 'test-key', free_calls=2, opener=opener)
    assert client.market('settled-slug', include_closed=True)['slug'] == 'settled-slug'
    assert seen[0].endswith('polymarket/markets-slug')


def test_sandbase_web_search_and_rss_news_capture(tmp_path):
    from cascade.market import enrich_snapshot, fetch_news_rss
    rss_xml = b'''<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>
      <item><title>Match preview and tactical breakdown - The Athletic</title><link>https://news.google.com/rss/articles/abc</link><pubDate>Tue, 08 Dec 2026 09:00:00 GMT</pubDate><source url="https://theathletic.com">The Athletic</source></item>
      <item><title>Team news ahead of kickoff - BBC Sport</title><link>https://news.google.com/rss/articles/def</link><pubDate>Tue, 08 Dec 2026 09:30:00 GMT</pubDate><source url="https://www.bbc.com">BBC Sport</source></item>
    </channel></rss>'''
    rss_posts = fetch_news_rss({'question': 'Will Barcelona vs Man City draw?'}, opener=lambda *a, **k: io.BytesIO(rss_xml))
    assert len(rss_posts) == 2
    assert {p['platform'] for p in rss_posts} == {'Newsletter', 'News'}

    tavily_data = {
        'results': [
            {'title': 'Morning Markets Dispatch', 'url': 'https://example.substack.com/p/macro', 'content': 'Central bank odds steady.', 'score': 0.91},
            {'title': 'Reuters update', 'url': 'https://www.reuters.com/world/item', 'content': 'Latest wire report.', 'score': 0.88},
        ]
    }
    client = SandBase(tmp_path, 'test-key', free_calls=2, opener=lambda *a, **k: response(tavily_data))
    web_posts = client.search_web('central bank rate', engine='tavily', limit=4)
    assert [p['platform'] for p in web_posts] == ['Newsletter', 'News']
    assert web_posts[0]['id'].startswith('newsletter-') and web_posts[1]['id'].startswith('web-')

    base_snap = {
        'schema_version': 1, 'provenance': 'polymarket-public-api', 'data_provider': 'SandBase',
        'snapshot_at': '2026-12-08T09:00:00Z', 'rumour': '',
        'market': {'slug': 'test-slug', 'question': 'Will test pass?', 'description': '', 'yes_price': 0.5, 'yes_label': 'Yes', 'source_url': 'https://polymarket.com/event/test-slug', 'endDate': '2026-12-09T09:00:00Z', 'closed': False},
        'posts': [], 'book': None, 'history': [], 'fetch_errors': {}, 'capture_notes': [],
        'raw_market': {'slug': 'test-slug', 'question': 'Will test pass?'}, 'provider_request': {}, 'snapshot_sha256': '0'*64,
    }
    enriched = enrich_snapshot(base_snap, include_web=True, sandbase_client=client)
    assert len(enriched['posts']) == 2
    assert enriched['snapshot_sha256'] == fingerprint({k: v for k, v in enriched.items() if k != 'snapshot_sha256'})

