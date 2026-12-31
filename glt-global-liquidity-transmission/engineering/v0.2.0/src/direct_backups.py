"""Independent public official fallback routes for four GLT indicators.

These are individual source observations, not FRED success and not freshness
certification. The reader and market-calendar validator decide cutoff validity.
"""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timedelta,timezone
import hashlib
from http.client import HTTPException
import math
import io
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

def fetch(url):
    req=Request(url,headers={"User-Agent":"GLT public evidence collector","Accept":"*/*"})
    with urlopen(req,timeout=12) as response:
        raw=response.read(8_000_001)
    if len(raw)>8_000_000:raise ValueError("response exceeds limit")
    return raw,datetime.now(timezone.utc).isoformat()
def row(day,value,unit,scope,url,raw,stamp):
    if value is None:raise ValueError("no numeric observation")
    return {"status":"reported","observation_date":date.fromisoformat(day).isoformat(),"value":float(value),"unit":unit,"scope":scope,"source_url":url,"sha256":hashlib.sha256(raw).hexdigest(),"retrieved_at":stamp,"source_release_timestamp_verified":False}
def _treasury_point(raw, real, month, today):
    """Only accept the requested series, month and dates through the NY as-of day."""
    field = "TC_10YEAR" if real else "BC_10YEAR"
    feed = ET.fromstring(raw)
    if feed.tag.split("}")[-1] != "feed":
        raise ValueError("unexpected Treasury XML root")
    values = {}
    for p in feed.iter():
        if p.tag.split("}")[-1] != "properties":
            continue
        fields = {x.tag.split("}")[-1]: x.text for x in p}
        try:
            day = date.fromisoformat(fields["NEW_DATE"][:10])
            value = float(fields[field])
        except (KeyError, TypeError, ValueError):
            continue
        if (day <= today and day.weekday() < 5
                and day.strftime("%Y%m") == month and math.isfinite(value)):
            values.setdefault(day, set()).add(value)
    if not values:
        return None
    day = max(values)
    if len(values[day]) != 1:
        raise ValueError("conflicting Treasury points")
    return day.isoformat(), next(iter(values[day]))


def treasury(real, today):
    """Return dated evidence, not a decision that a prior-month row is current."""
    name = "daily_treasury_real_yield_curve" if real else "daily_treasury_yield_curve"
    scope = "Treasury 10-year " + ("real" if real else "nominal") + " par constant-maturity yield"
    previous = today.replace(day=1) - timedelta(days=1)
    attempts = []
    for period in (today, previous):
        month = period.strftime("%Y%m")
        url = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?" + urlencode(
            {"data": name, "field_tdr_date_value_month": month})
        attempt = {"month": month, "source_url": url}
        try:
            raw, stamp = fetch(url)
            attempt.update(retrieved_at=stamp, sha256=hashlib.sha256(raw).hexdigest())
            point = _treasury_point(raw, real, month, today)
        except (OSError, HTTPException, ValueError, ET.ParseError, LookupError) as exc:
            attempt["reason"] = type(exc).__name__ + ": " + str(exc)[:100]
        else:
            if point is not None:
                result = row(*point, "Percent", scope, url, raw, stamp)
                if attempts:
                    result["prior_month_fallback"] = attempts[0]
                    result["requires_calendar_check"] = True
                return result
            # An empty Atom feed around a market holiday is not a transport failure.
            attempt["reason"] = "no_eligible_point"
        attempts.append(attempt)
    raise ValueError("no valid Treasury 10y points: " + "; ".join(
        a["month"] + " " + a["reason"] for a in attempts))


def cboe(today):
    url="https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"
    raw,stamp=fetch(url)
    observations=[]
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        try:d=datetime.strptime(r["DATE"],"%m/%d/%Y").date().isoformat();v=float(r["CLOSE"])
        except (KeyError,ValueError,TypeError):continue
        if d<=today.isoformat():observations.append((d,v))
    if not observations:raise ValueError("no valid VIX")
    d,v=max(observations)
    return row(d,v,"Index points","Cboe VIX official daily closing index",url,raw,stamp)
def rrp(today):
    url="https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?"+urlencode({"startDate":(today-timedelta(days=7)).strftime("%m/%d/%Y"),"endDate":today.strftime("%m/%d/%Y")})
    raw,stamp=fetch(url);p=json.loads(raw)
    ops=p.get("repo",{}).get("operations",[])
    valid=[]
    # NY Fed operation values in USD; no conversion until an exact amount is read.
    for op in ops:
        d=op.get("operationDate")
        v=op.get("totalAmtAccepted")
        if d and v is not None and op.get("operationType","").lower()=="reverse repo":
            term=str(op.get("term","")).lower()
            if term and term not in {"overnight","o/n","1 day","1-day"}:continue
            valid.append((d,float(v),bool(term)))
    if not valid:raise ValueError("no unambiguous overnight reverse repo operation")
    d,v,confirmed=max(valid)
    if sum(x[0]==d for x in valid)!=1:raise ValueError("multiple same-day reverse repo operations")
    out=row(d,v/1e9,"USD billions","NY Fed overnight reverse repo accepted amount" if confirmed else "NY Fed reverse repo accepted amount; overnight tenor requires independent confirmation",url,raw,stamp)
    if not confirmed:out["status"]="partial"
    return out
def collect():
    today=datetime.now(ZoneInfo("America/New_York")).date()
    routes={"DGS10":lambda:treasury(False,today),"DFII10":lambda:treasury(True,today),"VIXCLS":lambda:cboe(today),"RRPONTSYD":lambda:rrp(today)}
    observations={};errors={}
    with ThreadPoolExecutor(max_workers=4) as ex:
        jobs={k:ex.submit(f) for k,f in routes.items()}
        for k,f in jobs.items():
            try:
                observations[k] = f.result()
                fallback = observations[k].get("prior_month_fallback")
                if fallback and fallback["reason"] != "no_eligible_point":
                    errors[k] = fallback["month"] + " " + fallback["reason"]
            except Exception as exc:errors[k]=type(exc).__name__+": "+str(exc)[:180]
    return {"observations":observations,"errors":errors}
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    out=collect()
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Official backups",len(out["observations"]),"/4")
if __name__=="__main__":main()
