import sys
import unittest
from datetime import datetime, date, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pressure_evidence as p


class PressureEvidenceTest(unittest.TestCase):
    def test_thanksgiving_and_early_close(self):
        self.assertIsNone(p.session_close(date(2026,11,26)))
        self.assertEqual(p.session_close(date(2026,11,27)).hour, 13)
        before = datetime.fromisoformat("2026-11-27T18:29:00+00:00")
        after = datetime.fromisoformat("2026-11-27T18:30:00+00:00")
        self.assertEqual(p.etf_days("SPY", before)[0][-1], date(2026,11,25))
        self.assertEqual(p.etf_days("SPY", after)[0][-1], date(2026,11,27))

    def test_calendar_window_and_weekend(self):
        days, prior, start = p.etf_days("TLT", datetime.fromisoformat("2026-12-21T00:59:00+00:00"))
        self.assertEqual(start, date(2026,12,11))
        self.assertEqual(days[-1], date(2026,12,18))
        self.assertEqual(len(days), 6)
        self.assertEqual(prior, date(2026,12,10))

    def test_net_and_second_proxy(self):
        prior, a, b = map(date.fromisoformat, ("2026-12-15","2026-12-16","2026-12-17"))
        chosen = {prior: p.bar(5,6,4,5,1), a:p.bar(5,6,4,6,10), b:p.bar(5,6,4,4,10)}
        btc = p.pressure("BTC",[a,b],prior,chosen)
        etf = p.pressure("SPY",[a,b],prior,chosen)
        self.assertEqual((btc["net_pressure_usd"],btc["second_proxy_usd"]),(0,0))
        self.assertEqual((etf["buy_pressure_usd"],etf["sell_pressure_usd"],etf["net_pressure_usd"], etf["second_proxy_usd"]),(60,40,20,20))
        self.assertIsNone(p.pressure("BTC",[a,b],date(2026,12,13),chosen)["second_proxy_usd"])
        self.assertEqual(p.pressure("BTC",[a,date(2026,12,18)],prior,chosen)["status"],"missing")

    def test_reject_missing_or_invalid_volume(self):
        d = date(2026,12,18)
        stamp=int(datetime.fromisoformat("2026-12-18T00:00:00Z").timestamp())*1000
        row=[stamp,"5","6","4","5","10",stamp+86399999,"50",1]
        self.assertFalse(p.parse_rows("BTC",[row[:7]+[None,1]],{d}))
        self.assertFalse(p.parse_rows("BTC",[row[:7]+["0",1]],{d}))
        self.assertEqual(p.parse_rows("BTC",[row],{d})[d][4],Decimal("50"))
        with self.assertRaises(ValueError):
            p.parse_rows("BTC",[row[:6]+[stamp+100,"50",1]],{d})
        with self.assertRaises(ValueError):
            p.parse_rows("BTC",[row,row],{d})

    def test_utc_window_is_previous_day_at_0737(self):
        now = datetime.fromisoformat("2026-12-21T23:37:00Z")
        with patch.object(p,"get_json",return_value=[]):
            out = p.collect("BTC", now)
        self.assertEqual(out["window_end"],"2026-12-20")
        self.assertEqual(len(out["missing_dates"]), 3)

    def test_missing_calendar_fails_closed(self):
        now = datetime(2028,1,10,20,tzinfo=timezone.utc)
        with patch.object(p,"get_json") as dl:
            self.assertIn("calendar", p.collect("UUP",now)["reason"])
            dl.assert_not_called()

    def test_flat_valid_range_is_zero_not_missing(self):
        day=date(2026,12,18)
        out=p.pressure("USO",[day],date(2026,12,17),{day:p.bar(5,5,5,5,2)})
        self.assertEqual(out["net_pressure_usd"],0)
        self.assertEqual(out["flat_range_dates"],["2026-12-18"])

    def test_dxy_does_not_regress_or_replace_with_missing(self):
        now=datetime.fromisoformat("2026-12-23T17:15:00+00:00")
        good={"indicator":"dxy","symbol":"DX-Y.NYB","status":"reported","unit":"index points",
              "source_url":"https://query1.finance.yahoo.com/v8/finance/chart/DX-Y.NYB",
              "observation_date":"2026-12-22","value":106.169,"retrieved_at":"2026-12-23T02:40:42+00:00"}
        old=dict(good,observation_date="2026-12-21",value=106.16,retrieved_at="2026-12-23T17:13:16+00:00")
        result=p.select_dxy(old,[good],now)
        self.assertEqual(result["observation_date"],"2026-12-22")
        self.assertEqual(result["retrieved_at"],good["retrieved_at"])
        self.assertEqual(result["selection_status"],"carried_forward")
        self.assertEqual(p.select_dxy({"status":"missing"},[good],now)["value"],106.169)
        self.assertEqual(p.select_dxy(good,[old],now)["selection_status"],"newly_retrieved")

    def test_dxy_rejects_future_wrong_symbol_zero_and_naive_time(self):
        now=datetime.fromisoformat("2026-12-23T17:15:00+00:00")
        good={"indicator":"dxy","symbol":"DX-Y.NYB","status":"reported","unit":"index points",
              "source_url":"https://query1.finance.yahoo.com/v8/finance/chart/DX-Y.NYB",
              "observation_date":"2026-12-22","value":106.169,"retrieved_at":"2026-12-23T02:40:42+00:00"}
        for bad in (dict(good,observation_date="2026-12-23"),dict(good,symbol="UUP"),
                    dict(good,value=0),dict(good,retrieved_at="2026-12-23T17:16:00+00:00"),
                    dict(good,retrieved_at="2026-12-23T02:40:42")):
            self.assertEqual(p.select_dxy(bad,[good],now)["value"],good["value"])
            self.assertEqual(p.select_dxy(bad,[],now)["selection_status"],"missing")
