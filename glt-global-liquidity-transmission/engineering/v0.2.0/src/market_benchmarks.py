"""Read exact Asian cash-index closes from public Yahoo historical quotes, not ETF proxies."""
import argparse,json,hashlib,math
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timedelta,time,timezone
from pathlib import Path
from urllib.parse import quote,urlencode
from urllib.request import Request,urlopen
from zoneinfo import ZoneInfo
SPECS={
"Hong Kong":("^HSI","Hang Seng Index","HKD","Asia/Hong_Kong",16,10),
"Mainland China":("000001.SS","Shanghai Composite Index","CNY","Asia/Shanghai",15,0),
"South Korea":("^KS11","KOSPI","KRW","Asia/Seoul",15,30),
"Taiwan":("^TWII","TAIEX","TWD","Asia/Taipei",13,30),
"Japan":("^N225","Nikkei 225","JPY","Asia/Tokyo",15,30),
}

# Confirmed cash-equity exchange closures for the V2.3 trial/year-end only.
# This is NOT a Stock Connect or settlement calendar. Unknown weekdays remain expected.
# Hong Kong's 12/24 and 12/31 half-day trading sessions remain valid (conservative regular close bound).
CASH_CLOSURES={
    "Hong Kong":{
        "2026-12-25":"https://www.hkex.com.hk/News/HKEX-Calendar?sc_lang=EN",
        "2027-01-01":"https://www.hkex.com.hk/-/media/HKEX-Market/Services/Circulars-and-Notices/Participant-and-Members-Circulars/SEHK/2026/cc_SEHK_CT_077_2026.pdf#page=1"},
    "Mainland China":{
        "2027-01-01":"https://www.sse.com.cn/disclosure/dealinstruc/closed/"},
    "South Korea":{
        "2026-12-25":"https://kind.krx.co.kr/external/dst/notice/11637/%5B%ED%95%9C%EA%B5%AD%EA%B1%B0%EB%9E%98%EC%86%8C%5D%202026%EB%85%84%20%EC%98%AC%EB%B9%BC%EB%AF%B8%EA%B3%B5%EC%8B%9C%20%EC%95%88%EB%82%B4.pdf#page=1",
        "2026-12-31":"https://kind.krx.co.kr/external/2026/12/17/000119/20261216003059/99303.htm",
        "2027-01-01":"https://kind.krx.co.kr/external/2026/12/17/000119/20261216003059/99303.htm"},
    "Taiwan":{
        "2026-12-25":"https://www.twse.com.tw/zh/announcement/announcement/detail.html?1406F680F50611F19A80005056BE3760=",
        "2027-01-01":"https://www.twse.com.tw/en/announcement/announcement/detail.html?9FCECE8DFAC711F19A80005056BE3760="},
    "Japan":{
        "2026-12-31":"https://www.jpx.co.jp/english/corporate/about-jpx/calendar/",
        "2027-01-01":"https://www.jpx.co.jp/english/corporate/about-jpx/calendar/"},
}

def cash_session(market,day):
    return day.weekday()<5 and day.isoformat() not in CASH_CLOSURES[market]

def expected_session(market,now):
    _,_,_,tz,h,m=SPECS[market]
    zone=ZoneInfo(tz);local=now.astimezone(zone)
    day=local.date()
    if local<datetime.combine(day,time(h,m),zone)+timedelta(minutes=30):
        day-=timedelta(days=1)
    skipped={}
    while not cash_session(market,day):
        key=day.isoformat()
        if key in CASH_CLOSURES[market]: skipped[key]=CASH_CLOSURES[market][key]
        day-=timedelta(days=1)
    return day,skipped

def calendar_fields(market,now,observation_date):
    day,closures=expected_session(market,now); expected=day.isoformat()
    # Keep legacy field and enum strings for downstream consumers, but the date means
    # latest expected completed cash session, after documented closures.
    return {"expected_latest_weekday":expected,"expected_latest_session":expected,
            "calendar_confirmed_closures":closures,
            "calendar_note":"Cash-equity weekdays minus explicit verified exchange closures; no inferred holidays. Legacy expected_latest_weekday is the expected cash session.",
            "calendar_screen":"date_matches_expected_weekday" if observation_date==expected else "older_than_expected_weekday_holiday_or_lag_unverified"}

def parse(market,payload,now):
    symbol,name,currency,tz,h,m=SPECS[market]
    zone=ZoneInfo(tz)
    rec=payload["chart"]["result"][0]; meta=rec["meta"]
    if (meta.get("symbol")!=symbol or meta.get("currency")!=currency or
        meta.get("exchangeTimezoneName")!=tz or meta.get("instrumentType")!="INDEX"):
        raise ValueError("index metadata mismatch")
    closes=rec["indicators"]["quote"][0]["close"]; stamps=rec["timestamp"]
    if len(closes)!=len(stamps): raise ValueError("incomplete series")
    valid={};seen=set()
    for stamp,price in zip(stamps,closes):
        day=datetime.fromtimestamp(stamp,zone).date()
        if day in seen: raise ValueError("duplicate trading date")
        seen.add(day)
        bound=datetime.combine(day,time(h,m),zone)
        if not cash_session(market,day) or bound+timedelta(minutes=30)>now: continue
        if not isinstance(price,(int,float)) or isinstance(price,bool) or not math.isfinite(price) or price<=0: continue
        valid[day]=(price,bound)
    if len(valid)<2: raise ValueError("fewer than two completed observed index sessions")
    days=sorted(valid)
    latest,prior=days[-1],days[-2]
    price,bound=valid[latest]; last=valid[prior][0]
    return {"market":market,"symbol":symbol,"index":name,"currency":currency,"unit":"index points",
            "observation_date":latest.isoformat(),"value":price,"previous_observation_date":prior.isoformat(),
            "previous_value":last,"change_pct":(price/last-1)*100,
            "session_close_regular_bound":bound.isoformat(),"session_time_note":"Regular local close/auction upper bound; early-close exact minute not verified. Only after 30-minute buffer.",
            "status":"reported","source_scope":"Yahoo Finance cash index historical daily quote; secondary; not ETF or actual flow"}
