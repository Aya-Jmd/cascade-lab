import hashlib
import json
import threading

import pytest

from cascade.native_provider import NativeProvider, RunCancelled, RunProvider


def result(value):
    return {'content': [{'type': 'text', 'text': json.dumps(value)}]}


class Client:
    def __init__(self):
        self.starts, self.stops = [], []

    def call(self, name, arguments):
        if name == 'start_run':
            self.starts.append(arguments['request_id'])
            return result({'thread_ref': 'owned-thread', 'run_ref': 'owned-run'})
        if name == 'wait_run_events':
            return result({'settled': True, 'runs': [{'ref': 'owned-run', 'status': 'completed'}]})
        if name == 'read_thread':
            return result({'items': [{'run_ref': 'owned-run', 'status': 'completed', 'sequence': 1,
                                      'model': {'id': 'actual-model'}, 'content': {'role': 'assistant', 'text': '{"p_yes":0.4}'}}]})
        if name == 'stop_run':
            self.stops.append(arguments)
            return result({})
        raise AssertionError(name)


def test_budget_survives_restart_and_cannot_be_silently_expanded(tmp_path):
    client = Client()
    first = NativeProvider(client, cache_dir=tmp_path, max_calls=1)
    first.single('one', 'requested', client=client)
    resumed = NativeProvider(client, cache_dir=tmp_path, max_calls=2)
    assert resumed.max_calls == 1 and resumed.call_count == 1
    answer, metadata = resumed.single('one', 'requested', client=client)
    assert answer['p_yes'] == .4 and metadata['runtime_model'] == 'actual-model'
    with pytest.raises(ValueError, match='budget reached'):
        resumed.single('two', 'requested', client=client)
    assert len(client.starts) == 1


@pytest.mark.parametrize('damaged', ['not-json', '[]'])
def test_damaged_cache_does_not_crash_or_refund_its_request_slot(tmp_path, damaged):
    (tmp_path/'broken.json').write_text(damaged)
    client = Client()
    provider = NativeProvider(client, cache_dir=tmp_path, max_calls=2)
    answer, _ = provider.single('new', 'requested', client=client)
    assert answer['p_yes'] == .4 and provider.call_count == 2
    resumed = NativeProvider(client, cache_dir=tmp_path, max_calls=2)
    with pytest.raises(ValueError, match='budget reached'):
        resumed.single('third', 'requested', client=client)


def test_ambiguous_submission_reuses_the_persisted_idempotency_key(tmp_path):
    class Ambiguous(Client):
        def call(self, name, arguments):
            if name == 'start_run' and not self.starts:
                self.starts.append(arguments['request_id'])
                raise RuntimeError('Transport response was lost after submission')
            return super().call(name, arguments)
    client = Ambiguous()
    with pytest.raises(RuntimeError, match='response was lost'):
        NativeProvider(client, cache_dir=tmp_path, max_calls=1).single('one', 'requested', client=client)
    value, _ = NativeProvider(client, cache_dir=tmp_path, max_calls=1).single('one', 'requested', client=client)
    assert value['p_yes'] == .4 and len(client.starts) == 2
    assert len(set(client.starts)) == 1


def test_existing_submitted_run_is_reattached_without_another_start(tmp_path):
    record = {'request_id': 'cascade-savedrequest', 'prompt_sha256': hashlib.sha256(b'one').hexdigest(),
              'requested_model': 'requested', 'submit': {'thread_ref': 'owned-thread', 'run_ref': 'owned-run'},
              'error': 'Provider request failed (HTTP 401)', 'events': [], 'pages': []}
    (tmp_path/'savedrequest.json').write_text(json.dumps(record))
    client = Client()
    value, metadata = NativeProvider(client, cache_dir=tmp_path, max_calls=1).single('one', 'requested', client=client)
    assert value['p_yes'] == .4 and not client.starts
    assert metadata['runtime_model'] == 'actual-model' and 'error' not in metadata


def test_cancel_before_submission_spends_no_request_slot(tmp_path):
    event = threading.Event()
    event.set()
    client = Client()
    provider = NativeProvider(client, cache_dir=tmp_path, cancel_event=event)
    with pytest.raises(RunCancelled): provider.single('one', 'requested', client=client)
    assert provider.call_count == 0 and not client.starts


def test_cancel_after_submission_stops_only_the_owned_run():
    event = threading.Event()
    class Cancelling(Client):
        def call(self, name, arguments):
            answer = super().call(name, arguments)
            if name == 'start_run': event.set()
            return answer
    client = Cancelling()
    with pytest.raises(RunCancelled):
        RunProvider(client, cancel_event=event).run('one', 'requested')
    assert client.stops == [{'thread_ref': 'owned-thread', 'run_ref': 'owned-run'}]


def test_corrupt_budget_fails_closed(tmp_path):
    (tmp_path/'.budget.json').write_text('{broken')
    client = Client()
    with pytest.raises(ValueError): NativeProvider(client, cache_dir=tmp_path)
    assert not client.starts


def test_cached_answer_is_not_changed_by_a_caller(tmp_path):
    client = Client()
    provider = NativeProvider(client, cache_dir=tmp_path)
    provider.single('one', 'requested', client=client)
    value, _ = provider.single('one', 'requested', client=client)
    value['p_yes'] = 1
    later, _ = provider.single('one', 'requested', client=client)
    assert later['p_yes'] == .4 and len(client.starts) == 1
