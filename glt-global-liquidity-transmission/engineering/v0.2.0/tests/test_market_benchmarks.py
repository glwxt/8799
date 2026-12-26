import sys,unittest
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from market_benchmarks import parse,SPECS,select_benchmarks,expected_session,collect
from unittest.mock import patch
import json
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
    def christmas_fixture(self,market):
        f=self.fixture(market)
        rec=f["chart"]["result"][0]
        rec["timestamp"]=[int(datetime.fromisoformat(d+"T00:00:00+00:00").timestamp()) for d in ("2026-12-23","2026-12-24","2026-12-25")]
        rec["indicators"]["quote"][0]["close"]=[100,105,106]
        return f
    def test_cash_calendar_distinguishes_christmas_markets(self):
        now=datetime.fromisoformat("2026-12-26T01:00:00+00:00")
        rows=[]
        for m in SPECS:
            expected="2026-12-24" if m in ("Hong Kong","South Korea","Taiwan") else "2026-12-25"
            day,closures=expected_session(m,now)
            self.assertEqual(day.isoformat(),expected)
            self.assertEqual("2026-12-25" in closures,expected=="2026-12-24")
            obj=parse(m,self.christmas_fixture(m),now)
            self.assertEqual(obj["observation_date"],expected)
            rows.append(obj)
        selected=select_benchmarks({"observations":rows},{},now.isoformat())
        self.assertEqual(len(selected),5)
        self.assertTrue(all(r["calendar_screen"]=="date_matches_expected_weekday" for r in selected))
        self.assertTrue(all(r["expected_latest_session"]==r["observation_date"] for r in selected))
    def test_stale_dates_and_false_holiday_prints_do_not_qualify(self):
        now="2026-12-26T01:00:00Z"
        stale={"market":"Hong Kong","status":"reported","observation_date":"2026-12-23"}
        self.assertEqual(select_benchmarks({"observations":[stale]},{},now)[0]["calendar_screen"],"older_than_expected_weekday_holiday_or_lag_unverified")
        raw={"market":"Hong Kong","status":"reported","observation_date":"2026-12-25"}
        self.assertEqual(select_benchmarks({"observations":[raw]},{},now)[0]["status"],"missing")
        # Mainland and Japan traded; their 12/24 values remain stale, not a holiday carry.
        for m in ("Mainland China","Japan"):
            stale={"market":m,"status":"reported","observation_date":"2026-12-24"}
            self.assertEqual(select_benchmarks({"observations":[stale]},{},now)[0]["calendar_screen"],"older_than_expected_weekday_holiday_or_lag_unverified")
    def test_year_end_is_cash_not_connect_or_settlement(self):
        now=datetime.fromisoformat("2027-01-02T01:00:00+00:00")
        for m in SPECS:
            expected="2026-12-30" if m in ("South Korea","Japan") else "2026-12-31"
            self.assertEqual(expected_session(m,now)[0].isoformat(),expected)
        # Hong Kong half-day on 12/24 remains a session, as does every unlisted weekday.
        self.assertEqual(expected_session("Hong Kong",datetime.fromisoformat("2026-12-24T10:00:00+00:00"))[0].isoformat(),"2026-12-24")
        self.assertEqual(expected_session("Hong Kong",datetime.fromisoformat("2026-12-28T10:00:00+00:00"))[0].isoformat(),"2026-12-28")
    def test_collect_uses_same_cash_screen(self):
        now=datetime.fromisoformat("2026-12-26T01:00:00+00:00")
        with patch("market_benchmarks.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value=json.dumps(self.christmas_fixture("Taiwan")).encode()
            row=collect("Taiwan",now)
        self.assertEqual(row["observation_date"],"2026-12-24")
        self.assertEqual(row["calendar_screen"],"date_matches_expected_weekday")
        self.assertEqual(urlopen.call_count,1)
    def test_late_reference_requires_real_proof_not_exact_publication_guess(self):
        now="2026-12-26T01:00:00Z"
        checked="2026-12-26T02:00:00Z"
        row={"market":"Japan","symbol":"^N225","index":"Nikkei 225","currency":"JPY","status":"reported",
             "value":60245.04,"observation_date":"2026-12-25","session_close_regular_bound":"2026-12-25T15:30:00+09:00",
             "published_at":None,"publication_proven_by_utc":checked,"source_url":"https://indexes.nikkei.co.jp/"}
        ref={"schema":"glt-verified-asia-index-close-v1","verified_at_utc":checked,"observations":[row]}
        self.assertFalse(select_benchmarks({},{"dated":ref},now))
        selected=select_benchmarks({},{"dated":ref},"2026-12-26T02:01:00Z")
        self.assertEqual(selected[0]["calendar_screen"],"date_matches_expected_weekday")
        self.assertIsNone(selected[0]["published_at"])
        del row["publication_proven_by_utc"]
        self.assertFalse(select_benchmarks({},{"dated":ref},"2026-12-26T02:01:00Z"))
if __name__=="__main__":unittest.main()

