from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock

from trii_lab.bridge import BridgeError, allowed, catalog, normalize, read_portfolio
from trii_lab.remote import Loopback

ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-01-12T16:00:00-05:00"


def fixture(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def fake_tool(name):
    item = Mock()
    item.model_dump.return_value = dict(name=name, inputSchema={"type":"object"},
                                        annotations={"readOnlyHint":True})
    item.name = name
    return item


def page(name, cursor=None):
    return SimpleNamespace(tools=[fake_tool(name)], nextCursor=cursor)


class BridgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_pagination_is_discovery_only(self):
        session = AsyncMock()
        session.list_tools.side_effect = [page("b","next"), page("a")]
        tools = await catalog(session)
        self.assertEqual([t["name"] for t in tools],["a","b"])
        session.call_tool.assert_not_called()

    async def test_broken_catalog(self):
        for pages in ([page("a","next"), page("b","next")], [page("a","next"), page("a")]):
            session = AsyncMock()
            session.list_tools.side_effect = pages
            with self.assertRaises(BridgeError):
                await catalog(session)

    async def test_denied_tools(self):
        for name in ["buy_portfolio", "place_order", "portfolio_sell", "delete_positions",
                     "portfolio_cancel", "orders", "unrelated", "portfolio_transfer"]:
            self.assertFalse(allowed(dict(name=name, inputSchema={"type":"object"},
                                          annotations={"readOnlyHint":True})))

    async def test_read_requires_pinned_definition(self):
        session = AsyncMock()
        session.list_tools.return_value = page("example_portfolio")
        tools = await catalog(session)
        mapping = fixture("mapping.json")
        with self.assertRaises(BridgeError):
            await read_portfolio(session, tools, mapping, 4000, DATE)
        mapping["fingerprint"] = tools[0]["fingerprint"]
        for change in [{"annotations": {}}, {"annotations":{"readOnlyHint":False}},
                       {"annotations":{"destructiveHint":True,"readOnlyHint":True}},
                       {"inputSchema":{"type":"object","required":["id"]}}]:
            with self.assertRaises(BridgeError):
                await read_portfolio(session, [dict(tools[0], **change)], mapping, 4000, DATE)
        session.call_tool.assert_not_called()

    async def test_structured_data(self):
        session = AsyncMock()
        session.list_tools.return_value = page("example_portfolio")
        tools = await catalog(session)
        mapping = fixture("mapping.json")
        mapping["fingerprint"] = tools[0]["fingerprint"]
        session.call_tool.return_value = SimpleNamespace(isError=False, structuredContent=fixture("response.json"))
        data = await read_portfolio(session, tools, mapping, 4000, DATE)
        session.call_tool.assert_awaited_once_with("example_portfolio", arguments={})
        self.assertEqual(data.stress(us=-15, fx=-10)["after"], 9060000)

    async def test_no_partial_report(self):
        payload = fixture("response.json")
        bad = deepcopy(payload)
        del bad["sample"]["holdings"][0]["quote"]
        for obj in (None, [], {}, bad, dict(payload, nextCursor="next")):
            with self.assertRaises(BridgeError):
                normalize(obj, fixture("mapping.json"), 4000, DATE)

    async def test_callback_state_and_host(self):
        import asyncio
        async with Loopback() as local:
            local.state = "expected"
            for state, host, expected in [("bad",local.host,400),("expected","wrong",400),
                                          ("expected",local.host,200),("expected",local.host,400)]:
                rx, tx = await asyncio.open_connection("127.0.0.1", int(local.host.split(":")[1]))
                tx.write(f"GET /callback?code=sample&state={state} HTTP/1.1\r\nHost: {host}\r\n\r\n".encode())
                response = await rx.read()
                tx.close()
                await tx.wait_closed()
                self.assertIn(f"HTTP/1.1 {expected}".encode(),response)
                self.assertNotIn(b"sample",response)
            self.assertEqual(await local.callback(), ("sample","expected"))

    async def test_in_memory_server(self):
        try:
            from mcp.server.fastmcp import FastMCP
            from mcp.shared.memory import create_connected_server_and_client_session
            from mcp.types import ToolAnnotations
        except ImportError:
            self.skipTest("Instala requirements-mcp.txt para la prueba de integración.")
        app = FastMCP("offline test")
        calls = []

        @app.tool(annotations=ToolAnnotations(readOnlyHint=True))
        def example_portfolio() -> dict[str, object]:
            calls.append("read")
            return fixture("response.json")

        @app.tool(annotations=ToolAnnotations(readOnlyHint=False))
        def portfolio_update() -> dict:
            raise AssertionError("unexpected write")

        async with create_connected_server_and_client_session(app) as session:
            items = await catalog(session)
            self.assertEqual(calls, [])
            self.assertEqual([t["name"] for t in items if allowed(t)], ["example_portfolio"])
            mapping = fixture("mapping.json")
            mapping.update(fingerprint=items[0]["fingerprint"])
            result = await read_portfolio(session, items, mapping, 4000, DATE)
            self.assertEqual(calls, ["read"])
            self.assertEqual(result.stress()["base"], 10000000)
