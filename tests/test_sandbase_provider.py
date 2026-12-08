import io
import json
import threading
from urllib.error import HTTPError

import pytest

from cascade.engine import orchestrate
from cascade.models import PERSONAS
from cascade.native_provider import RunCancelled
from cascade.sandbase_provider import SandBaseLLMClient, SandBaseProvider, parse_json_answer


def chat_response(content, *, model='deepseek/deepseek-v4.1-flash:free', finish_reason='stop', resp_id='resp-1'):
    body = {
        'id': resp_id,
        'model': model,
        'choices': [{'index': 0, 'finish_reason': finish_reason, 'message': {'role': 'assistant', 'content': content}}],
        'usage': {'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30},
    }
    return io.StringIO(json.dumps(body))


def test_parse_json_answer_handles_fences_and_rejects_empty():
    assert parse_json_answer('```json\n{"a": 1}\n```') == {'a': 1}
    assert parse_json_answer('Here is the JSON:\n[{"id": "x"}]') == [{'id': 'x'}]
    with pytest.raises(ValueError, match='empty'):
        parse_json_answer('   ')
    with pytest.raises(ValueError, match='multiple'):
        parse_json_answer('{"a": 1} {"b": 2}')


def test_sandbase_llm_client_never_leaks_key_and_retries_429(tmp_path):
    calls = []
    def opener(request, **kwargs):
        calls.append(request)
        if len(calls) == 1:
            raise HTTPError(request.full_url, 429, 'rate limit', {}, io.BytesIO(b'secret-token-body'))
        return chat_response('{"ok": true}')
    client = SandBaseLLMClient('sb-secret-key', opener=opener)
    answer, meta = client.chat('hi', model='deepseek/deepseek-v4.1-flash:free')
    assert answer == {'ok': True} and meta['runtime_model'] == 'deepseek/deepseek-v4.1-flash:free'
    assert len(calls) == 2

    def bad_opener(request, **kwargs):
        raise HTTPError(request.full_url, 401, 'unauthorized', {}, io.BytesIO(b'sb-secret-key'))
    bad = SandBaseLLMClient('sb-secret-key', opener=bad_opener)
    with pytest.raises(RuntimeError) as err:
        bad.chat('hi', model='m')
    assert 'sb-secret-key' not in str(err.value)


def test_sandbase_llm_client_detects_reasoning_truncation():
    client = SandBaseLLMClient('sb-key', opener=lambda *a, **k: chat_response('', finish_reason='length'))
    with pytest.raises(ValueError, match='max_tokens'):
        client.chat('hi', model='deepseek/deepseek-v4.1-flash:free')


def test_sandbase_provider_orchestrates_40_personas_plus_judge_with_cache(tmp_path):
    calls = []
    def opener(request, **kwargs):
        payload = json.loads(request.data.decode('utf-8'))
        user_msg = payload['messages'][1]['content']
        calls.append(user_msg)
        task = json.loads(user_msg.split('\nCorrect this', 1)[0])
        if 'row_schema' not in task:
            return chat_response(json.dumps({'model': payload['model'], 'p_yes': 0.62, 'call': 'YES', 'rationale': 'X evidence supports YES.'}), model=payload['model'], resp_id='judge-resp')
        p = task['personas'][0]
        row = {
            'decision_id': f"{task['group']}-r{task['round']}-{p['id']}",
            'persona': p['id'],
            'archetype': p['archetype'],
            'group': task['group'],
            'round': task['round'],
            'model': payload['model'],
            'action': 'buy',
            'p_yes': 0.62,
            'confidence': 0.7,
            'rationale': 'Observed X chatter and market context support a slight YES lean.',
            'cited_decision_ids': [task['peer_decisions'][0]['decision_id']] if task['peer_decisions'] else [],
            'cited_seed_ids': [task['seed_posts'][0]['id']] if task['seed_posts'] else [],
            'sources': [task['seed_posts'][0]['url']] if task['seed_posts'] else task['source_urls'][:1],
        }
        return chat_response(json.dumps(row), model=payload['model'], resp_id=f"resp-{len(calls)}")

    snapshot = {
        'schema_version': 1,
        'provenance': 'polymarket-public-api',
        'data_provider': 'SandBase',
        'snapshot_at': '2026-12-08T10:00:00Z',
        'rumour': '',
        'market': {'slug': 'test-bet', 'question': 'Will test pass?', 'description': 'Rules', 'yes_price': 0.5, 'yes_label': 'Yes', 'endDate': '2026-12-09T10:00:00Z', 'closed': False, 'source_url': 'https://polymarket.com/event/test-bet'},
        'posts': [{'id': 'x-123', 'text': '@user: news', 'url': 'https://x.com/user/status/123', 'platform': 'X'}],
        'history': [],
        'book': None,
        'snapshot_sha256': 'a' * 64,
    }
    client = SandBaseLLMClient('sb-key', opener=opener)
    provider = SandBaseProvider(client, cache_dir=tmp_path / 'cache', workers=4)
    rows, judge = orchestrate(snapshot, provider, model='deepseek/deepseek-v4.1-flash:free', judge_model='deepseek/deepseek-v4.1-flash:free')
    assert len(rows) == 40
    assert len(calls) == 41
    assert all(r['runtime_model_verified'] and r['model'] == 'deepseek/deepseek-v4.1-flash:free' for r in rows)
    assert judge['runtime_model_verified'] and judge['call'] == 'YES'

    # Re-running with the same cache dir reuses all 41 validated answers without spending new API calls.
    resumed = SandBaseProvider(client, cache_dir=tmp_path / 'cache', workers=4)
    rows2, judge2 = orchestrate(snapshot, resumed, model='deepseek/deepseek-v4.1-flash:free', judge_model='deepseek/deepseek-v4.1-flash:free')
    assert len(calls) == 41
    assert rows2[0]['p_yes'] == rows[0]['p_yes'] and judge2['p_yes'] == judge['p_yes']


def test_sandbase_provider_respects_cancellation(tmp_path):
    event = threading.Event()
    event.set()
    client = SandBaseLLMClient('sb-key', opener=lambda *a, **k: pytest.fail('network called'))
    provider = SandBaseProvider(client, cache_dir=tmp_path, cancel_event=event)
    with pytest.raises(RunCancelled):
        provider.single('hello', 'deepseek/deepseek-v4.1-flash:free')
    assert provider.call_count == 0


def test_sandbase_provider_swarm_model_roster_and_staggered_temperatures(tmp_path):
    seen_payloads = []
    def opener(request, **kwargs):
        payload = json.loads(request.data.decode('utf-8'))
        seen_payloads.append(payload)
        task = json.loads(payload['messages'][1]['content'].split('\nCorrect this', 1)[0])
        if 'row_schema' not in task:
            assert 'swarm_progression' in task and len(task['swarm_progression']) == 4
            return chat_response(json.dumps({'model': payload['model'], 'p_yes': 0.58, 'call': 'YES', 'rationale': 'Debate resolved echo concern.'}), model=payload['model'], resp_id='judge-roster')
        p = task['personas'][0]
        if task['round'] >= 2:
            assert task['swarm_board_summary'] is not None
        row = {
            'decision_id': f"{task['group']}-r{task['round']}-{p['id']}",
            'persona': p['id'],
            'archetype': p['archetype'],
            'group': task['group'],
            'round': task['round'],
            'model': payload['model'],
            'action': 'buy' if p['archetype'] != 'contrarian' else 'hold',
            'p_yes': 0.65 if p['archetype'] == 'fundamentals' else (0.55 if p['archetype'] == 'sentiment' else 0.42),
            'confidence': 0.68,
            'rationale': f"{p['reasoning_pattern'][:60]} based on {task['seed_posts'][0]['platform']}.",
            'cited_decision_ids': [task['peer_decisions'][0]['decision_id']] if task['peer_decisions'] else [],
            'cited_seed_ids': [task['seed_posts'][0]['id']],
            'sources': [task['seed_posts'][0]['url']],
        }
        return chat_response(json.dumps(row), model=payload['model'], resp_id=f"r-{len(seen_payloads)}")

    snapshot = {
        'schema_version': 1, 'provenance': 'polymarket-public-api', 'data_provider': 'SandBase',
        'snapshot_at': '2026-12-08T10:00:00Z', 'rumour': '',
        'market': {'slug': 'swarm-roster-bet', 'question': 'Will multi-model swarm agree?', 'description': 'Rules', 'yes_price': 0.5, 'yes_label': 'Yes', 'endDate': '2026-12-09T10:00:00Z', 'closed': False, 'source_url': 'https://polymarket.com/event/swarm-roster-bet'},
        'posts': [{'id': 'newsletter-1', 'text': 'Newsletter: macro shift.', 'url': 'https://example.substack.com/p/1', 'platform': 'Newsletter', 'author': 'Substack'}],
        'history': [], 'book': None, 'snapshot_sha256': 'b' * 64,
    }
    roster = {'contrarian': 'moonshotai/kimi-k3.1-pro', 'p02': 'anthropic/claude-sonnet-5.5'}
    client = SandBaseLLMClient('sb-key', opener=opener)
    provider = SandBaseProvider(client, cache_dir=tmp_path / 'cache', workers=4, model_roster=roster)
    rows, judge = orchestrate(snapshot, provider, model='deepseek/deepseek-v4.1-flash:free', judge_model='deepseek/deepseek-v4-pro')
    assert len(rows) == 40 and judge['model'] == 'deepseek/deepseek-v4-pro'
    p02_rows = [r for r in rows if r['persona'] == 'p02']
    p08_rows = [r for r in rows if r['persona'] == 'p08']
    assert all(r['model'] == 'anthropic/claude-sonnet-5.5' for r in p02_rows)
    assert all(r['model'] == 'moonshotai/kimi-k3.1-pro' for r in p08_rows)
    persona_temps = {round(p['temperature'], 2) for p in seen_payloads if p['temperature'] != 0.2}
    assert len(persona_temps) == len({round(p['temperature'], 2) for p in PERSONAS})
