"""Offline end-to-end check of the SDK transport and authorization callback.

All HTTP requests use MockTransport. Only an ephemeral localhost port is real.
"""
import asyncio
from importlib.util import find_spec
import json
from pathlib import Path
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit, urlencode

from trii_lab.remote import fetch

BASE = "https://mock.example.invalid"
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@skipUnless(find_spec("mcp") and find_spec("httpx"), "SDK opcional no instalado")
class TransportTest(IsolatedAsyncioTestCase):
    async def test_oauth_discover_and_sync(self):
        import httpx
        import mcp.client.streamable_http  # Load SDK type declarations before patching httpx.

        calls = []
        requests = []
        client = httpx.AsyncClient

        def transport(req):
            self.assertEqual(req.url.host, "mock.example.invalid")
            path = req.url.path
            requests.append(path)
            if path.startswith("/.well-known/oauth-protected-resource"):
                return httpx.Response(200, json={"resource":BASE+"/mcp","authorization_servers":[BASE]})
            if path.startswith("/.well-known/oauth-authorization-server"):
                return httpx.Response(200, json={
                    "issuer": BASE, "authorization_endpoint": BASE+"/authorize",
                    "token_endpoint": BASE+"/token", "registration_endpoint": BASE+"/register",
                    "response_types_supported":["code"], "code_challenge_methods_supported":["S256"]})
            if path == "/register":
                info = json.loads(req.content)
                self.assertTrue(info["redirect_uris"][0].startswith("http://127.0.0.1:"))
                return httpx.Response(201, json={**info,"client_id":"offline-example"})
            if path == "/token":
                self.assertIn(b"code_verifier=", req.content)
                return httpx.Response(200, json={"access_token":"offline","token_type":"Bearer","expires_in":3600})
            self.assertEqual(path, "/mcp")
            if not req.headers.get("Authorization"):
                return httpx.Response(401,headers={"WWW-Authenticate":
                    f'Bearer resource_metadata="{BASE}/.well-known/oauth-protected-resource/mcp"'})
            body = json.loads(req.content)
            method = body["method"]
            calls.append(method)
            if method == "notifications/initialized":
                return httpx.Response(202)
            if method == "initialize":
                answer = {"protocolVersion":body["params"]["protocolVersion"],"capabilities":{"tools":{}},
                          "serverInfo":{"name":"simulated","version":"1"}}
            elif method == "tools/list":
                answer = {"tools":[{"name":"example_portfolio","annotations":{"readOnlyHint":True},
                                    "inputSchema":{"type":"object","properties":{}}}]}
            elif method == "tools/call":
                self.assertEqual(body["params"]["name"],"example_portfolio")
                self.assertEqual(body["params"]["arguments"],{})
                answer = {"content":[], "structuredContent":json.loads(
                    (EXAMPLES/"response.json").read_text(encoding="utf-8"))}
            else:
                self.fail(f"Unexpected method {method}")
            return httpx.Response(200, json={"jsonrpc":"2.0","id":body["id"],"result":answer})

        async def redirect(local, url):
            q = parse_qs(urlsplit(url).query)
            self.assertEqual(q["code_challenge_method"], ["S256"])
            self.assertEqual(q["redirect_uri"], [local.url])
            local.state = q["state"][0]
            rx, tx = await asyncio.open_connection("127.0.0.1", int(local.host.split(":")[1]))
            target = "/callback?" + urlencode({"state":local.state,"code":"test"})
            tx.write(f"GET {target} HTTP/1.1\r\nHost: {local.host}\r\n\r\n".encode())
            answer = await rx.read()
            tx.close()
            await tx.wait_closed()
            self.assertIn(b"HTTP/1.1 200", answer)

        with (patch("trii_lab.remote.ENDPOINT", BASE+"/mcp"),
              patch("trii_lab.remote.Loopback.redirect", redirect),
              patch("httpx.AsyncClient", lambda **kw: client(transport=httpx.MockTransport(transport), **kw))):
            tools = await asyncio.wait_for(fetch(), 10)
            self.assertNotIn("tools/call",calls)
            mapping = json.loads((EXAMPLES/"mapping.json").read_text(encoding="utf-8"))
            mapping["fingerprint"] = tools[0]["fingerprint"]
            snapshot = await asyncio.wait_for(fetch(mapping,4000,"2026-01-12T16:00:00-05:00"),10)
            self.assertEqual(snapshot.stress()["base"], 10000000)
            self.assertEqual(calls.count("tools/call"),1)
            self.assertEqual(requests.count("/token"),2)
