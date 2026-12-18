"""Comparable snapshot valuations. No API calls, return estimates or trading rules."""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
import re

COLUMNS = ("symbol", "name", "kind", "market", "currency", "units", "price")
LIMIT = Decimal("1e15")


def number(value, field: str) -> Decimal:
    try:
        x = Decimal(str(value))
    except (ValueError, InvalidOperation):
        raise ValueError(f"{field} debe ser un número con punto decimal.") from None
    if not x.is_finite() or not 0 < x < LIMIT or x.as_tuple().exponent < -12:
        raise ValueError(f"{field} debe ser positivo, menor de 10^15 y con máximo 12 decimales.")
    return x


def text(raw: dict, key: str, limit: int) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f"Campo inválido o ausente: {key}.")
    return value.strip()


@dataclass(frozen=True)
class Position:
    symbol: str
    name: str
    kind: str
    market: str
    currency: str
    units: Decimal
    price: Decimal

    @classmethod
    def parse(cls, row: dict) -> Position:
        if set(row) != set(COLUMNS):
            raise ValueError("La fila no coincide con las siete columnas requeridas.")
        symbol = text(row, "symbol", 32).upper()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,31}", symbol):
            raise ValueError("Símbolo inválido.")
        kind = text(row, "kind", 12).lower()
        market = text(row, "market", 2).upper()
        currency = text(row, "currency", 3).upper()
        if kind not in {"equity", "fund", "cash"}:
            raise ValueError("kind debe ser equity, fund o cash.")
        if market not in {"CO", "US"} or currency not in {"COP", "USD"}:
            raise ValueError("Se admiten mercados CO y US, y monedas COP y USD.")
        price = number(row["price"], "price")
        if kind == "cash" and price != 1:
            raise ValueError("El efectivo se expresa en unidades de su moneda, con precio 1.")
        return cls(symbol, text(row, "name", 100), kind, market, currency,
                   number(row["units"], "units"), price)

    def value(self, fx: Decimal) -> Decimal:
        return self.units * self.price * (fx if self.currency == "USD" else 1)


@dataclass(frozen=True)
class Snapshot:
    positions: tuple[Position, ...]
    usd_cop: Decimal
    as_of: str

    @classmethod
    def parse(cls, rows, usd_cop, as_of: str) -> Snapshot:
        try:
            date = datetime.fromisoformat(as_of)
            if date.tzinfo is None:
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError("Falta fecha y hora ISO 8601 con zona, por ejemplo 2026-01-12T16:00:00-05:00.") from None
        positions, seen = [], set()
        for i, row in enumerate(rows, 1):
            if i > 2000:
                raise ValueError("Máximo de 2000 posiciones por corte.")
            try:
                p = Position.parse(row)
            except ValueError as exc:
                raise ValueError(f"Posición {i}. {exc}") from None
            key = p.market, p.symbol, p.currency
            if key in seen:
                raise ValueError(f"Posición {i} duplicada. Consolida los lotes antes de importar.")
            positions.append(p)
            seen.add(key)
        if not positions:
            raise ValueError("No hay posiciones para analizar.")
        data = cls(tuple(positions), number(usd_cop, "usd_cop"), date.isoformat())
        if data.stress()["base"] >= LIMIT:
            raise ValueError("El valor total supera el límite de este panel.")
        return data

    @classmethod
    def from_csv(cls, path: Path, usd_cop, as_of: str) -> Snapshot:
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = csv.DictReader(f, strict=True)
            if tuple(rows.fieldnames or []) != COLUMNS:
                raise ValueError("Se requiere esta cabecera exacta: " + ",".join(COLUMNS))
            return cls.parse(rows, usd_cop, as_of)

    def stress(self, co=0, us=0, fx=0) -> dict[str, Decimal]:
        """Shocks in percentage points. Attribute cross terms to FX, applied last."""
        with localcontext() as ctx:
            ctx.prec = 80
            rates = [Decimal(str(x)) for x in (co, us, fx)]
            if any(not x.is_finite() or abs(x) > 50 for x in rates):
                raise ValueError("Los escenarios admiten variaciones entre -50 y +50.")
            shocks = dict(zip(("CO", "US", "fx"), (x / 100 for x in rates)))
            totals = dict.fromkeys(("base", "CO", "US", "fx"), Decimal(0))
            for p in self.positions:
                before = p.value(self.usd_cop)
                totals["base"] += before
                market_change = before * shocks[p.market] if p.kind == "equity" else Decimal(0)
                totals[p.market] += market_change
                if p.currency == "USD":
                    totals["fx"] += (before + market_change) * shocks["fx"]
            totals["after"] = sum(totals.values())
            return totals

    def payload(self) -> dict:
        return dict(as_of=self.as_of, usd_cop=str(self.usd_cop),
                    positions=[asdict(p) for p in self.positions])
