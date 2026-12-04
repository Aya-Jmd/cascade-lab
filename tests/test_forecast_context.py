import json

import pytest

from cascade.engine import decision_prompt, orchestrate, time_context, observed_market_data


def snapshot():
    return {'snapshot_at': '2026-12-04T00:00:00Z', 'rumour': 'An unverified claim', 'posts': [],
            'market': {'slug': 'a-market', 'question': 'Will this happen?', 'description': 'Public resolution rules',
                       'yes_price': .3, 'yes_label': 'Yes', 'endDate': '2026-12-31T00:00:00Z', 'closed': False}}


def test_exact_horizon_and_market_source_exist_even_without_comments():
    value = json.loads(decision_prompt(snapshot(), 'control', 0, [], 'model'))
    assert value['time_context']['days_to_scheduled_end'] == 27
    assert value['market']['source_url'] in value['source_urls']
    assert value['seed_posts'] == [] and value['peer_decisions'] == []
    assert 'outcome' not in value['market']


def test_timezone_offsets_produce_the_same_horizon():
    value = snapshot()
    value['snapshot_at'] = '2026-12-04T01:00:00+01:00'
    assert time_context(value)['days_to_scheduled_end'] == 27


def test_expired_window_rejects_before_any_inference():
    value = snapshot()
    value['market']['endDate'] = '2026-12-03T00:00:00Z'
    class Never:
        def run(self, *args): raise AssertionError('Inference must not start')
    with pytest.raises(ValueError, match='scheduled market end'):
        orchestrate(value, Never(), model='model', judge_model='judge')


def test_naive_snapshot_time_is_rejected():
    value = snapshot()
    value['snapshot_at'] = '2026-12-04T00:00:00'
    with pytest.raises(ValueError, match='timezone-aware'): time_context(value)


def test_market_dynamics_use_only_valid_points_before_the_frozen_time():
    value=snapshot()
    from datetime import datetime
    captured=datetime.fromisoformat(value['snapshot_at'].replace('Z','+00:00')).timestamp()
    value['history']=[{'t':captured-120,'p':.2},{'t':captured-60,'p':.3},
                      {'t':captured+10,'p':1},{'t':captured-30,'p':'NaN'}, {'t':True,'p':.4}]
    value['book']={'bids':[{'price':'.29','size':'10'},{'price':'nan','size':'9'}],
                   'asks':[{'price':'.31','size':'20'}]}
    result=observed_market_data(value)
    assert result['history_points']==2 and result['history_change_pp']==10
    assert result['last_history_age_seconds']==60
    assert result['best_bid']==.29 and result['best_ask']==.31 and result['spread']==.02
    assert result['top5_bid_size']==10 and result['top5_ask_size']==20
