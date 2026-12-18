"""One explicit, schema-pinned, no-argument portfolio read. No general MCP proxy."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from .portfolio import COLUMNS, Snapshot


class BridgeError(Exception):
    """Human-readable errors that never include remote content or account details."""


def describe(tool) -> dict:
    definition = tool.model_dump(mode="json", by_alias=True, exclude_none=True)
    definition = {k: v for k, v in definition.items()
                  if k in {"name", "title", "description", "inputSchema", "outputSchema", "annotations"}}
    canonical = json.dumps(definition, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    definition["fingerprint"] = hashlib.sha256(canonical.encode()).hexdigest()
    return definition


async def catalog(session) -> list[dict]:
    tools, names, cursors = [], set(), set()
    cursor = None
    for _ in range(50):
        result = await session.list_tools(cursor=cursor)
        for tool in result.tools:
            if tool.name in names:
                raise BridgeError("Catálogo ambiguo. Se repite un nombre de herramienta.")
            names.add(tool.name)
            tools.append(describe(tool))
        cursor = result.nextCursor
        if cursor is None:
            return sorted(tools, key=lambda entry: entry["name"])
        if not cursor or cursor in cursors:
            raise BridgeError("Paginación del catálogo inconsistente.")
        cursors.add(cursor)
    raise BridgeError("Se excedieron 50 páginas de herramientas.")


def validate_mapping(mapping: dict) -> None:
    if not isinstance(mapping, dict) or set(mapping) != {"tool", "fingerprint", "rows", "fields"}:
        raise BridgeError("El mapa requiere tool, fingerprint, rows y fields.")
    if not all(isinstance(mapping[k], str) and mapping[k] for k in ("tool", "fingerprint")):
        raise BridgeError("Nombre de herramienta o huella inválidos.")
    fields = mapping["fields"]
    if not isinstance(fields, dict) or set(fields) != set(COLUMNS):
        raise BridgeError("El mapa debe cubrir las siete columnas del contrato.")
    paths = [mapping["rows"], *fields.values()]
    if not all(isinstance(x, str) and re.fullmatch(r"[\w-]+(?:\.[\w-]+)*", x) for x in paths):
        raise BridgeError("Usa rutas de claves separadas por puntos.")


def allowed(tool: dict) -> bool:
    hints = tool.get("annotations", {})
    schema = tool.get("inputSchema", {})
    name = unicodedata.normalize("NFKD", tool["name"]).encode("ascii", "ignore").decode().lower()
    return (
        hints.get("readOnlyHint") is True and hints.get("destructiveHint") is not True
        and schema.get("type") == "object" and not schema.get("required")
        and re.search(r"portfolio|portafolio|holdings|positions|posiciones|cartera", name) is not None
        and not re.search(r"sell|buy|order|orden|trade|compr|vend|venta|cancel|withdraw|retir|"
                          r"transfer|deposit|update|delete|create|execute|submit|place|send|write", name)
    )


def read_path(obj, path):
    for key in path.split("."):
        if not isinstance(obj, dict) or key not in obj:
            raise BridgeError("Falta una ruta del mapa. Comprueba el esquema y la cobertura.")
        obj = obj[key]
    return obj


def normalize(content, mapping, fx, date) -> Snapshot:
    validate_mapping(mapping)
    if not isinstance(content, dict):
        raise BridgeError("Se requiere una respuesta structuredContent con objeto JSON.")
    items = content
    for step in mapping["rows"].split("."):
        if isinstance(items, dict):
            pages = [items, items.get("pagination"), items.get("pageInfo")]
            for meta in pages:
                if isinstance(meta, dict) and any(meta.get(key) for key in (
                    "nextCursor", "next_cursor", "nextPage", "hasMore", "has_more", "hasNextPage"
                )):
                    raise BridgeError("Respuesta paginada. No se genera un informe parcial.")
        items = read_path(items, step)
    if not isinstance(items, list):
        raise BridgeError("La ruta rows debe apuntar a una lista de posiciones.")
    rows = ({col: read_path(item, key) for col, key in mapping["fields"].items()}
            for item in items)
    return Snapshot.parse(rows, fx, date)


async def read_portfolio(session, tools, mapping, fx, date) -> Snapshot:
    validate_mapping(mapping)
    matches = [tool for tool in tools if tool["name"] == mapping["tool"]]
    if len(matches) != 1 or not allowed(matches[0]):
        raise BridgeError("Lectura bloqueada. Revisa nombre, parámetros y marcas de solo lectura.")
    if mapping["fingerprint"] != matches[0]["fingerprint"]:
        raise BridgeError("Cambió la definición de la herramienta. Inspecciona y revisa el mapa.")
    response = await session.call_tool(matches[0]["name"], arguments={})
    if response.isError:
        raise BridgeError("El servidor informó un error. No se guardó la respuesta.")
    return normalize(response.structuredContent, mapping, fx, date)
