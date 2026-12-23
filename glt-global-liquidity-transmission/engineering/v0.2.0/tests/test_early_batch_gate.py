import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from early_batch_gate import assess, FRED


class GateTests(unittest.TestCase):
    sha = "a" * 40
    cutoff = "2026-11-30T08:22:00+08:00"
    readback = "2026-11-30T07:11:00+08:00"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

        def record(minute, key):
            return {"observation_date": "2026-11-27", "value": 0,
                    key: f"2026-11-29T23:10:{minute:02d}+00:00"}

        self.fred = {"schema": "glt-fred-evidence-summary-v1", "data_retrieved_at_utc": "2026-11-29T23:10:00+00:00",
                     "generated_at_utc": "2026-11-29T23:10:06+00:00", "local_calendar_date": "2026-11-30",
                     "eligible_for_official_glt_score": False, "collection_status": "OK",
                     "success_count": 10, "expected_series": 10, "failure_count": 0, "errors": {},
                     "series": {s: dict(record(2, "retrieved_at_utc"), value_current_vintage=0) for s in FRED}}
        self.official = {"started_at": "2026-11-29T23:10:08+00:00", "eligible_for_official_score": False,
                         "errors": {}, "observations": {s: record(10, "retrieved_at")
                                                         for s in ("TGA", "TWSE_FOREIGN_NET")}}
        self.flows = {"schema": "glt-l4-scheduled-evidence-v1", "started_at": "2026-11-29T23:10:12+00:00",
                      "eligible_for_official_score": False, "errors": {}, "observations": [
                          dict(record(20, "retrieved_at"), indicator=s, status="reported")
                          for s in ("btc_flow", "asia_equity_flow", "gold_flow", "us_equity_flow", "bond_flow")]}
        self.flows["observations"][1]["market"] = "Japan"
        self.flows["observations"].extend(dict(record(20, "retrieved_at"), indicator="asia_equity_flow", status="reported", market=m) for m in ("Hong Kong","South Korea","Mainland China"))

    def run_gate(self, *, readback=None, omit=None):
        for name, doc in (("fred_latest", self.fred), ("official_latest", self.official),
                          ("l4_scheduled_latest", self.flows)):
            if name != omit:
                (self.dir / (name + ".json")).write_text(json.dumps(doc))
        return assess(self.dir, self.sha, readback or self.readback, self.cutoff)

    def test_complete(self):
        result = self.run_gate()
        self.assertEqual(result["timing_gate"], "TIMELY_BUNDLE")
        self.assertEqual(result["source_health"], "NO_RECORDED_GAPS")
        self.assertFalse(result["eligible_for_official_score"])
        self.assertFalse(result["proves_scheduled_trigger"])

    def test_known_ici_error_is_visible_but_timing_can_pass(self):
        self.flows["observations"] = self.flows["observations"][:3]
        self.flows["errors"] = {"ici": "403"}
        result = self.run_gate()
        self.assertEqual(result["timing_gate"], "TIMELY_BUNDLE")
        self.assertEqual(result["source_health"], "DEGRADED")
        self.assertIn("L4 source error: ici", result["source_warnings"])

    def test_missing_asian_market_is_visible(self):
        self.flows["observations"] = [r for r in self.flows["observations"] if r.get("market") != "Hong Kong"]
        result = self.run_gate()
        self.assertEqual(result["source_health"], "DEGRADED")
        self.assertIn("L4 missing Asian market: Hong Kong", result["source_warnings"])

    def test_ten_count_is_not_enough(self):
        del self.fred["series"]["VIXCLS"]
        self.assertEqual(self.run_gate()["timing_gate"], "UNPROVEN")

    def test_missing_other_feed(self):
        self.assertEqual(self.run_gate(omit="l4_scheduled_latest")["timing_gate"], "UNPROVEN")

    def test_new_fred_old_official(self):
        self.official["started_at"] = "2026-11-28T23:10:08+00:00"
        self.assertEqual(self.run_gate()["timing_gate"], "UNPROVEN")

    def test_late_readback_cannot_prove_visibility(self):
        result = self.run_gate(readback="2026-11-30T08:23:00+08:00")
        self.assertEqual(result["timing_gate"], "UNPROVEN")

    def test_complete_first_file_does_not_make_late_l4_timely(self):
        self.flows["started_at"] = "2026-11-30T00:23:00+00:00"
        self.assertEqual(self.run_gate()["timing_gate"], "UNPROVEN")

    def test_partial_is_not_a_reported_zero(self):
        self.flows["observations"][0].update(status="partial", value=None)
        result = self.run_gate()
        self.assertEqual(result["timing_gate"], "TIMELY_BUNDLE")
        self.assertIn("L4 partial: btc_flow", result["source_warnings"])

    def test_readback_cannot_precede_final_artifact(self):
        self.assertEqual(self.run_gate(readback="2026-11-30T07:10:19+08:00")["timing_gate"], "UNPROVEN")

    def test_naive_cutoff_rejected(self):
        with self.assertRaisesRegex(ValueError, "offset"):
            assess(self.dir, self.sha, self.readback, "2026-11-30T08:22:00")

    def test_nan_rejected(self):
        self.official["observations"]["TGA"]["value"] = float("nan")
        self.assertEqual(self.run_gate()["timing_gate"], "UNPROVEN")

    def test_duplicate_flow_rejected(self):
        self.flows["observations"].append(self.flows["observations"][0])
        self.assertEqual(self.run_gate()["timing_gate"], "UNPROVEN")


if __name__ == "__main__":
    unittest.main()
