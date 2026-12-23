import unittest
from datetime import datetime, date, timezone
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pressure_evidence import parse_yahoo_etf, collect, etf_days, market_url
from packet_receipt import append_receipt

class RepairTest(unittest.TestCase):
    def test_exact_fallback_window_without_splicing(self):
        started = datetime(2026, 12, 23, 1, tzinfo=timezone.utc)
        days, prior, _ = etf_days("SPY", started)
        ds = [prior] + days
        times = [int(datetime(d.year,d.month,d.day,15,tzinfo=timezone.utc).timestamp()) for d in ds]
        record = {"meta": {"symbol":"SPY","currency":"USD","instrumentType":"ETF","exchangeTimezoneName":"America/New_York"},
                  "timestamp":times,"indicators":{"quote":[{"open":[10]*len(ds),"high":[12]*len(ds),"low":[9]*len(ds),"close":[11]*len(ds),"volume":[100]*len(ds)}]}}
        missing = {"data":{"tradesTable":{"rows":[]}}}
        with patch("pressure_evidence.get_json", side_effect=[missing, {"chart":{"result":[record]}}]):
            got = collect("SPY", started)
        self.assertEqual(got["status"],"complete")
        self.assertEqual(got["last_close"],11.0)
        self.assertIn("Yahoo", got["source_scope"])
        self.assertIn("primary_failure",got)
        record["events"]={"splits":{"test":{}}}
        with patch("pressure_evidence.get_json", side_effect=[missing, {"chart":{"result":[record]}}]):
            got=collect("SPY",started)
        self.assertEqual(got["status"],"missing")
        self.assertIn("split",got["fallback_failure"]["reason"])
    def test_receipt_is_bounded_and_chronological(self):
        sha="a"*40
        entry=append_receipt({},sha,"2026-12-22T12:26:09Z","2026-12-22T12:26:15Z","123")
        self.assertEqual(entry["receipts"][0]["packet_commit_sha"],sha)
        with self.assertRaises(ValueError):
            append_receipt({},sha,"2026-12-22T12:26:09Z","2026-12-22T12:26:00Z","123")
        self.assertEqual(len(append_receipt(entry,sha,"2026-12-22T12:26:09Z","2026-12-22T12:27:00Z","124")["receipts"]),1)

if __name__=="__main__":
    unittest.main()