def collect(market,now):
    symbol,name,_,_,_,_=SPECS[market]
    end=int(now.timestamp()); start=end-20*86400
    query=urlencode({"period1":start,"period2":end,"interval":"1d","includePrePost":"false"})
    errors={}; candidates=[]
    for host in ("query1.finance.yahoo.com","query2.finance.yahoo.com"):
        url="https://"+host+"/v8/finance/chart/"+quote(symbol,safe="")+"?"+query
        try:
            with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"}),timeout=12) as res:
                raw=res.read(2_000_001)
            if len(raw)>2_000_000: raise ValueError("oversized response")
            out=parse(market,json.loads(raw),now)
            out=dict(out,source_url=url,retrieved_at=datetime.now(timezone.utc).isoformat(),sha256=hashlib.sha256(raw).hexdigest(),**calendar_fields(market,now,out["observation_date"]))
            candidates.append(out)
            if out["calendar_screen"]=="date_matches_expected_weekday": return out
        except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError) as e:
            errors[url]=f"{type(e).__name__}: {e}"
    if candidates:
        newest=max(candidates,key=lambda r:r["observation_date"])
        newest["route_errors"]=errors
        return newest
    return {"market":market,"symbol":symbol,"index":name,"status":"missing","errors":errors}
def select_benchmarks(raw,references,generated_at):
    """Prefer latest observed dated close, never use a reference verified after packet time."""
    now=datetime.fromisoformat(generated_at.replace("Z","+00:00"))
    result={r.get("market"):r for r in raw.get("observations",[]) if r.get("market") in SPECS}
    # Do not let a vendor's non-session/future dated print block a qualified fallback.
    for market,row in result.items():
        if row.get("status")!="reported": continue
        try:
            day=date.fromisoformat(row["observation_date"])
            expected,_=expected_session(market,now)
            if not cash_session(market,day) or day>expected: raise ValueError("not a completed cash session")
        except (KeyError,TypeError,ValueError):
            result[market]={"market":market,"symbol":SPECS[market][0],"index":SPECS[market][1],
                            "status":"missing","invalid_raw_observation_date":row.get("observation_date"),
                            "reason":"Raw index date is invalid, a confirmed closure or a not-yet-completed session"}
    for ref in references.values():
        if ref.get("schema")!="glt-verified-asia-index-close-v1": continue
        try:
            checked=datetime.fromisoformat(ref["verified_at_utc"].replace("Z","+00:00"))
            if checked.utcoffset() is None or checked>now: continue
        except (KeyError,TypeError,ValueError): continue
        for row in ref.get("observations",[]):
            try:
                market=row["market"]; symbol,name,ccy,tz,h,m=SPECS[market]
                if (row["symbol"]!=symbol or row["index"]!=name or row["currency"]!=ccy
                    or row["status"]!="reported" or not math.isfinite(row["value"]) or row["value"]<=0 or not row["source_url"].startswith("https://")): continue
                close=datetime.fromisoformat(row["session_close_regular_bound"])
                # Exact publication times may be unavailable. In that case require a
                # separate verified publication upper bound, not an invented timestamp.
                published=row.get("published_at") or row.get("publication_proven_by_utc")
                published=datetime.fromisoformat(published.replace("Z","+00:00"))
                day=date.fromisoformat(row["observation_date"]);expected,_=expected_session(market,now)
                if (not cash_session(market,day) or day>expected or not close<=published<=checked<=now
                    or close.astimezone(ZoneInfo(tz)).date()!=day): continue
                old=result.get(market,{})
                if row["observation_date"]>old.get("observation_date",""):
                    result[market]=dict(row,reference_verified_at_utc=ref["verified_at_utc"],source_kind="dated_verified_reference")
            except (KeyError,TypeError,ValueError,AttributeError):continue
    for market,row in result.items():
        if row.get("status")!="reported":continue
        result[market]=dict(row,**calendar_fields(market,now,row["observation_date"]))
    return list(result.values())

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",required=True,type=Path);args=p.parse_args()
    now=datetime.now(timezone.utc)
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(lambda m:collect(m,now),SPECS))
    result={"schema":"glt-asia-index-benchmarks-v1","started_at":now.isoformat(),"finished_at":datetime.now(timezone.utc).isoformat(),
            "note":"Completed observed index closes only; latest cash calendar eligibility uses explicit year-end closures, otherwise weekdays; report cutoff must be checked. A missing session does not prove a holiday. Previous is prior observed source row, not necessarily adjacent verified session; check date before use. Values are price benchmarks, not cash flow.",
            "observations":rows}
    tmp=args.output.with_suffix(".tmp");tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8");tmp.replace(args.output)
if __name__=="__main__":main()
