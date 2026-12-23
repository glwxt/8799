"""Read exact Asian cash-index closes from public Yahoo historical quotes, not ETF proxies."""
import argparse,json,hashlib,math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,time,timezone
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
        if day.weekday()>=5 or bound+timedelta(minutes=30)>now: continue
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
    zone=ZoneInfo(SPECS[market][3]); local=now.astimezone(zone)
    expected=local.date(); h,m=SPECS[market][4:6]
    if local < datetime.combine(expected,time(h,m),zone)+timedelta(minutes=30): expected-=timedelta(days=1)
    while expected.weekday()>=5: expected-=timedelta(days=1)
    for host in ("query1.finance.yahoo.com","query2.finance.yahoo.com"):
        url="https://"+host+"/v8/finance/chart/"+quote(symbol,safe="")+"?"+query
        try:
            with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"}),timeout=12) as res:
                raw=res.read(2_000_001)
            if len(raw)>2_000_000: raise ValueError("oversized response")
            out=parse(market,json.loads(raw),now)
            out=dict(out,source_url=url,retrieved_at=datetime.now(timezone.utc).isoformat(),sha256=hashlib.sha256(raw).hexdigest(),expected_latest_weekday=expected.isoformat())
            out["calendar_screen"]="date_matches_expected_weekday" if out["observation_date"]==expected.isoformat() else "older_than_expected_weekday_holiday_or_lag_unverified"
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
                published=datetime.fromisoformat(row["published_at"])
                if not close<=published<=checked<=now or close.astimezone(ZoneInfo(tz)).date().isoformat()!=row["observation_date"]: continue
                old=result.get(market,{})
                if row["observation_date"]>old.get("observation_date",""):
                    result[market]=dict(row,reference_verified_at_utc=ref["verified_at_utc"],source_kind="dated_verified_reference")
            except (KeyError,TypeError,ValueError,AttributeError):continue
    for market,row in result.items():
        if row.get("status")!="reported":continue
        _,_,_,tz,h,m=SPECS[market];zone=ZoneInfo(tz);local=now.astimezone(zone)
        day=local.date()
        if local<datetime.combine(day,time(h,m),zone)+timedelta(minutes=30):day-=timedelta(days=1)
        while day.weekday()>=5: day-=timedelta(days=1)
        result[market]=dict(row,expected_latest_weekday=day.isoformat(),calendar_screen="date_matches_expected_weekday" if row["observation_date"]==day.isoformat() else "older_than_expected_weekday_holiday_or_lag_unverified")
    return list(result.values())

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",required=True,type=Path);args=p.parse_args()
    now=datetime.now(timezone.utc)
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(lambda m:collect(m,now),SPECS))
    result={"schema":"glt-asia-index-benchmarks-v1","started_at":now.isoformat(),"finished_at":datetime.now(timezone.utc).isoformat(),
            "note":"Completed observed index closes only; latest calendar eligibility and report cutoff must be checked; a missing session does not prove a holiday. Previous is prior observed source row, not necessarily adjacent verified session; check date before use. Values are price benchmarks, not cash flow.",
            "observations":rows}
    tmp=args.output.with_suffix(".tmp");tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8");tmp.replace(args.output)
if __name__=="__main__":main()
