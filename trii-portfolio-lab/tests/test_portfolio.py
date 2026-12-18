from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from trii_lab.portfolio import Snapshot
from trii_lab.report import render

ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-01-12T16:00:00-05:00"
ROW = dict(symbol="ABC", name="Sample", kind="equity", market="US",
           currency="USD", units="10", price="100")


def model(*rows):
    return Snapshot.parse(rows or [ROW], 4000, DATE)


class PortfolioTests(unittest.TestCase):
    def test_demo(self):
        snap = Snapshot.from_csv(ROOT / "examples/demo.csv", 4000, DATE)
        self.assertEqual(snap.stress(-10, -15, -10), dict(
            base=15200000, CO=-623000, US=-969000, fx=-585100, after=13022900))
        self.assertEqual(render(snap, "demo"), (ROOT / "DEMO.html").read_text(encoding="utf-8"))

    def test_fx_interaction(self):
        self.assertEqual(model().stress(us=10, fx=-8)["after"], 4048000)

    def test_cash_and_funds(self):
        for kind in ("cash", "fund"):
            row = dict(ROW, price=1, kind=kind)
            self.assertEqual(model(row).stress(us=30, fx=-10)["after"], 36000)

    def test_market_and_quote_are_independent(self):
        foreign = dict(ROW, currency="COP")
        self.assertEqual(model(foreign).stress(co=2, us=10, fx=40)["after"], 1100)

    def test_neutral(self):
        self.assertEqual(model().stress()["after"], model().stress()["base"])

    def test_precise(self):
        row = dict(ROW, price="0.1", units="0.2")
        self.assertEqual(model(row).stress(us=1)["after"], Decimal("80.8"))

    def test_invalid_numbers(self):
        for bad in (0, -1, "1,23", "nan", "Inf", "1e-13", "1e9999", "", None):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                model(dict(ROW, price=bad))

    def test_rejects_invalid_data(self):
        for change in (dict(kind="cash"), dict(currency="EUR"), dict(market="UK"),
                       dict(kind="option"), dict(symbol="=ABC"), dict(name=""),
                       dict(units="0"), dict(extra="x")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                model({**ROW, **change})
        with self.assertRaises(ValueError):
            model(ROW, ROW)
        with self.assertRaises(ValueError):
            Snapshot.parse([], 4000, DATE)
        with self.assertRaises(ValueError):
            model().stress(us=51)

    def test_date_and_exchange(self):
        for fx, date in [(0, DATE), ("nan", DATE), (4000,"2026-01-12"), (4000,"bad")]:
            with self.assertRaises(ValueError):
                Snapshot.parse([ROW], fx, date)

    def test_invalid_headers(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "bad.csv"
            file.write_text("ticker,price\nA,2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                Snapshot.from_csv(file, 1, DATE)

    def test_untrusted_names_are_data(self):
        marker = "</script><script>unexpected()</script>"
        html = render(model(dict(ROW, name=marker)), "csv")
        self.assertNotIn(marker, html)
        self.assertIn("connect-src 'none'", html)
        data = html.split('id="data">')[1].split('</script>')[0]
        self.assertEqual(json.loads(data)["positions"][0]["name"], marker)
