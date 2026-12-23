import sys,unittest
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from market_benchmarks import parse,SPECS,select_benchmarks
class Benchmarks(unittest.TestCase):
    def fixture(self,market):
        symbol,_,ccy,tz,_,_=SPECS[market]
        ts=[int(datetime.fromisoformat("2026-12-21T00:00:00+00:00").timestamp()),int(datetime.fromisoformat("2026-12-22T00:00:00+00:00").timestamp()),int(datetime.fromisoformat("2026-12-23T00:00:00+00:00").timestamp())]
        return {"chart":{"result":[{"meta":{"symbol":symbol,"currency":ccy,"exchangeTimezoneName":tz,"instrumentType":"INDEX"},"timestamp":ts,"indicators":{"quote":[{"close":[100,105,106]}]}}]}}
    def test_all_benchmarks_exact_and_intraday_excluded(self):
        now=datetime.fromisoformat("2026-12-23T02:00:00+00:00")
        for m in SPECS:
            r=parse(m,self.fixture(m),now)
            self.assertEqual(r["observation_date"],"2026-12-22")
            self.assertEqual(r["value"],105)
            self.assertAlmostEqual(r["change_pct"],5)
    def test_wrong_index_rejected(self):
        f=self.fixture("South Korea");f["chart"]["result"][0]["meta"]["instrumentType"]="ETF"
        with self.assertRaises(ValueError):parse("South Korea",f,datetime.fromisoformat("2026-12-23T12:00:00+00:00"))
    def test_duplicate_rejected(self):
        f=self.fixture("Hong Kong");f["chart"]["result"][0]["timestamp"][2]=f["chart"]["result"][0]["timestamp"][1]
        with self.assertRaises(ValueError):parse("Hong Kong",f,datetime.fromisoformat("2026-12-23T12:00:00+00:00"))
    def test_reject_future_fallback_and_recompute_age(self):
        row={"market":"Hong Kong","symbol":"^HSI","index":"Hang Seng Index","currency":"HKD","status":"reported","value":123,"observation_date":"2026-12-23","session_close_regular_bound":"2026-12-23T16:10:00+08:00","published_at":"2026-12-23T16:25:00+08:00","source_url":"https://www.hkex.com.hk/"}
        ref={"schema":"glt-verified-asia-index-close-v1","verified_at_utc":"2026-12-23T17:00:00Z","observations":[row]}
        self.assertFalse(select_benchmarks({},{"dated":ref},"2026-12-23T16:00:00Z"))
        latest=select_benchmarks({},{"dated":ref},"2026-12-23T23:00:00Z")[0]
        self.assertEqual(latest["calendar_screen"],"date_matches_expected_weekday")
        old=select_benchmarks({},{"dated":ref},"2026-12-24T23:00:00Z")[0]
        self.assertEqual(old["calendar_screen"],"older_than_expected_weekday_holiday_or_lag_unverified")
if __name__=="__main__":unittest.main()
