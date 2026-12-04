from __future__ import annotations

import json
import os
import time
import base64
import hashlib
import secrets
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ENDPOINT = "https://antinuous.com/mcp"
ISSUER = "https://auth.antinuous.com"


def request_json(url, payload, token=None, *, form=False, headers=None):
    from urllib.parse import urlencode
    body = urlencode(payload).encode() if form else json.dumps(payload).encode()
    h = {"Content-Type": "application/x-www-form-urlencoded" if form else "application/json", "Accept": "application/json, text/event-stream"}
    h.update(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    try:
        with urlopen(Request(url, data=body, headers=h), timeout=90) as r:
            raw = r.read().decode()
            if "text/event-stream" in r.headers.get("Content-Type", ""):
                events = [json.loads(line[5:].strip()) for line in raw.splitlines() if line.startswith("data:")]
                value = next((e for e in reversed(events) if "result" in e or "error" in e), {})
            else:
                value = json.loads(raw) if raw else {}
            return value, dict(r.headers)
    except HTTPError as e:
        # Do not echo provider response bodies: they may contain user data or credentials.
        raise RuntimeError(f"Provider request failed (HTTP {e.code}) at {url.split('?')[0]}") from None


class Antinuous:
    """Discover real MCP tools; never guess swarm or output tool names."""
    def __init__(self, token=None, endpoint=ENDPOINT):
        self.token = token or os.environ.get("ANTINUOUS_ACCESS_TOKEN")
        if not self.token:
            raise ValueError("Connect Antinuous first, or set ANTINUOUS_ACCESS_TOKEN locally.")
        self.endpoint = endpoint
        self.session = None
        self.sequence = 0
        self.protocol = "2025-03-26"
        init = self.rpc("initialize", {"protocolVersion": self.protocol, "capabilities": {}, "clientInfo": {"name": "cascade-lab", "version": "0.1.0"}})
        self.protocol = init.get("protocolVersion", self.protocol)
        self.rpc("notifications/initialized", {}, notification=True)

    def rpc(self, method, params, notification=False):
        self.sequence += 1
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            message["id"] = self.sequence
        headers = {"MCP-Protocol-Version": self.protocol}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        token = self.token() if callable(self.token) else self.token
        result, response_headers = request_json(self.endpoint, message, token, headers=headers)
        self.session = response_headers.get("Mcp-Session-Id", response_headers.get("mcp-session-id", self.session))
        if result.get("error"):
            raise RuntimeError(f"MCP {method} failed: {result['error'].get('code')}")
        return result.get("result", {})

    def tools(self):
        tools, cursor = [], None
        while True:
            response = self.rpc("tools/list", {"cursor": cursor} if cursor else {})
            tools.extend(response.get("tools", []))
            cursor = response.get("nextCursor")
            if not cursor:
                return tools

    def call(self, name, arguments):
        result = self.rpc("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise RuntimeError(f"Antinuous tool {name} rejected the request; inspect its schema and permissions.")
        return result


class AgentIdentity:
    """Official claim flow. Credentials stay in memory; nothing is sent to social channels."""
    def __init__(self):
        self.registration = None
        self.token = None
        self.expires_at = 0
        self.attempt_uri = None
        self.email = None
        self.oauth = None

    def oauth_start(self, redirect_uri, client_id=None):
        """Standards-based OAuth authorization code flow with PKCE, from issuer metadata."""
        from urllib.parse import urlencode
        with urlopen(ISSUER + "/.well-known/oauth-authorization-server", timeout=20) as response:
            metadata = json.load(response)
        if metadata.get("issuer") != ISSUER:
            raise ValueError("Unexpected OAuth issuer")
        if client_id:
            client = {"client_id": client_id}
        else:
            client, _ = request_json(metadata["registration_endpoint"], {
                "client_name": "Cascade Lab", "redirect_uris": [redirect_uri],
                "grant_types": ["authorization_code"], "response_types": ["code"],
                "token_endpoint_auth_method": "none"})
        verifier = secrets.token_urlsafe(48)
        state = secrets.token_urlsafe(32)
        self.oauth = {"client_id": client["client_id"], "redirect_uri": redirect_uri,
                      "verifier": verifier, "state": state, "token_endpoint": metadata["token_endpoint"]}
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        return {"authorization_uri": metadata["authorization_endpoint"] + "?" + urlencode({
            "client_id": client["client_id"], "redirect_uri": redirect_uri, "response_type": "code",
            "code_challenge": challenge, "code_challenge_method": "S256", "state": state,
            "scope": "openid", "resource": ENDPOINT})}

    def oauth_complete(self, params):
        if not self.oauth or not self.oauth.get("state") or not secrets.compare_digest(params.get("state", ""), self.oauth["state"]):
            raise ValueError("Invalid OAuth state")
        if params.get("iss") and params["iss"] != ISSUER:
            raise ValueError("Unexpected OAuth callback issuer")
        if not params.get("code"):
            raise ValueError("Authorization was not completed")
        result, _ = request_json(self.oauth["token_endpoint"], {
            "grant_type": "authorization_code", "client_id": self.oauth["client_id"],
            "code": params["code"], "code_verifier": self.oauth["verifier"],
            "redirect_uri": self.oauth["redirect_uri"], "resource": ENDPOINT}, form=True)
        self.token = result["access_token"]
        self.registration = None
        self.expires_at = time.time() + result.get("expires_in", 300)
        self.oauth.pop("verifier", None)
        self.oauth.pop("state", None)

    def start(self, email):
        if self.registration and self.email == email and self.attempt_uri:
            return {"verification_uri": self.attempt_uri}
        self.registration, _ = request_json(ISSUER + "/agent/identity", {"type": "service_auth", "login_hint": email})
        claim = self.registration.get("claim", {}).get("token")
        if not claim:
            raise RuntimeError("Antinuous did not issue a claim token")
        attempt, _ = request_json(ISSUER + "/agent/identity/claim", {"type": "service_auth", "claim_token": claim, "login_hint": email})
        self.attempt_uri = attempt["attempt"]["verification_uri"]
        self.email = email
        return {"verification_uri": self.attempt_uri}

    def complete(self, code):
        if not self.registration:
            raise ValueError("Start the connection first")
        result, _ = request_json(ISSUER + "/agent/identity/claim/complete", {"claim_token": self.registration["claim"]["token"], "user_code": code})
        if not result.get("identity", {}).get("assertion"):
            raise ValueError("Claim not completed. Finish signing in and use the displayed code.")
        self.registration = result
        self.access_token()

    def access_token(self):
        if self.token and time.time() < self.expires_at - 30:
            return self.token
        if not self.registration or not self.registration.get("identity", {}).get("assertion"):
            return os.environ.get("ANTINUOUS_ACCESS_TOKEN")
        result, _ = request_json(ISSUER + "/oauth2/token", {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": self.registration["identity"]["assertion"], "resource": ENDPOINT}, form=True)
        self.token = result["access_token"]
        self.expires_at = time.time() + result.get("expires_in", 300)
        return self.token


def unpack(result):
    if result.get("structuredContent") is not None:
        return result["structuredContent"]
    texts = [c["text"] for c in result.get("content", []) if c.get("type") == "text"]
    if len(texts) == 1:
        try:
            return json.loads(texts[0])
        except ValueError:
            pass
    raise ValueError("Tool result is not structured JSON; configure an explicit result extractor.")


def select(value, path):
    for key in path.split(".") if path else []:
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def substitute(value, variables):
    if isinstance(value, str) and value.startswith("$") and value[1:] in variables:
        return variables[value[1:]]
    if isinstance(value, list):
        return [substitute(v, variables) for v in value]
    if isinstance(value, dict):
        return {k: substitute(v, variables) for k, v in value.items()}
    return value


class SwarmProvider:
    def __init__(self, client, config):
        self.client, self.config = client, config
        actual = {t["name"] for t in client.tools()}
        for role in ["submit", "status", "results"]:
            if config[role]["tool"] not in actual:
                raise ValueError(f"Configured {role} tool is not advertised by Antinuous")
        self.raw = []

    def run(self, prompt, model):
        config = self.config
        variables = {"prompt": prompt, "model": model}
        submit = unpack(self.client.call(config["submit"]["tool"], substitute(config["submit"]["arguments"], variables)))
        variables["run_id"] = select(submit, config["run_id_path"])
        deadline = time.monotonic() + config.get("timeout_seconds", 900)
        delay = config.get("poll_seconds", 4)
        while time.monotonic() < deadline:
            status = unpack(self.client.call(config["status"]["tool"], substitute(config["status"]["arguments"], variables)))
            state = select(status, config["status_path"])
            if state in config.get("failed_states", ["failed", "cancelled"]):
                raise RuntimeError(f"Antinuous run ended with status {state}")
            if state in config["complete_states"]:
                break
            time.sleep(min(delay, 10))
        else:
            raise TimeoutError("Antinuous run exceeded its time budget")
        result = self.client.call(config["results"]["tool"], substitute(config["results"]["arguments"], variables))
        data = unpack(result)
        self.raw.append({"submit": submit, "status": status, "result": result, "model": model})
        selected = select(data, config.get("rows_path", ""))
        if isinstance(selected, str):
            selected = selected.strip()
            if selected.startswith("```json\n") and selected.endswith("```"):
                selected = selected[8:-3].strip()
            selected = json.loads(selected)
        return selected
