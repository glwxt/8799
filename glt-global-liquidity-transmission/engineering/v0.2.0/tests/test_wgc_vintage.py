"""Regression tests for WGC article vs PDF availability."""
import hashlib
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import fund_flows

ARTICLE = "2026-09-07T12:30:00+00:00"
FIRST = "2026-09-07T16:00:00+00:00"
NOW = "2026-09-08T05:00:00+00:00"
RAW = b"one PDF version"
OBS = {"indicator": "gold_flow", "observation_date": "2026-09-04", "published_at": ARTICLE}
VERSION = {"indicator": "gold_flow", "observation_date": "2026-09-04",
           "sha256": hashlib.sha256(RAW).hexdigest(), "pdf_first_verified_at": FIRST}


class WgcVintageTest(unittest.TestCase):
    def test_existing_vintage(self):
        result = fund_flows.wgc_vintage_metadata(OBS, RAW, datetime.fromisoformat(NOW), [VERSION])
        self.assertEqual(result["pdf_first_verified_at"], FIRST)
        self.assertEqual(result["article_published_at"], ARTICLE)
        self.assertIsNone(result["pdf_first_available_at"])

    def test_new_hash_and_invalid_times(self):
        for data, row in [
            (b"revised", VERSION),
            (RAW, dict(VERSION, pdf_first_verified_at="2026-09-07T16:00:00")),
            (RAW, dict(VERSION, pdf_first_verified_at="2030-01-01T00:00:00Z")),
            (RAW, dict(VERSION, pdf_first_verified_at="2026-09-07T11:00:00Z")),
            (RAW, dict(VERSION, pdf_first_verified_at=None)),
        ]:
            result = fund_flows.wgc_vintage_metadata(OBS, data, datetime.fromisoformat(NOW), [row])
            self.assertEqual(result["pdf_first_verified_at"], NOW)

    def test_sentence_case_title_and_ocr_minus(self):
        title = "Cover page\fWeekly ETF flows\nSource: World Gold Council\f"
        ocr = ("AUM Fund Flows Holdings\n"
               "Total 508.4 727.5 4,264.0 4.1\n"
               "Global inflows / Positive Demand 1,424.4 44.2\n"
               "Global outflows / Negative Demand ~697.0 10.0\n"
               "Week ending 11 December, 2026\n")
        def run_fixture(text, table):
            with TemporaryDirectory() as temp, patch.object(
                    fund_flows.subprocess, "run",
                    side_effect=[SimpleNamespace(stdout=text), None, SimpleNamespace(stdout=table)]):
                return fund_flows.gold_pdf_observation(
                    Path(temp) / "weekly.pdf", datetime.fromisoformat("2026-12-19T04:00:00+00:00"),
                    datetime.fromisoformat("2026-12-14T11:00:00+00:00"))
        got = run_fixture(title, ocr)
        self.assertEqual((got["observation_date"], got["source_page"], got["value"]),
                         ("2026-12-11", 2, 727.5))
        for bad in ("+697.0", "~697.9"):
            with self.assertRaisesRegex(ValueError, "reconciliation"):
                run_fixture(title, ocr.replace("~697.0", bad))
        with self.assertRaisesRegex(ValueError, "uniquely located"):
            run_fixture(title + "Weekly ETF Flows\f", ocr)

    def test_survives_an_outage_without_emitting_stale_observation(self):
        with TemporaryDirectory() as temp:
            dest = Path(temp) / "latest.json"
            dest.write_text(json.dumps({"wgc_recent_verified_versions": [VERSION]}), encoding="utf-8")
            args = ["fund_flows.py", "--output", str(dest), "--raw-dir", temp]
            with patch.object(sys, "argv", args), patch.object(fund_flows, "collect_asia", return_value=([], [], {})), patch.object(fund_flows, "download", side_effect=ValueError("outage")):
                fund_flows.main()
            miss = json.loads(dest.read_text(encoding="utf-8"))
            self.assertEqual(miss["wgc_recent_verified_versions"], [VERSION])
            self.assertEqual(miss["observations"], [])
            with patch.object(sys, "argv", args), patch.object(fund_flows, "collect_asia", return_value=([], [], {})), patch.object(fund_flows, "download", side_effect=ValueError("outage")), patch.object(fund_flows, "collect_wgc", return_value=("https://www.gold.org/sample.pdf", RAW, OBS)):
                fund_flows.main()
            recovered = json.loads(dest.read_text(encoding="utf-8"))
            self.assertEqual(recovered["observations"][0]["pdf_first_verified_at"], FIRST)
            self.assertFalse(recovered["eligible_for_official_score"])
