"""The official 10y routes must work across month boundaries without redating data."""
from datetime import date
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import direct_backups as db


def xml(*points):
    entries = "".join(
        f"<entry><m:properties><d:NEW_DATE>{day}T00:00:00</d:NEW_DATE>"
        f"<d:BC_10YEAR>{nominal}</d:BC_10YEAR><d:TC_10YEAR>{real}</d:TC_10YEAR>"
        "</m:properties></entry>" for day, nominal, real in points
    )
    return ('<feed xmlns="urn:atom" xmlns:m="urn:m" xmlns:d="urn:d">'
            + entries + '</feed>').encode()


FIRST = "2027-01-02T00:25:00+00:00"
SECOND = "2027-01-02T00:25:01+00:00"
DEC = xml(("2026-12-31", "4.25", "-0.05"), ("2026-12-30", "4.00", "0.01"))


class TreasuryRollover(unittest.TestCase):
    def test_january_empty_for_both_curves(self):
        for real, expected in ((False, 4.25), (True, -0.05)):
            for day in (1, 2, 3):
                with self.subTest(real=real, day=day), patch.object(
                    db, "fetch", side_effect=[(xml(), FIRST), (DEC, SECOND)]
                ) as fetch:
                    out = db.treasury(real, date(2027, 1, day))
                    self.assertEqual([c.args[0][-6:] for c in fetch.call_args_list], ["202701", "202612"])
                    self.assertEqual("daily_treasury_real_yield_curve" in out["source_url"], real)
                    self.assertEqual(out["observation_date"], "2026-12-31")
                    self.assertEqual(out["value"], expected)
                    self.assertEqual(out["unit"], "Percent")
                    self.assertEqual(out["retrieved_at"], SECOND)
                    self.assertEqual(out["sha256"], hashlib.sha256(DEC).hexdigest())
                    self.assertTrue(out["source_url"].endswith("=202612"))
                    self.assertTrue(out["requires_calendar_check"])
                    self.assertFalse(out["source_release_timestamp_verified"])
                    fallback = out["prior_month_fallback"]
                    self.assertEqual(fallback["reason"], "no_eligible_point")
                    self.assertEqual(fallback["retrieved_at"], FIRST)
                    self.assertEqual(fallback["sha256"], hashlib.sha256(xml()).hexdigest())

    def test_current_month_wins_without_second_request(self):
        rows = xml(("2027-01-06", "9.7", "9.9"), ("2027-01-05", "4.1", "0"),
                   ("2027-01-04", "4.0", "1"), ("bad", "n/a", "2"))
        for real, expected in ((False, 4.1), (True, 0.0)):
            with patch.object(db, "fetch", return_value=(rows, "2027-01-06T00:25:00Z")) as fetch:
                out = db.treasury(real, date(2027, 1, 5))
                fetch.assert_called_once()
                self.assertEqual(out["observation_date"], "2027-01-05")
                self.assertEqual(out["value"], expected)
                self.assertNotIn("prior_month_fallback", out)

    def test_wrong_month_future_or_nonfinite_are_not_promoted(self):
        bad = xml(("2026-12-31", "99", "99"), ("2027-01-04", "99", "99"),
                  ("2027-01-01", "NaN", "inf"))
        for real in (False, True):
            with patch.object(db, "fetch", side_effect=[(bad, FIRST), (DEC, SECOND)]):
                self.assertEqual(db.treasury(real, date(2027, 1, 1))["sha256"],
                                 hashlib.sha256(DEC).hexdigest())

    def test_leap_month_and_current_error_retained(self):
        raw = xml(("2024-02-29", "4", "1"))
        with patch.object(db, "fetch", side_effect=[TimeoutError("timeout"), (raw, "2024-03-01T22:00:00Z")]):
            out = db.treasury(True, date(2024, 3, 1))
            self.assertEqual(out["observation_date"], "2024-02-29")
            self.assertIn("TimeoutError", out["prior_month_fallback"]["reason"])
            self.assertTrue(out["source_url"].endswith("=202402"))

    def test_missing_is_not_zero_or_another_series(self):
        for first in (xml(), b"<error/>", b"broken", xml(("2027-01-01", "1", ""))):
            with patch.object(db, "fetch", side_effect=[(first, FIRST), (xml(), SECOND)]) as fetch:
                with self.assertRaisesRegex(ValueError, "202701.*202612"):
                    db.treasury(True, date(2027, 1, 1))
                self.assertEqual(fetch.call_count, 2)

    def test_conflicting_latest_point_is_not_chosen_by_magnitude(self):
        bad = xml(("2027-01-04", "4", "1"), ("2027-01-04", "5", "1"))
        with patch.object(db, "fetch", side_effect=[(bad, FIRST), (DEC, SECOND)]):
            result = db.treasury(False, date(2027, 1, 4))
            self.assertIn("conflicting", result["prior_month_fallback"]["reason"])
            self.assertEqual(result["observation_date"], "2026-12-31")

    def test_transport_failure_stays_visible_in_packet(self):
        def get(url):
            if "daily_treasury_real_yield_curve" in url:
                raise TimeoutError("unavailable")
            if "daily_treasury_yield_curve" in url:
                if url.endswith("202701"):
                    raise TimeoutError("timeout")
                return DEC, SECOND
            raise AssertionError(url)

        with patch.object(db, "fetch", side_effect=get), patch.object(db, "datetime") as clock, \
                patch.object(db, "cboe", return_value={}), patch.object(db, "rrp", return_value={}):
            clock.now.return_value.date.return_value = date(2027, 1, 1)
            out = db.collect()
            self.assertIn("TimeoutError", out["errors"]["DGS10"])
            self.assertIn("DFII10", out["errors"])
            self.assertNotIn("DFII10", out["observations"])
            self.assertEqual(out["observations"]["DGS10"]["observation_date"], "2026-12-31")


if __name__ == "__main__":
    unittest.main()
