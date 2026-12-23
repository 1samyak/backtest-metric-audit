import unittest
from decimal import Decimal
from tool import analyze


class Tests(unittest.TestCase):
    def p(self):
        return {"initial_equity":100,"periods_per_year":2,"periods":[{"timestamp":"2026-01-01T00:00:00Z","equity":110,"reported_return":"0.1"},{"timestamp":"2026-06-01T00:00:00Z","equity":99,"reported_return":"-0.1"}]}
    def test_total(self):self.assertEqual(analyze(self.p())["metrics"]["total_return"],Decimal("-.01"))
    def test_dd(self):self.assertEqual(analyze(self.p())["metrics"]["max_drawdown"],Decimal(".1"))
    def test_annualized(self):self.assertEqual(analyze(self.p())["metrics"]["annualized_geometric_return"],Decimal("-.01"))
    def test_flow(self):
        p=self.p();p["periods"]=[{"timestamp":"2026-01-01T00:00:00Z","equity":130,"end_flow":20}]
        self.assertEqual(analyze(p)["metrics"]["total_return"],Decimal(".1"))
    def test_mismatch(self):
        p=self.p();p["periods"][0]["reported_return"]="0.11"
        self.assertEqual(analyze(p)["period_return_mismatches"],1)
    def test_claim(self):
        p=self.p();p["claimed_metrics"]={"max_drawdown":"0.2"}
        self.assertEqual(analyze(p)["claims"]["max_drawdown"]["status"],"MISMATCH")
    def test_one(self):
        p=self.p();p["periods"].pop()
        self.assertIsNone(analyze(p)["metrics"]["annualized_volatility"])
    def test_timestamp(self):
        p=self.p();p["periods"].reverse()
        with self.assertRaises(ValueError):analyze(p)
