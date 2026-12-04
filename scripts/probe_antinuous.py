"""Discover public-trial MCP schemas without storing credentials or submitting jobs."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cascade.antinuous import Antinuous, ISSUER, request_json


def main():
    registration, _ = request_json(ISSUER + '/agent/identity', {'type':'anonymous'})
    assertion = registration['identity']['assertion']
    try:
        token, _ = request_json(ISSUER + '/oauth2/token', {'grant_type':'urn:ietf:params:oauth:grant-type:jwt-bearer','assertion':assertion,'resource':'https://antinuous.com/mcp'},form=True)
        client = Antinuous(token['access_token'])
        tools = client.tools()
        out=Path(__file__).resolve().parents[1]/'docs/antinuous-tools.json'
        out.write_text(json.dumps({'provenance':'official anonymous-trial MCP tools/list; no research submitted','tools':tools},indent=2),encoding='utf-8')
        print(json.dumps({'discovered_tools':[t['name'] for t in tools],'schemas_saved':str(out),'research_submitted':False}))
    finally:
        request_json(ISSUER+'/oauth2/revoke',{'token':assertion,'token_type_hint':'identity_assertion'},form=True)
        print('Temporary anonymous agent registration revoked. No credentials saved.')


if __name__=='__main__':main()
