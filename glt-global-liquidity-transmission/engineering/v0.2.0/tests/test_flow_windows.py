import sys
import unittest
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from flow_windows import build_windows, btc_windows, sessions_before, speed_pair
from fund_flows import bitcoin, issuance

class FlowWindows(unittest.TestCase):
    def btc(self):
        dates=sessions_before(date(2026,12,22),40)
        return [{"indicator":"btc_flow","observation_date":d.isoformat(),"status":"complete",
                 "value":10 if i<20 else -20,"unit":"USD millions","scope":"Farside",
                 "fund_ids":["IBIT","FBTC"],"reported_funds":2,"expected_funds":2,
                 "sha256":"same","source_url":"https://farside.co.uk/"} for i,d in enumerate(dates)]
    def test_completed_native_and_rolls_reversal(self):
        results=btc_windows(self.btc(),"2026-12-23T00:30:00+00:00")
        current=next(x for x in results if x["window"]=="20 completed trading sessions")
        self.assertEqual(current["net_flow"],-400)
        self.assertEqual(current["natural_days"],(date.fromisoformat(current["end"])-date.fromisoformat(current["start"])).days+1)
        self.assertAlmostEqual(current["net_per_natural_day"],-400/current["natural_days"])
        previous=current["prior_window"]
        self.assertEqual(previous["net_flow"],200)
        if current["natural_days"] != previous["natural_days"]:
            self.assertIsNone(current["speed_direction"])
            self.assertIsNone(current["prior_equivalent"])
            self.assertEqual(current["comparison_status"],"not_comparable_unequal_window_length")
        else:
            self.assertEqual(current["speed_direction"],"reversal")
            self.assertEqual(current["prior_equivalent"]["net_flow"],200)
        rows=self.btc()
        rows[-2]["value"]=10
        day=next(r for r in btc_windows(rows,"2026-12-23T00:30:00+00:00") if r["window"]=="1 completed trading sessions")
        self.assertEqual(day["speed_direction"],"reversal")
        self.assertIsNone(current["gross_in"])
    def test_partial_and_changed_fund_scope_do_not_make_window(self):
        rows=self.btc()
        rows[-1].update(status="missing_funds", value=None, reported_subtotal=5,reported_funds=1)
        result=btc_windows(rows,"2026-12-23T00:30:00+00:00")
        item=next(x for x in result if x["window"]=="5 completed trading sessions")
        self.assertIsNone(item["net_flow"])
        self.assertIsNone(item["speed_direction"])
        self.assertEqual(result[0]["partial_subtotal"],5)
        self.assertEqual(result[0]["status"],"partial")
        self.assertIsNone(result[0]["net_flow"])
        self.assertIsNone(result[0]["net_per_natural_day"])
        self.assertNotIn("reported_funds",item["coverage"])
        self.assertEqual(item["coverage"]["reported_funds_per_session_min"],1)
        historical=next(x for x in result if x["window"]=="5 historical complete trading sessions")
        self.assertEqual(historical["coverage"]["reported_funds"],2)
        self.assertEqual(historical["coverage"]["expected_funds"],2)
        self.assertEqual(historical["coverage"]["reported_funds_per_session_min"],2)
        self.assertEqual(historical["coverage"]["reported_funds_per_session_max"],2)
        self.assertEqual(historical["prior_window"]["coverage"]["reported_funds"],2)
        rows=self.btc()
        rows[-2]["fund_ids"]=["IBIT","OTHER"]
        self.assertIsNone(next(x for x in btc_windows(rows,"2026-12-23T00:30:00+00:00") if x["window"]=="5 completed trading sessions")["net_flow"])
    def test_prior_missing_day_yields_no_speed_comparison(self):
        rows=self.btc()
        del rows[-6]
        item=next(x for x in btc_windows(rows,"2026-12-23T00:30:00+00:00") if x["window"]=="5 completed trading sessions")
        self.assertEqual(item["net_flow"],-100)
        self.assertIsNone(item["speed_direction"])
    def test_disclosed_gross_and_zero_not_faked(self):
        tw={"observation_date":"2026-12-22","value":0,"purchases":10,"sales":10,"unit":"TWD"}
        row=build_windows({"official":{"observations":{"TWSE_FOREIGN_NET":tw}}},{},"2026-12-23T00:30:00+00:00")["observations"][0]
        self.assertEqual(row["net_flow"],0)
        self.assertEqual(row["net_per_natural_day"],0)
        self.assertEqual(row["gross_in"],10)
        self.assertEqual(row["gross_out"],10)
    def test_ici_same_vintage_and_gold_partial(self):
        refs={"ici":{"schema":"glt-verified-ici-etf-weekly-extract-v1","source_url":"https://www.ici.org/research/stats/etf_flows",
            "release_date":"2026-12-15","unit":"USD millions","observations":[{"week_ended":"2026-12-09","domestic_equity_etf":40944,"bond_etf":8799},{"week_ended":"2026-12-02","domestic_equity_etf":19455,"bond_etf":8152}]},
            "wgc":{"schema":"glt-wgc-verified-coverage-v1","release_date":"2026-12-21","observation_date":"2026-12-18",
            "net_flow_usd_millions":535.9,"complete_funds":82,"total_funds":204,"complete_aum_pct_as_reported":74.3}}
        rows=build_windows({},refs,"2026-12-23T00:30:00+00:00")["observations"]
        r=next(r for r in rows if r["indicator"]=="us_equity_flow")
        self.assertAlmostEqual(r["net_per_natural_day"],40944/7)
        self.assertEqual(r["prior_equivalent"]["net_flow"],19455)
        self.assertEqual(r["speed_direction"],"accelerating")
        g=next(r for r in rows if r["indicator"]=="gold_flow")
        self.assertEqual(g["status"],"partial")
        self.assertEqual(g["net_flow"],535.9)
        self.assertIsNone(g["prior_equivalent"])
        self.assertIsNone(g["gross_in"])
        self.assertIsNone(g["net_per_natural_day"])
    def test_parser_keeps_legacy_output_and_full_dated_history(self):
        rows=[["Date","IBIT","FBTC","Total"],["18 Dec 2026","1","2","3"],["21 Dec 2026","3","4","7"],["22 Dec 2026","2","-","2"]]
        history=[]
        actual=bitcoin([rows],date(2026,12,23),history)
        self.assertEqual([x["observation_date"] for x in actual],["2026-12-21","2026-12-22"])
        self.assertEqual(len(history),3)
        self.assertIsNone(history[-1]["value"])
        self.assertEqual(history[-1]["fund_ids"],["IBIT","FBTC"])
    def test_ici_live_same_vintage_history(self):
        tables=[[["Date","12/09/2026","12/02/2026"],["Equity","15","10"],["Domestic","10","4"],
                 ["World","5","6"],["Bond","2","3"],["Taxable","1","2"],["Municipal","1","1"]]]
        history=[]
        latest=issuance(tables,date(2026,12,23),history)
        self.assertEqual(len(history),4)
        self.assertEqual(len(latest),2)
        latest=[dict(r,sha256="same") for r in latest]
        history=[dict(r,sha256="same") for r in history]
        rows=build_windows({"flows":{"observations":latest}},{},"2026-12-23T00:30:00+00:00",history)["observations"]
        r=next(r for r in rows if r["indicator"]=="us_equity_flow")
        self.assertEqual(r["prior_equivalent"]["net_flow"],4)
        self.assertEqual(r["speed_direction"],"accelerating")
    def test_gross_mismatch_is_not_published(self):
        tw={"observation_date":"2026-12-22","value":-1,"purchases":10,"sales":10,"unit":"TWD"}
        row=build_windows({"official":{"observations":{"TWSE_FOREIGN_NET":tw}}},{},"2026-12-23T00:30:00+00:00")["observations"][0]
        self.assertIsNone(row["gross_in"])
        self.assertIsNone(row["gross_out"])
    def test_strict_same_length_and_zero_transitions(self):
        def row(start,end,speed,days):
            return {"status":"complete","start":start,"end":end,"natural_days":days,
                    "period_count":5,"scope":"same","unit":"USD","source_vintage":"same","coverage":{},
                    "net_per_natural_day":speed,"speed_direction":None,"prior_equivalent":None}
        current=row("2026-12-15","2026-12-21",10,7)
        previous=row("2026-12-08","2026-12-12",-20,5)
        speed_pair(current,previous)
        self.assertEqual(current["comparison_status"],"not_comparable_unequal_window_length")
        self.assertIs(current["prior_window"],previous)
        self.assertIsNone(current["speed_direction"])
        previous=row("2026-12-08","2026-12-14",0,7)
        speed_pair(current,previous)
        self.assertEqual(current["speed_direction"],"from_zero")
        current=row("2026-12-15","2026-12-21",0,7)
        previous=row("2026-12-08","2026-12-14",-10,7)
        speed_pair(current,previous)
        self.assertEqual(current["speed_direction"],"to_zero")
if __name__=="__main__":
    unittest.main()
