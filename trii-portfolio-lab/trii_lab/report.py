"""Render a self-contained local report, with no network access."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .portfolio import Snapshot

UI = Path(__file__).with_name("ui")


def render(snapshot: Snapshot, source: str) -> str:
    if source not in {"demo", "csv", "mcp", "fixture"}:
        raise ValueError("Origen inválido.")
    data = json.dumps(dict(**snapshot.payload(), source=source), default=str, ensure_ascii=True)
    data = data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    html = (UI / "template.html").read_text(encoding="utf-8")
    for name in ("style.css", "engine.js", "app.js"):
        html = html.replace("@@" + name + "@@", (UI / name).read_text(encoding="utf-8"))
    return html.replace("@@DATA@@", data)


def private_file(name: str, content: str) -> Path:
    """Only explicit destinations under private/. Never update the demo here."""
    folder = Path("private")
    if folder.is_symlink() or name not in {"report.html", "catalog.json", "fixture.html"}:
        raise ValueError("Destino privado no válido.")
    folder.mkdir(mode=0o700, exist_ok=True)
    target = folder / name
    with NamedTemporaryFile(dir=folder, delete=False, mode="w", encoding="utf-8") as f:
        temp = Path(f.name)
        f.write(content)
    try:
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return target
