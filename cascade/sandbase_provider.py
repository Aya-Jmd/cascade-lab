"""SandBase OpenAI-compatible LLM provider with per-persona calls, caching, and budget controls."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import copy
import hashlib
import json
from pathlib import Path
import socket
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .models import validate_rows
from .native_provider import BOUNDARY, RunCancelled
from .sandbase import stored_key
from .storage import write_json

BASE_URL = 'https://api.sandbase.ai/v1'
LLM_SEM = threading.Semaphore(8)
DEFAULT_SANDBASE_MODEL = 'deepseek/deepseek-v4.1-flash:free'
SUGGESTED_SANDBASE_MODELS = [
    'deepseek/deepseek-v4.1-flash:free',
    'deepseek/deepseek-v4.1-flash',
    'deepseek/deepseek-v4-pro',
    'moonshotai/kimi-k3.1-pro',
    'anthropic/claude-sonnet-5.5',
    'openai/gpt-6.2-sol',
    'google/gemini-4-hydrogen',
]
DEFAULT_SWARM_ROSTER = {
    'persona_default': 'deepseek/deepseek-v4.1-flash',
    'judge': 'anthropic/claude-haiku-4.5',
    'model_roster': {
        'p01': 'deepseek/deepseek-v4.1-flash',
        'p02': 'anthropic/claude-haiku-4.5',
        'p03': 'google/gemini-3-flash-preview',
        'p04': 'openai/gpt-4o-mini',
        'p05': 'x-ai/grok-4.6',
        'p06': 'deepseek/deepseek-v4.1-flash',
        'p07': 'google/gemini-2.5-flash-lite',
        'p08': 'moonshotai/kimi-k3',
        'p09': 'openai/gpt-4.1-mini',
        'p10': 'meta/llama-3.3-70b-instruct',
    },
}


def parse_json_answer(text):
    """Extract a strict JSON object or array from an assistant message."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError('SandBase LLM returned an empty assistant message')
    cleaned = text.strip()
    if cleaned.startswith('```json'):
        cleaned = cleaned[7:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
    elif cleaned.startswith('```'):
        cleaned = cleaned[3:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        decoder = json.JSONDecoder()
        start = min((i for i in (cleaned.find('{'), cleaned.find('[')) if i >= 0), default=-1)
        if start < 0:
            raise ValueError('SandBase LLM response did not contain JSON') from None
        value, trailing = decoder.raw_decode(cleaned[start:])
        if trailing and cleaned[start + trailing:].strip():
            # Allow trailing whitespace only; reject extra concatenated JSON blobs.
            extra = cleaned[start + trailing:].strip()
            if extra.startswith('{') or extra.startswith('['):
                raise ValueError('SandBase LLM response contained multiple JSON blocks') from None
    if not isinstance(value, (dict, list)):
        raise ValueError('SandBase LLM must return a JSON object or decision array')
    return value


class SandBaseLLMClient:
    """OpenAI-compatible client for SandBase /v1/models and /v1/chat/completions."""

    def __init__(self, key=None, *, root=None, base_url=BASE_URL, opener=None, timeout_seconds=65):
        self.key = (key or (stored_key(root) if root is not None else '')).strip()
        if not self.key:
            raise ValueError('Connecter une clé SandBase (SANDBASE_API_KEY ou .secrets/sandbase-api-key.txt)')
        self.base_url = base_url.rstrip('/')
        self.opener = opener or urlopen
        self.timeout_seconds = timeout_seconds

    def models(self):
        request = Request(
            self.base_url + '/models',
            method='GET',
            headers={'Authorization': 'Bearer ' + self.key, 'Accept': 'application/json'},
        )
        try:
            with self.opener(request, timeout=20) as response:
                payload = json.load(response)
        except HTTPError as error:
            raise RuntimeError(f'SandBase models HTTP {error.code}; réponse masquée pour protéger les identifiants') from None
        except URLError:
            raise RuntimeError('SandBase models endpoint inaccessible') from None
        items = payload.get('data', payload) if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            raise ValueError('SandBase models response must be a list')
        return [item for item in items if isinstance(item, dict) and item.get('id')]

    def chat(self, prompt, *, model, system=BOUNDARY, max_tokens=4096, temperature=0.2, cancel_event=None):
        last_error = None
        current_tokens = max_tokens
        for attempt in range(4):
            body = json.dumps({
                'model': model,
                'messages': [
                    {'role': 'system', 'content': system},
                    {'role': 'user', 'content': prompt},
                ],
                'max_tokens': current_tokens,
                'temperature': temperature,
            }, ensure_ascii=False).encode('utf-8')
            if cancel_event is not None and cancel_event.is_set():
                raise RunCancelled('Research cancelled before SandBase LLM request')
            request = Request(
                self.base_url + '/chat/completions',
                data=body,
                method='POST',
                headers={
                    'Authorization': 'Bearer ' + self.key,
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                },
            )
            try:
                with LLM_SEM:
                    with self.opener(request, timeout=self.timeout_seconds) as response:
                        payload = json.load(response)
            except HTTPError as error:
                if error.code in {429, 502, 503, 504} and attempt < 3:
                    last_error = RuntimeError(f'SandBase LLM HTTP {error.code}')
                    time.sleep(min(12.0, 2.0 * (2 ** attempt)))
                    continue
                raise RuntimeError(f'SandBase LLM HTTP {error.code}; réponse masquée pour protéger les identifiants') from None
            except URLError as error:
                if not isinstance(getattr(error, 'reason', None), socket.gaierror) and attempt < 3:
                    last_error = RuntimeError(f'SandBase LLM connection error: {type(error).__name__}')
                    time.sleep(min(10.0, 1.5 * (2 ** attempt)))
                    continue
                raise RuntimeError('SandBase LLM endpoint inaccessible') from None
            except (TimeoutError, OSError) as error:
                if attempt < 3:
                    last_error = RuntimeError(f'SandBase LLM connection error: {type(error).__name__}')
                    time.sleep(min(10.0, 1.5 * (2 ** attempt)))
                    continue
                raise RuntimeError('SandBase LLM endpoint inaccessible') from None

            choices = payload.get('choices') or []
            if not choices or not isinstance(choices[0], dict):
                raise ValueError('SandBase LLM response missing choices')
            message = choices[0].get('message') or {}
            finish_reason = choices[0].get('finish_reason')
            content = message.get('content') or ''
            if not content.strip() and finish_reason == 'length':
                if attempt == 0 and current_tokens < 6144:
                    current_tokens = 6144
                    continue
                raise ValueError('SandBase LLM reached max_tokens during reasoning before JSON output')
            try:
                answer = parse_json_answer(content)
                break
            except ValueError:
                if attempt == 0:
                    continue
                raise
        else:
            raise last_error or RuntimeError('SandBase LLM request failed')
        runtime_model = str(payload.get('model') or '').strip() or None
        metadata = {
            'response_id': str(payload.get('id') or ''),
            'requested_model': model,
            'runtime_model': runtime_model,
            'usage': payload.get('usage') or {},
            'finish_reason': finish_reason,
        }
        return answer, metadata


class SandBaseProvider:
    """Ten separate SWARM persona runs per cohort/round via SandBase Chat Completions."""

    def __init__(self, client, *, progress=lambda message: None, cache_dir=None,
                 max_calls=51, workers=10, max_tokens=4096, cancel_event=None, model_roster=None):
        self.client = client
        self.progress = progress
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.max_calls = max_calls
        self.workers = workers
        self.max_tokens = max_tokens
        self.model_roster = {str(k): str(v).strip() for k, v in model_roster.items() if str(v).strip()} if isinstance(model_roster, dict) else None
        self.raw = []
        self.lock = threading.Lock()
        self.call_count = 0
        self.cancel_event = cancel_event or threading.Event()
        if type(max_calls) is not int or not 1 <= max_calls <= 51 or type(workers) is not int or not 1 <= workers <= 10:
            raise ValueError('Request budget must be 1..51 and concurrency 1..10')
        self.budget_path = Path(cache_dir) / '.budget.json' if cache_dir else None
        if self.budget_path:
            if self.budget_path.exists():
                saved = json.loads(self.budget_path.read_text(encoding='utf-8'))
                if type(saved.get('started_calls')) is not int or saved['started_calls'] < 0 or type(saved.get('limit')) is not int or not 1 <= saved['limit'] <= 51:
                    raise ValueError('Saved request budget is invalid; inspect the checkpoint')
                self.call_count = saved['started_calls']
                self.max_calls = min(max_calls, saved['limit'])
            else:
                self.call_count = len([p for p in Path(cache_dir).glob('*.json') if not p.name.startswith('.')])
            write_json(self.budget_path, {'started_calls': self.call_count, 'limit': self.max_calls})

    def model_for(self, persona, default_model):
        if self.model_roster:
            chosen = self.model_roster.get(persona.get('id', '')) or self.model_roster.get(persona.get('archetype', ''))
            if chosen:
                return chosen
        return str(persona.get('model') or default_model).strip() or default_model

    def single(self, prompt, model, *, temperature=0.2, system=BOUNDARY):
        if self.cancel_event.is_set():
            raise RunCancelled('Research cancelled before starting another request')
        if temperature == 0.2 and system == BOUNDARY:
            digest = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
        else:
            digest = hashlib.sha256(json.dumps({'prompt': prompt, 'system': system, 'temperature': temperature}, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()
        if self.cache_dir:
            for path in Path(self.cache_dir).glob('*.json'):
                if path.name.startswith('.'):
                    continue
                try:
                    record = json.loads(path.read_text(encoding='utf-8'))
                except (ValueError, OSError):
                    self.progress('A damaged provider cache record was skipped; its budget slot remains consumed')
                    continue
                if not isinstance(record, dict):
                    self.progress('A malformed provider cache record was skipped; its budget slot remains consumed')
                    continue
                if record.get('prompt_sha256') == digest and record.get('requested_model') == model and record.get('validated_json') and 'answer' in record:
                    with self.lock:
                        self.raw.append(record)
                    return copy.deepcopy(record['answer']), record

        with self.lock:
            if self.call_count >= self.max_calls:
                raise ValueError('Swarm call budget reached; inspect cached runs before continuing')
            self.call_count += 1
            if self.budget_path:
                write_json(self.budget_path, {'started_calls': self.call_count, 'limit': self.max_calls})

        key = hashlib.sha256((digest + model + str(time.time_ns())).encode('utf-8')).hexdigest()[:24]
        record = {
            'provider': 'SandBase',
            'request_id': 'sandbase-' + key,
            'prompt_sha256': digest,
            'requested_model': model,
            'runtime_model': None,
            'validated_json': False,
        }
        try:
            answer, meta = self.client.chat(prompt, model=model, system=system, max_tokens=self.max_tokens, temperature=temperature, cancel_event=self.cancel_event)
            record.update(
                response_id=meta.get('response_id', ''),
                runtime_model=meta.get('runtime_model'),
                temperature=temperature,
                usage=meta.get('usage', {}),
                finish_reason=meta.get('finish_reason'),
                validated_json=True,
                answer=answer,
            )
            if self.cache_dir:
                write_json(self.cache_dir / (key + '.json'), record)
            with self.lock:
                self.raw.append(record)
            return copy.deepcopy(answer), record
        except Exception as error:
            record['error'] = str(error)
            if self.cache_dir:
                write_json(self.cache_dir / (key + '.json'), record)
            with self.lock:
                self.raw.append(record)
            raise

    def run(self, prompt, model):
        try:
            task = json.loads(prompt)
        except ValueError:
            task = {}
        if 'personas' not in task or 'row_schema' not in task:
            answer, record = self.single(prompt, model)
            if isinstance(answer, dict):
                runtime_model = record.get('runtime_model')
                if runtime_model and answer.get('model') == runtime_model:
                    answer['model'] = model
                answer['runtime_model'] = runtime_model
                answer['provider_run_ref'] = record.get('response_id', '')
            return answer

        round_abort = threading.Event()
        seed_list = sorted(s['id'] for s in task['seed_posts'])
        peer_list = sorted(p['decision_id'] for p in task['peer_decisions'])
        source_list = sorted(task.get('source_urls', [s['url'] for s in task['seed_posts']]))

        def persona_run(persona):
            target_model = self.model_for(persona, model)
            persona_temp = float(persona.get('temperature', 0.55))
            pattern = persona.get('reasoning_pattern') or persona.get('brief', '')
            focus = persona.get('evidence_focus', 'all supplied evidence')
            persona_system = (
                f"{BOUNDARY} You are {persona['name']} ({persona['id']}, {persona['archetype']} archetype) inside a collaborative SWARM forecasting cluster. "
                f"Distinct cognitive methodology: {pattern} Evidence priority: {focus}. "
                f"Think independently rather than cloning market yes_price or repeating peers mechanically; weigh social trends, newsletters, primary news, and market mechanics through your specific lens."
            )
            own = {**task, 'personas': [persona], 'model': target_model}
            own['task'] = (
                f"Evaluate ONLY persona {persona['id']} ({persona['name']}) in {task.get('swarm_phase', task['group'])}. "
                "Return one decision JSON object, not an array. Apply your assigned reasoning_pattern independently and keep rationale concise (2-4 sharp sentences citing concrete sources and any challenged peer thesis)."
            )
            own['row_schema'] = {
                **task['row_schema'],
                'persona': persona['id'],
                'archetype': persona['archetype'],
                'model': target_model,
                'decision_id': f"{task['group']}-r{task['round']}-{persona['id']}",
            }
            serialized = json.dumps(own, ensure_ascii=False)
            for attempt in range(3):
                if round_abort.is_set() or self.cancel_event.is_set():
                    raise RunCancelled('Research cancelled before starting another request')
                answer, record = self.single(serialized, target_model, temperature=persona_temp, system=persona_system)
                row = answer[0] if isinstance(answer, list) and len(answer) == 1 else answer
                if isinstance(row, dict) and record.get('runtime_model') and row.get('model') == record.get('runtime_model'):
                    row['model'] = target_model
                try:
                    validate_rows(
                        [row],
                        group=task['group'],
                        round_n=task['round'],
                        peers=set(peer_list),
                        seeds=set(seed_list),
                        model=target_model,
                        allowed_sources=set(source_list),
                        personas=[persona],
                    )
                except ValueError as error:
                    if attempt >= 2:
                        raise
                    serialized += (
                        f'\nCorrect this validation error and return the same assigned persona: {error}. '
                        f'Valid cited_seed_ids={seed_list}; valid cited_decision_ids={peer_list}; valid sources={source_list}.'
                    )
                    continue
                row['runtime_model'] = record.get('runtime_model')
                row['provider_run_ref'] = record.get('response_id', '')
                self.progress(f"{task['group']} round {task['round']}: {persona['id']} complete")
                return row

        results = {}
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            pending = {pool.submit(persona_run, p): p['id'] for p in task['personas']}
            try:
                for future in as_completed(pending):
                    results[pending[future]] = future.result()
            except Exception:
                round_abort.set()
                for future in pending:
                    future.cancel()
                raise
        return [results[p['id']] for p in task['personas']]
