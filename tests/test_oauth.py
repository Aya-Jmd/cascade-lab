import json

import pytest

from cascade import antinuous


def test_oauth_pkce_and_callback_state(monkeypatch):
    from urllib.parse import parse_qs, urlparse
    class Response:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self): return json.dumps({'issuer':antinuous.ISSUER,'registration_endpoint':'https://auth.antinuous.com/oauth2/register','authorization_endpoint':'https://auth.antinuous.com/oauth2/authorize','token_endpoint':'https://auth.antinuous.com/oauth2/token'}).encode()
    monkeypatch.setattr(antinuous,'urlopen',lambda *a,**k:Response())
    calls=[]
    def request(url,payload,**kwargs):
        calls.append((url,payload,kwargs))
        return ({'client_id':'test-client'} if url.endswith('register') else {'access_token':'test-token','expires_in':300}),{}
    monkeypatch.setattr(antinuous,'request_json',request)
    identity=antinuous.AgentIdentity()
    uri=identity.oauth_start('http://127.0.0.1:5174/oauth/callback')['authorization_uri']
    q=parse_qs(urlparse(uri).query)
    assert q['scope']==['openid'] and q['code_challenge_method']==['S256']
    assert calls[0][1]['grant_types']==['authorization_code']
    assert identity.oauth['verifier'] not in uri
    with pytest.raises(ValueError,match='Invalid OAuth state'):
        identity.oauth_complete({'state':'wrong','code':'x'})
    identity.oauth_complete({'state':q['state'][0],'code':'authorization-code'})
    assert identity.access_token()=='test-token'
    assert 'verifier' not in identity.oauth and 'state' not in identity.oauth
    assert calls[-1][1]['grant_type']=='authorization_code'
