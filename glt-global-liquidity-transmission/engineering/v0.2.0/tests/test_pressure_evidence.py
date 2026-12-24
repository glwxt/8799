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


class HistoricalFallbackTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime.fromisoformat("2026-12-24T02:00:00+00:00")
        self.days = set(map(date.fromisoformat, ("2026-12-21","2026-12-22","2026-12-23")))
        self.rows = [(d, "10", "11", "9", "10.2", "1,000") for d in sorted(self.days)]

    def page(self, source="ChartExchange", rows=None, marker=None, event=""):
        rows = self.rows if rows is None else rows
        if source == "ChartExchange":
            head = '<h2>UUP Historical Prices</h2><span>NYSE ETF</span><p>USD</p>'
            marker = "At Close Dec 23, 2026 3:59:59 PM EST" if marker is None else marker
            headers = ("Date ( EST )", "Open","High","Low","Close","Change","Volume","Change Since","Events")
            values = [(str(d),o,h,l,c,"0.2%",v,"0%",event) for d,o,h,l,c,v in rows]
        else:
            head = '<h1>UUP Stock Price History</h1><span>NYSEARCA: UUP · Real-Time Price · USD</span><p>S&P Global Market Intelligence</p>'
            marker = "Dec 23, 2026, 4:00 PM EST - Market closed" if marker is None else marker
            headers = ("Date","Open","High","Low","Close","Adj. Close","Change","Volume")
            values = [(d.strftime("%b %d, %Y"),o,h,l,c,"9.5","0.2%",v) for d,o,h,l,c,v in rows]
        return head+"<p>"+marker+"</p><table><tr>"+"".join(f"<th>{h}</th>" for h in headers)+"</tr>"+"".join("<tr>"+"".join(f"<td>{v}</td>" for v in row)+"</tr>" for row in values)+"</table>"

    def test_complete_chart_and_stockanalysis(self):
        for source in p.HTML_SOURCES:
            rows = p.parse_html_etf("UUP",source,self.page(source),self.days,self.now)
            self.assertEqual(rows[max(self.days)][3], Decimal("10.2"))
            self.assertEqual(rows[max(self.days)][4], Decimal("1000"))
            self.assertEqual(len(p.check_html_overlap(rows,[rows],self.days)),2)

    def test_no_intraday_or_stale_duplicate_or_missing(self):
        for bad in (self.page(marker="Market Open Dec 23, 2026 2:00 PM EST"),
                    self.page(marker="At Close Dec 22, 2026 3:59:59 PM EST"),
                    self.page(rows=self.rows[:-1]), self.page(rows=self.rows+[self.rows[-1]]),
                    self.page(event="Split 2:1"), self.page().replace("NYSE ETF","NASDAQ stock"),
                    self.page().replace("Date ( EST )","Date ( UTC )")):
            with self.assertRaises(ValueError):
                p.parse_html_etf("UUP","ChartExchange",bad,self.days,self.now)
        with self.assertRaises(ValueError):
            p.parse_html_etf("UUP","StockAnalysis",self.page("StockAnalysis",marker="Dec 23, 2026, 1:00 PM EST - Market open"),self.days,self.now)
        with self.assertRaises(ValueError):
            p.parse_html_etf("UUP","ChartExchange",self.page(),self.days,datetime.fromisoformat("2026-12-23T20:00:00+00:00"))

    def test_fractional_volume_and_split_adjusted_overlap_rejected(self):
        bad = self.rows[:-1] + [(*self.rows[-1][:-1],"0.5")]
        with self.assertRaises(ValueError):
            p.parse_html_etf("UUP","ChartExchange",self.page(rows=bad),self.days,self.now)
        rows = p.parse_html_etf("UUP","StockAnalysis",self.page("StockAnalysis"),self.days,self.now)
        badrefs={day:p.bar(20,22,18,20.4,500) for day in self.days}
        with self.assertRaises(ValueError):
            p.check_html_overlap(rows,[badrefs],self.days)
        with self.assertRaises(ValueError):
            p.check_html_overlap(rows,[{max(self.days):rows[max(self.days)]}],self.days)

    def test_whole_window_fallback_not_spliced(self):
        days, prior, _ = p.etf_days("UUP",self.now)
        required=set(days+[prior])
        self.rows=[(d,"10","11","9","10.2","1000") for d in sorted(required)]
        previous = {"data":{"tradesTable":{"rows":[{"date":d.strftime("%m/%d/%Y"),"open":o,"high":h,"low":l,"close":c,"volume":v} for d,o,h,l,c,v in self.rows[:-1]]}}}
        with patch.object(p,"get_json",side_effect=[previous,ValueError("lagged")]), patch.object(p,"get_html",return_value=(self.page(),"digest")):
            out=p.collect("UUP",self.now)
        self.assertEqual(out["status"],"complete")
        self.assertEqual(out["window_end"],"2026-12-23")
        self.assertIn("ChartExchange",out["source_scope"])
        self.assertEqual(len(out["fallback_bars"]),len(required))
        with patch.object(p,"get_json",side_effect=[previous,ValueError("lagged")]), patch.object(p,"get_html",return_value=(self.page(rows=self.rows[:-1]),"digest")):
            out=p.collect("UUP",self.now)
        self.assertEqual(out["status"],"missing")
        self.assertEqual(len(out["html_fallback_attempts"]),2)


    def test_two_alternate_sources_when_both_primary_unavailable(self):
        days, prior, _ = p.etf_days("UUP",self.now)
        required=set(days+[prior])
        self.rows=[(d,"10","11","9","10.2","1000") for d in sorted(required)]
        with patch.object(p,"get_json",side_effect=OSError("403")), patch.object(p,"get_html",side_effect=[(self.page(),"a"),(self.page("StockAnalysis"),"b")]):
            out=p.collect("UUP",self.now)
        self.assertEqual(out["status"],"complete")
        self.assertEqual(out["fallback_verification_method"],"two complete HTML providers, including latest session")
        self.assertEqual(out["fallback_page_sha256"],"a")
        wrong=self.rows[:-1]+[(*self.rows[-1][:4],"11","1000")]
        with patch.object(p,"get_json",side_effect=OSError("403")), patch.object(p,"get_html",side_effect=[(self.page(),"a"),(self.page("StockAnalysis",rows=wrong),"b")]):
            out=p.collect("UUP",self.now)
        self.assertEqual(out["status"],"missing")
