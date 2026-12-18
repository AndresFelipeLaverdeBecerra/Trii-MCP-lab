"""Optional SDK adapter. Credentials are held in memory only."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import logging
import secrets
from urllib.parse import parse_qs, urlsplit
import webbrowser

from .bridge import BridgeError, catalog, read_portfolio

ENDPOINT = "https://mcp.trii.ws/mcp"


class MemoryStore:
    def __init__(self):
        self.tokens = None
        self.client = None

    async def get_tokens(self):
        return self.tokens

    async def set_tokens(self, tokens):
        self.tokens = tokens

    async def get_client_info(self):
        return self.client

    async def set_client_info(self, client_info):
        self.client = client_info


class Loopback:
    """Listen on IPv4 loopback just during a single OAuth authorization."""
    def __init__(self):
        self.state = ""
        self.result = asyncio.get_running_loop().create_future()

    async def __aenter__(self):
        self.server = await asyncio.start_server(self.receive, "127.0.0.1", 0, limit=16384)
        self.host = "127.0.0.1:" + str(self.server.sockets[0].getsockname()[1])
        self.url = "http://" + self.host + "/callback"
        return self

    async def __aexit__(self, *_):
        self.server.close()
        await self.server.wait_closed()

    async def redirect(self, url):
        target = urlsplit(url)
        if target.scheme != "https" or not target.hostname:
            raise BridgeError("Se rechazó un inicio de sesión sin HTTPS.")
        self.state = parse_qs(target.query)["state"][0]
        if not await asyncio.to_thread(webbrowser.open, url):
            raise BridgeError("No se pudo abrir el navegador predeterminado.")

    async def callback(self):
        code, state = await asyncio.wait_for(self.result, 180)
        if not code:
            raise BridgeError("No se recibió autorización.")
        return code, state

    async def receive(self, reader, writer):
        status, body = "400 Bad Request", "Solicitud no valida."
        try:
            raw = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 5)
            start, *headers = raw.decode("ascii").split("\r\n")
            method, path, _ = start.split(" ")
            target = urlsplit(path)
            q = parse_qs(target.query, max_num_fields=20)
            state = q.get("state", [""])[0]
            valid_host = any(h.lower() == "host: " + self.host for h in headers)
            if (method == "GET" and target.path == "/callback" and valid_host
                    and self.state and secrets.compare_digest(state, self.state)
                    and not self.result.done()):
                code = "" if "error" in q else q.get("code", [""])[0]
                self.result.set_result((code, state))
                status, body = "200 OK", "Regresa a Portfolio Lab y revisa tu terminal."
        except (ValueError, TypeError, OSError, asyncio.IncompleteReadError,
                asyncio.LimitOverrunError, TimeoutError):
            pass
        finally:
            writer.write((f"HTTP/1.1 {status}\r\nContent-Type: text/plain; charset=utf-8\r\n"
                          "Cache-Control: no-store\r\nReferrer-Policy: no-referrer\r\n"
                          "Connection: close\r\n\r\n" + body).encode())
            writer.close()


@asynccontextmanager
async def connect():
    import httpx
    from mcp import ClientSession
    from mcp.client.auth import OAuthClientProvider
    from mcp.client.streamable_http import streamable_http_client
    from mcp.shared.auth import OAuthClientMetadata

    async with Loopback() as local:
        auth = OAuthClientProvider(
            server_url=ENDPOINT, storage=MemoryStore(),
            client_metadata=OAuthClientMetadata(
                client_name="Portfolio Lab (local)", redirect_uris=[local.url],
                grant_types=["authorization_code"], response_types=["code"],
                token_endpoint_auth_method="none",
            ),
            redirect_handler=local.redirect, callback_handler=local.callback,
        )
        async with httpx.AsyncClient(auth=auth, follow_redirects=False,
                                     timeout=httpx.Timeout(220, connect=15)) as http:
            async with streamable_http_client(ENDPOINT, http_client=http) as (rx, tx, _):
                async with ClientSession(rx, tx) as session:
                    await session.initialize()
                    yield session


async def fetch(mapping=None, fx=None, date=None):
    # Keep SDK diagnostics, callback URLs and remote response bodies out of logs.
    previous = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        async with asyncio.timeout(300):
            async with connect() as session:
                tools = await catalog(session)
                if mapping is None:
                    return tools
                return await read_portfolio(session, tools, mapping, fx, date)
    except ImportError:
        raise BridgeError("Instala primero requirements-mcp.txt en tu entorno virtual.") from None
    except Exception as error:
        # anyio wraps failures raised inside its task groups.
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        if isinstance(error, BridgeError):
            raise BridgeError(str(error)) from None
        if isinstance(error, TimeoutError):
            raise BridgeError("Tiempo de conexión agotado. Vuelve a iniciar sesión.") from None
        raise BridgeError(f"Conexión MCP interrumpida ({type(error).__name__}). "
                          "Consulta docs/MCP.md. No se imprime la respuesta privada.") from None
    finally:
        logging.disable(previous)
