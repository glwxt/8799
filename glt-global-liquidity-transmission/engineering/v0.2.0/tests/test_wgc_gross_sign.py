import sys
import unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fund_flows import parse_wgc_ocr

class WgcNegativeDemandTest(unittest.TestCase):
    def setUp(self):
        self.start = datetime.fromisoformat("2026-12-24T02:30:00+00:00")
        self.published = datetime.fromisoformat("2026-12-21T11:00:00+00:00")
        self.ocr = """Fund Flows
Total 500.9 535.9 4,268.4 4.2 0.1%
Global inflows / Positive Demand 2,292.4 23.2 0.5%
Global outflows / Negative Demand 1,756.6 18.9 0.4%
Week ending 18 December, 2026
"""
    def test_missing_minus_restored_only_by_label_and_reconciliation(self):
        for mark in ("", "-", "−", "~"):
            row=parse_wgc_ocr(self.ocr.replace("1,756.6",mark+"1,756.6"),self.start,self.published,16)
            self.assertEqual(row["value"],535.9)
            self.assertEqual(row["gross_inflow"],2292.4)
            self.assertEqual(row["gross_outflow"],1756.6)
            self.assertEqual(row["status"],"reported_estimate")
    def test_reject_wrong_total_or_explicit_positive(self):
        for bad in (self.ocr.replace("1,756.6","+1,756.6"),
                    self.ocr.replace("1,756.6","1,800.0"),
                    self.ocr.replace("Negative Demand","Other")):
            with self.assertRaises(ValueError):
                parse_wgc_ocr(bad,self.start,self.published,16)
