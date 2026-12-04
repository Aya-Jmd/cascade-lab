import pytest

from cascade import market


@pytest.mark.parametrize('comments',[False,True])
def test_public_comments_are_fetched_only_when_selected(monkeypatch,comments):
    calls=[]
    def fake_get(url):
        calls.append(url)
        if '/markets/slug/' in url:
            return {'slug':'selected-market','question':'Will the selected event occur?','outcomes':'["Yes","No"]','outcomePrices':'["0.3","0.7"]','clobTokenIds':'["yes-token","no-token"]','closed':False,'events':[{'id':'1','slug':'selected-event'}]}
        if '/comments?' in url:return [{'id':'7','body':'An unverified claim from a public comment.'}]
        if '/prices-history?' in url:return {'history':[{'t':1,'p':.3}]}
        if '/book?' in url:return {'bids':[],'asks':[]}
        raise AssertionError('Unexpected external endpoint')
    monkeypatch.setattr(market,'get_json',fake_get)
    snapshot=market.fetch_snapshot('selected-market',include_comments=comments)
    assert any('/comments?' in u for u in calls)==comments
    assert len(snapshot['posts'])==(1 if comments else 0)
    assert snapshot['fetch_errors']=={}
    assert snapshot['market']['yes_price']==.3
    assert snapshot['history']==[{'t':1,'p':.3}]
