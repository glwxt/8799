import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from report_packet import build

class ReportPacketTest(unittest.TestCase):
    def test_retains_values_and_partial_without_scoring(self):
        with tempfile.TemporaryDirectory() as dest:
            p = Path(dest)
            sources = {
                "fred_latest.json": {"series": {"WRESBAL": {"value_current_vintage": 10, "observation_date": "2026-12-16", "unit": "Millions of USD"}}, "collection_status": "OK"},
                "official_latest.json": {"observations": {"TWSE_FOREIGN_NET": {"value": 0, "unit": "TWD"}}},
                "l4_scheduled_latest.json": {"observations": [{"indicator": "btc_flow", "value": None, "reported_funds": 10, "expected_funds": 12, "reported_subtotal": -114.6}]},
                "pressure_latest.json": {"schema": "glt-v2.2-pressure-v1", "is_actual_fund_flow": False, "observations": [{"asset": "BTC", "window_end": "2026-12-20", "status": "complete", "historical_percentile": None}]},
            }
            for name, data in sources.items():
                (p / name).write_text(json.dumps(data), encoding="utf-8")
            packet = build(p, "2026-12-21T12:26:17+00:00")
            self.assertEqual(packet["data"]["fred"]["series"]["WRESBAL"]["value_current_vintage"], 10)
            self.assertEqual(packet["data"]["official"]["observations"]["TWSE_FOREIGN_NET"]["value"], 0)
            self.assertIsNone(packet["data"]["flows"]["observations"][0]["value"])
            self.assertEqual(packet["data"]["flows"]["observations"][0]["reported_subtotal"], -114.6)
            self.assertFalse(packet["data"]["pressure"]["is_actual_fund_flow"])
            self.assertIsNone(packet["data"]["pressure"]["observations"][0]["historical_percentile"])
            self.assertEqual(packet["source_files"]["fred"]["sha256"], hashlib.sha256((p / "fred_latest.json").read_bytes()).hexdigest())
            (p / "pressure_latest.json").unlink()
            degraded = build(p)
            self.assertIn("pressure", degraded["errors"])
            self.assertNotIn("pressure", degraded["data"])
            self.assertIn("fred", degraded["data"])

if __name__ == "__main__":
    unittest.main()
