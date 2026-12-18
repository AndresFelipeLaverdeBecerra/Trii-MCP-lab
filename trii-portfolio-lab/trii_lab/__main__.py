"""CLI for the portable dashboard and the optional MCP bridge."""
import argparse
import asyncio
import csv
import json
from pathlib import Path
import sys

from .bridge import BridgeError, normalize, validate_mapping
from .portfolio import Snapshot
from .report import private_file, render

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def parser():
    cli = argparse.ArgumentParser(prog="python -m trii_lab", description="Portfolio Lab · COP / USD")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="Regenerar DEMO.html con la cartera de ejemplo.")
    commands.add_parser("fixture", help="Probar el adaptador con un emisor simulado.")
    for name, help_text in [
        ("report", "Crear un informe local desde un CSV."),
        ("stress", "Calcular un escenario en COP desde un CSV."),
        ("inspect", "Descubrir el catálogo MCP mediante OAuth."),
        ("sync", "Intentar una lectura de cartera con un mapa previamente revisado."),
    ]:
        cmd = commands.add_parser(name, help=help_text)
        if name in ("report", "stress"):
            cmd.add_argument("csv", type=Path)
        if name != "inspect":
            cmd.add_argument("--usd-cop", required=True, help="Pesos por un dólar al corte.")
            cmd.add_argument("--as-of", required=True, help="Fecha ISO 8601 con hora y zona.")
        if name == "stress":
            for key in ("co", "us", "fx"):
                cmd.add_argument("--"+key, type=int, default=0, choices=range(-50, 51), metavar="PCT")
        if name == "sync":
            cmd.add_argument("--reviewed", action="store_true", required=True,
                             help="Confirmo que revisé el mapa local y que no permite operar.")
    return cli


def run(a):
    demo_date = "2026-01-12T16:00:00-05:00"
    if a.command == "demo":
        snapshot = Snapshot.from_csv(EXAMPLES / "demo.csv", 4000, demo_date)
        target = ROOT / "DEMO.html"
        target.write_text(render(snapshot, "demo"), encoding="utf-8", newline="\n")
        print("Demo generada con examples/demo.csv. Nunca pongas datos privados en examples/.")
        return
    if a.command == "fixture":
        snap = normalize(read_json(EXAMPLES / "response.json"),
                         read_json(EXAMPLES / "mapping.json"), 4000, demo_date)
        print(private_file("fixture.html", render(snap, "fixture")))
        return
    if a.command in {"inspect", "sync"}:
        from .remote import ENDPOINT, fetch
        mapping = None
        if a.command == "sync":
            mapping = read_json(Path("private/mapping.json"))
            validate_mapping(mapping)
        print("Servidor:", ENDPOINT, flush=True)
        print("Autoriza únicamente lectura en trii. Si no puedes desmarcar órdenes, cancela.", flush=True)
        if a.command == "inspect":
            tools = asyncio.run(fetch())
            target = private_file("catalog.json", json.dumps(tools, ensure_ascii=True, indent=2))
            print(f"{len(tools)} definiciones en {target}. No se invocaron herramientas de cuenta.")
            return
        snapshot = asyncio.run(fetch(mapping, a.usd_cop, a.as_of))
        source = "mcp"
    else:
        snapshot = Snapshot.from_csv(a.csv, a.usd_cop, a.as_of)
        if a.command == "stress":
            totals = snapshot.stress(a.co, a.us, a.fx)
            print(json.dumps({k: format(v, "f") for k, v in totals.items()}))
            return
        source = "csv"
    print(private_file("report.html", render(snapshot, source)))
    print("Archivo privado. Contrasta la fecha, el efectivo y las posiciones con el extracto.")


def main():
    try:
        run(parser().parse_args())
    except (OSError, ValueError, csv.Error, BridgeError) as exc:
        reason = "Revisa los archivos y permisos locales." if isinstance(exc, (OSError, UnicodeError)) else str(exc)
        print("Error:", reason, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Operación cancelada.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
