"""Regression tests for incrementally preserved, exact-scope Asian flow observations."""
import json, sys, unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from asia_flows import *
from flow_windows import asian_daily_windows, japan_windows

def row(m,d,v=10):
    unit,scope=SCOPES[m]
    return {"indicator":"asia_equity_flow","market":m,"observation_date":d.isoformat(),
        "status":"estimated" if m=="Mainland China" else "reported","unit":unit,"scope":scope,
        "value":v,"source_url":"https://example.invalid","coverage_key":COVERAGE[m],"sha256":"a"*64,
        "retrieved_at":"2026-12-24T05:00:00+00:00"}

class AsiaHistoryTest(unittest.TestCase):
    def test_gap_prioritisation_and_retention(self):
        now=date(2026,12,24)
        old=[row("Hong Kong",d) for d in candidate_days(now,"Hong Kong",3)]
        days=get_request_days("Hong Kong",now,old)
        self.assertEqual(days[0],date(2026,12,23))
        self.assertIn(date(2026,12,18),days)
        self.assertIn(date(2026,12,17),days)
        self.assertNotIn(date(2026,12,21),days)
        self.assertEqual(len(days),MAX_REQUESTED_SESSIONS)
        with patch("asia_flows.run_market", return_value=([],["403 simulated"])):
            observations,hist,errors=collect_asia(datetime(2026,12,24,5,tzinfo=timezone.utc),Path("."),old)
        self.assertEqual(len(hist),3)
        self.assertEqual(observations[0]["selection_status"],"carried_forward")
        self.assertEqual(observations[0]["observation_date"],"2026-12-23")
        self.assertIn("403",errors["asia_Hong_Kong"])
        self.assertEqual(observations[0]["retrieved_at"],old[0]["retrieved_at"])
    def test_holiday_and_half_day(self):
        d=candidate_days(date(2026,12,28),"Hong Kong",5)
        self.assertIn(date(2026,12,24),d)
        self.assertNotIn(date(2026,12,25),d)
        self.assertEqual(candidate_days(date(2027,1,4),"South Korea",1)[0],date(2026,12,30))
    def test_windows_and_reconciliation(self):
        m="Hong Kong"; last=date(2026,12,23); dates=sessions_before(m,last,10)
        hist=[dict(row(m,d,10),purchases=20,sales=10) for d in dates]
        windows=asian_daily_windows([hist[-1]],hist,"2026-12-24T01:00:00+00:00")
        five=next(r for r in windows if r["period_count"]==5)
        self.assertEqual(five["net_flow"],50); self.assertEqual(five["gross_in"],100)
        self.assertEqual(five["natural_days"],7); self.assertEqual(len(five["evidence"]),5)
        missed=asian_daily_windows([hist[-1]],hist[:-2]+hist[-1:],"2026-12-24T01:00:00+00:00")
        self.assertIsNone(next(r for r in missed if r["period_count"]==5)["net_flow"])
    def test_twse_all_investors_only_if_disclosed(self):
        raw={"stat":"OK","date":"20261223","fields":["單位名稱","買進金額","賣出金額","買賣差額"],
             "data":[[TWSE_FOREIGN,"10","12","-2"],[TWSE_DEALERS,"4","4","0"]]}
        data=tw_parse(json.dumps(raw).encode(),date(2026,12,23))
        self.assertEqual(data[TWSE_DEALERS][2],0)
        raw["data"].pop()
        self.assertNotIn(TWSE_DEALERS,tw_parse(json.dumps(raw).encode(),date(2026,12,23)))
        raw["data"][0][-1]="3"
        with self.assertRaises(ValueError):tw_parse(json.dumps(raw).encode(),date(2026,12,23))
    def test_mainland_gap_is_not_adjacent(self):
        raw="<h1>510300 单位净值</h1><table><tr><td>2026/12/23</td><td>4.00</td><td>4.00</td></tr><tr><td>2026/12/21</td><td>4.00</td><td>4.00</td></tr></table>".encode()
        class Sink:
            def __truediv__(self,key): return self
            def write_bytes(self,raw): pass
        with patch("asia_flows.fetch",return_value=("https://example.invalid",raw)),patch("asia_flows.shares") as shares:
            rows,errors=mainland_rows(date(2026,12,24),Sink(),[date(2026,12,23)])
        self.assertEqual(rows,[]);self.assertIn("previous verified-session NAV absent",errors[0]);shares.assert_not_called()
    def test_jpx_weekly_gaps(self):
        def j(day):
            return {"indicator":"asia_equity_flow","market":"Japan","scope":"same JPX investor scope","unit":"JPY","status":"reported",
                    "period_start":(day-timedelta(days=4)).isoformat(),"observation_date":day.isoformat(),"value":5,
                    "purchases":15,"sales":10,"sha256":"a"*64,"retrieved_at":"2026-12-24T01:00:00+00:00"}
        rows=[j(date(2026,12,18)-timedelta(days=i*7)) for i in range(8)]
        four=japan_windows([rows[0]],rows)[-1]
        self.assertEqual(four["net_flow"],20);self.assertEqual(four["reported_periods"],4)
        self.assertEqual(four["gross_in"],60);self.assertEqual(four["natural_days"],26)
        self.assertIsNone(japan_windows([rows[0]],rows[:2]+rows[3:])[-1]["net_flow"])

if __name__=="__main__":unittest.main()
