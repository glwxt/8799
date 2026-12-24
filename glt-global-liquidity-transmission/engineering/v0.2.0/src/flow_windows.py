"""Conservative, reproducible actual-flow windows; never score or infer fund subscriptions from trades."""
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pressure_evidence import session_close, NY
from asia_flows import sessions_before as asia_sessions, CALENDAR_SOURCES, CLOSED, TAIPEI, COVERAGE

SCHEMA = "glt-v2.3-actual-flow-windows-v1"

def decimal(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        n = Decimal(str(value))
        return n if n.is_finite() else None
    except (InvalidOperation, ValueError):
        return None

def iso(value):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return None

def complete(row):
    return decimal(row.get("value")) is not None and row.get("status") in {"reported", "complete", "estimated"}

def speed_pair(current, previous):
    if (current["status"]!="complete" or previous is None or previous["status"]!="complete"
        or current["net_per_natural_day"] is None or previous["net_per_natural_day"] is None):
        return
    current["prior_window"] = previous
    if (current["natural_days"] != previous["natural_days"]
            or current.get("period_count") != previous.get("period_count")):
        current["comparison_status"] = "not_comparable_unequal_window_length"
        return
    if (current["start"] <= previous["end"]
            or any(current.get(key) != previous.get(key) for key in
                   ("scope", "unit", "source_vintage", "coverage"))):
        current["comparison_status"] = "not_comparable_coverage_scope_or_overlap"
        return
    new, old = map(Decimal, map(str, (current["net_per_natural_day"], previous["net_per_natural_day"])))
    current["prior_equivalent"] = previous
    current["comparison_status"] = "comparable"
    current["speed_change_per_natural_day"] = float(new - old)
    current["speed_direction"] = ("reversal" if new * old < 0 else
        "from_zero" if old == 0 and new != 0 else
        "to_zero" if new == 0 and old != 0 else
        "accelerating" if abs(new) > abs(old) else
        "slowing" if abs(new) < abs(old) else "unchanged")

def single(row, label, start, end, *, partial=False):
    net = decimal(row.get("value"))
    valid = net is not None
    days = (end - start).days + 1
    status = ("partial" if (partial and valid) or decimal(row.get("reported_subtotal")) is not None
              else "complete" if complete(row) else "missing")
    gross_in, gross_out = (decimal(row.get(k)) for k in ("purchases", "sales"))
    gross_kind = "reported securities purchase and sale amounts"
    if gross_in is None and gross_out is None:
        gross_in, gross_out = (decimal(row.get(k)) for k in ("gross_inflow", "gross_outflow"))
        gross_kind = "reported positive/negative fund flow aggregates"
    tolerance = Decimal("0.2") if gross_kind == "reported positive/negative fund flow aggregates" else Decimal(0)
    if gross_in is None or gross_out is None or min(gross_in, gross_out) < 0 or not valid or abs(gross_in-gross_out-net)>tolerance:
        gross_in = gross_out = None
    return {"indicator": row.get("indicator"), "market": row.get("market"),
            "window": label, "window_role": "native", "start": start.isoformat(), "end": end.isoformat(), "natural_days": days,
            "scope": row.get("scope"), "unit": row.get("unit"), "source_url": row.get("source_url"),
            "source_vintage": row.get("vintage") or row.get("sha256") or row.get("retrieved_at"),
            "coverage": {k: row[k] for k in ("reported_funds", "expected_funds", "complete_funds", "total_funds", "complete_aum_pct_as_reported", "reported_complete_funds_pct") if k in row},
            "status": status,
            "net_flow": float(net) if valid else None,
            "partial_subtotal": row.get("reported_subtotal"),
            "net_per_natural_day": float(net / days) if status == "complete" else None,
            "gross_in": float(gross_in) if gross_in is not None else None,
            "gross_out": float(gross_out) if gross_out is not None else None,
            "gross_definition": gross_kind if gross_in is not None else None,
            "comparison_status": "not_comparable", "prior_window": None, "prior_equivalent": None,
            "speed_change_per_natural_day": None, "speed_direction": None}

def sessions_before(end, n):
    days = []
    for i in range(120):
        day = end - timedelta(days=i)
        if session_close(day) is not None:
            days.append(day)
            if len(days) == n:
                return list(reversed(days))
    raise ValueError("unverified trading calendar")

def sum_window(rows_by_day, days, label, template):
    rows = [rows_by_day.get(d) for d in days]
    def matches(row):
        return bool(row and complete(row) and row.get("scope") == template.get("scope")
            and row.get("unit") == template.get("unit") and row.get("sha256")
            and row.get("sha256") == template.get("sha256")
            and row.get("fund_ids") and row.get("fund_ids") == template.get("fund_ids")
            and row.get("reported_funds") == row.get("expected_funds") == len(template["fund_ids"]))
    valid = [matches(row) for row in rows]
    matching = all(valid)
    value = sum((decimal(row["value"]) for row in rows), Decimal(0)) if matching else None
    base = dict(template, value=float(value) if value is not None else None,
                status="complete" if matching else "missing", reported_subtotal=None)
    # Template is the current vintage/fund identity, not the coverage of this window.
    base.pop("reported_funds", None)
    if matching:
        base["reported_funds"] = base["expected_funds"] = len(template["fund_ids"])
    item = single(base, label, days[0], days[-1])
    counts = [row["reported_funds"] for row in rows if row
              and row.get("sha256") == template.get("sha256")
              and row.get("fund_ids") == template.get("fund_ids")
              and type(row.get("reported_funds")) is int]
    if counts:
        item["coverage"].update(reported_funds_per_session_min=min(counts),
                                reported_funds_per_session_max=max(counts))
    item.update(period_count=len(days), reported_periods=sum(valid),
                missing_dates=[d.isoformat() for d,ok in zip(days,valid) if not ok])
    if not matching:
        item["reason"] = "Missing, partial, unlike-scope or unverified vintage/fund coverage in expected sessions"
    return item

def btc_windows(rows, generated_at):
    if not rows:
        return []
    by_day = {iso(row.get("observation_date")): row for row in rows if iso(row.get("observation_date"))}
    if not by_day:
        return []
    last = max(by_day)
    row = by_day[last]
    native = single(row, "1 disclosed session", last, last)
    out = [native]
    if row.get("status") != "complete":
        earlier = [d for d,r in by_day.items() if d < last and complete(r)]
        if earlier:
            d=max(earlier)
            historical=single(by_day[d],"last complete disclosed session",d,d)
            historical["window_role"]="historical_complete"
            out.append(historical)
    try:
        now = datetime.fromisoformat(generated_at.replace("Z","+00:00"))
        if now.utcoffset() is None:
            return out
        end = now.astimezone(NY).date()
        if session_close(end) is None or session_close(end) > now:
            end -= timedelta(days=1)
        end = sessions_before(end, 1)[0]
        if last > end:   # a published partial current session is not a completed window
            native["status"] = "partial" if native["net_flow"] is not None or native["partial_subtotal"] is not None else "missing"
            native["net_per_natural_day"] = None
        elif last < end:
            native["current_session_missing"] = end.isoformat()
        for n in (1, 5, 20):
            dates = sessions_before(end, 2*n)
            current = sum_window(by_day, dates[n:], f"{n} completed trading sessions", row)
            prior = sum_window(by_day, dates[:n], f"{n} prior completed trading sessions", row)
            current["window_role"]="latest_expected"
            speed_pair(current, prior)
            out.append(current)
            if current["status"]=="missing" and n>1:
                # Display a separately labelled previous complete window when the latest is unavailable.
                for shift in range(1,6):
                    older=sessions_before(end, 2*n+shift)
                    candidate=sum_window(by_day,older[n:n+n],f"{n} historical complete trading sessions",row)
                    if candidate["status"]=="complete":
                        candidate["window_role"]="historical_complete"
                        speed_pair(candidate,sum_window(by_day,older[:n],f"{n} prior completed trading sessions",row))
                        out.append(candidate)
                        break
    except (ValueError, TypeError, AttributeError):
        pass
    return out

def ici_windows(rows, references, history):
    current = {r["indicator"]: r for r in rows if r.get("indicator") in ("us_equity_flow", "bond_flow") and complete(r)}
    editions = [v for v in references.values() if v.get("schema") in {
        "glt-verified-ici-etf-weekly-extract-v1", "glt-ici-release-snapshot-v1"} and v.get("release_date")]
    fallback = max(editions, key=lambda v: v["release_date"], default=None)
    out = []
    for indicator, key, label in (("us_equity_flow","domestic_equity_etf","ICI domestic equity ETF estimated net issuance"),
                                  ("bond_flow","bond_etf","ICI bond ETF estimated net issuance (taxable and municipal)")):
        dated=[]
        if fallback:
            for r in fallback.get("observations", []):
                end=iso(r.get("week_ended"))
                n=decimal(r.get(key,r.get(indicator)))
                if end and n is not None:
                    dated.append(dict(indicator=indicator, observation_date=end.isoformat(), value=float(n),
                                    unit=fallback["unit"],scope=label,status="estimated",source_url=fallback.get("source_url"),
                                    vintage=fallback["release_date"]))
        row=current.get(indicator)
        auto_history=[]
        if row and row.get("sha256"):
            auto_history=[dict(r,vintage=r["sha256"]) for r in history if r.get("indicator")==indicator
                          and r.get("sha256")==row["sha256"] and r.get("scope")==row.get("scope")
                          and r.get("unit")==row.get("unit") and complete(r)]
            if auto_history:
                row=dict(row,vintage=row["sha256"])
        if dated:
            latest=max(dated,key=lambda r:r["observation_date"])
            # Same-vintage audited extracts permit comparison; never splice them with unlike live editions.
            if row is None or (row.get("observation_date","") < latest["observation_date"]):
                row=latest
            elif (row.get("observation_date")==latest["observation_date"] and decimal(row.get("value"))==decimal(latest.get("value"))):
                # Do not borrow the separate extract; compare against the exact live response only.
                dated=auto_history
            else:
                dated=auto_history
        elif auto_history:
            dated=auto_history
        if row is None:
            continue
        end=iso(row.get("observation_date"))
        if end is None:
            continue
        item=single(row,"1 ICI reporting week",end-timedelta(days=6),end)
        if row.get("vintage"):
            indexed={iso(r["observation_date"]):r for r in dated}
            prior=indexed.get(end-timedelta(days=7))
            if prior:
                speed_pair(item,single(prior,"prior ICI reporting week",end-timedelta(days=13),end-timedelta(days=7)))
            # Four complete consecutive weeks in a single edition, never re-use different vintage.
            for n in (4,):
                dates=[end-timedelta(days=7*i) for i in range(n)]
                if all(d in indexed for d in dates):
                    total=sum(decimal(indexed[d]["value"]) for d in dates)
                    window=single(dict(row,value=float(total)),f"{n} consecutive ICI reporting weeks",end-timedelta(days=7*n-1),end)
                    prior_dates=[end-timedelta(days=7*i) for i in range(n,2*n)]
                    if all(d in indexed for d in prior_dates):
                        total_prior=sum(decimal(indexed[d]["value"]) for d in prior_dates)
                        speed_pair(window,single(dict(row,value=float(total_prior)),f"{n} prior ICI reporting weeks",end-timedelta(days=14*n-1),end-timedelta(days=7*n)))
                    out.append(window)
        out.append(item)
    return out


def asian_daily_windows(latest_rows, history, generated_at=None):
    """Only contiguous candidate sessions, excluding explicitly verified full-day closures.
    An unlisted missing weekday is still missing, never zero or an assumed holiday."""
    out=[]
    for market in ("Hong Kong","South Korea","Mainland China","Taiwan"):
        current=[r for r in latest_rows if r.get("market")==market and complete(r) and r.get("coverage_key")]
        if not current:
            continue
        row=max(current,key=lambda r:r["observation_date"])
        end=iso(row.get("observation_date"))
        if not end:
            continue
        accepted={}
        for r in [*history,*current]:
            d=iso(r.get("observation_date"))
            if (d and d<=end and complete(r) and r.get("market")==market
                and r.get("coverage_key")==row["coverage_key"]
                and r.get("scope")==row.get("scope") and r.get("unit")==row.get("unit")
                and r.get("sha256") and r.get("retrieved_at")):
                accepted[d]=r
        def workdays(n, last=end):
            return asia_sessions(market,last,n)
        expected=end
        if generated_at:
            try:
                now=datetime.fromisoformat(generated_at.replace("Z","+00:00"))
                if now.utcoffset() is not None:
                    expected=asia_sessions(market,now.astimezone(TAIPEI).date()-timedelta(days=1),1)[0]
            except (ValueError,TypeError,AttributeError):
                pass
        def window(days):
            records=[accepted.get(d) for d in days]
            ok=all(records)
            base=dict(row)
            for name in ("purchases","sales","gross_inflow","gross_outflow","reported_subtotal"):
                base.pop(name,None)
            base["value"]=sum((decimal(r["value"]) for r in records),Decimal(0)) if ok else None
            base["status"]=("estimated" if market=="Mainland China" else "reported") if ok else "missing"
            if ok and all(decimal(r.get("purchases")) is not None and decimal(r.get("sales")) is not None for r in records):
                base["purchases"]=sum(decimal(r["purchases"]) for r in records)
                base["sales"]=sum(decimal(r["sales"]) for r in records)
            item=single(base,f"{len(days)} dated trading sessions (gaps not filled)",days[0],days[-1])
            item.update(period_count=len(days),reported_periods=sum(r is not None for r in records),
                        source_vintage=row["coverage_key"], window_role="latest_observed",
                        missing_dates=[d.isoformat() for d,r in zip(days,records) if r is None],
                        calendar_source=CALENDAR_SOURCES[market],
                        calendar_note="Known exchange closures excluded; unverified missing weekdays remain missing",
                        excluded_confirmed_closures=sorted(d for d in CLOSED[market] if days[0].isoformat()<=d<=days[-1].isoformat()),
                        expected_latest_session=expected.isoformat(),
                        evidence=[{"date":d.isoformat(),"sha256":r["sha256"],"retrieved_at":r["retrieved_at"],
                                   "source_url":r.get("source_url")} for d,r in zip(days,records) if r])
            if market=="Taiwan":
                dealers=[r for r in records if r and r.get("foreign_dealer_status")=="reported"
                         and decimal(r.get("foreign_dealer_net")) is not None]
                item["foreign_dealer_reported_periods"]=len(dealers)
                item["foreign_dealer_net"]=float(sum(decimal(r["foreign_dealer_net"]) for r in dealers)) if ok and len(dealers)==len(days) else None
                item["foreign_including_dealers_net"]=item["net_flow"]+item["foreign_dealer_net"] if item["foreign_dealer_net"] is not None else None
            if market=="Mainland China":
                item["is_estimated_proxy"]=True
                item["proxy_method"]=row.get("proxy_method")
            if not ok: item["reason"]="Missing weekday observation; holiday/disclosure not independently established"
            return item
        for n in (1,5,20):
            dates=workdays(2*n,expected)
            item=window(dates[n:]); speed_pair(item,window(dates[:n]))
            item["window_role"]="latest_expected"
            out.append(item)
            if expected>end:
                dates=workdays(2*n,end)
                older=window(dates[n:])
                if older["status"]=="complete":
                    older["window_role"]="historical_complete"
                    speed_pair(older,window(dates[:n]))
                    out.append(older)
    return out

def japan_windows(current,history):
    if not current:
        return []
    row=max(current,key=lambda r:r.get("observation_date",""))
    end=iso(row.get("observation_date"))
    start=iso(row.get("period_start"))
    if start is None or end is None or start>end:
        return []
    indexed={}
    for r in [*history,*current]:
        a,b=iso(r.get("period_start")),iso(r.get("observation_date"))
        if (r.get("market")=="Japan" and a and b and a<=b<=end and (b-a).days<=6
                and a.isocalendar()[:2]==b.isocalendar()[:2] and complete(r)
                and r.get("unit")==row.get("unit") and r.get("scope")==row.get("scope")
                and r.get("sha256") and r.get("retrieved_at")):
            indexed[b-timedelta(days=b.weekday())]=r
    this_week=end-timedelta(days=end.weekday())
    native=single(row,"1 JPX disclosed reporting week",start,end)
    native["source_vintage"]="JPX_TOKYO_NAGOYA_FOREIGN_V1"
    previous=indexed.get(this_week-timedelta(days=7))
    if previous:
        prev=single(previous,"1 prior JPX disclosed reporting week",iso(previous["period_start"]),iso(previous["observation_date"]))
        prev["source_vintage"]=native["source_vintage"]
        speed_pair(native,prev)
    out=[native]
    def aggregate(weeks):
        records=[indexed.get(d) for d in weeks]
        ok=all(records)
        base=dict(row)
        for key in ("purchases","sales","gross_inflow","gross_outflow","reported_subtotal"):
            base.pop(key,None)
        if ok:
            base["value"]=sum(decimal(r["value"]) for r in records)
            base["status"]="reported"
            if all(decimal(r.get("purchases")) is not None and decimal(r.get("sales")) is not None for r in records):
                base["purchases"]=sum(decimal(r["purchases"]) for r in records)
                base["sales"]=sum(decimal(r["sales"]) for r in records)
            a,b=iso(records[0]["period_start"]),iso(records[-1]["observation_date"])
        else:
            base["value"]=None
            base["status"]="missing"
            a,b=weeks[0],weeks[-1]+timedelta(days=4)
        r=single(base,"4 JPX disclosed reporting weeks",a,b)
        r.update(source_vintage="JPX_TOKYO_NAGOYA_FOREIGN_V1",period_count=4,
            reported_periods=sum(x is not None for x in records),missing_dates=[d.isoformat() for d,x in zip(weeks,records) if x is None],
            evidence=[{"start":x["period_start"],"end":x["observation_date"],"sha256":x["sha256"],
                       "retrieved_at":x["retrieved_at"],"source_url":x.get("source_url")} for x in records if x])
        if not ok: r["reason"]="One or more official reporting weeks missing; gaps are not zero"
        return r
    weeks=[this_week-timedelta(days=7*i) for i in reversed(range(8))]
    four=aggregate(weeks[4:]); speed_pair(four,aggregate(weeks[:4])); out.append(four)
    return out

def build_windows(data, references, generated_at, history=None):
    observations=[]
    history=history if isinstance(history,list) else []
    flows=data.get("flows",{})
    rows=flows.get("observations",[])
    btc=[r for r in history if r.get("indicator")=="btc_flow"] or [r for r in rows if r.get("indicator")=="btc_flow"]
    observations.extend(btc_windows(btc,generated_at))
    observations.extend(ici_windows(rows,references,history))
    tw=data.get("official",{}).get("observations",{}).get("TWSE_FOREIGN_NET")
    if tw and (end:=iso(tw.get("observation_date"))):
        observations.append(single(dict(tw,indicator="asia_equity_flow",market="Taiwan",status="reported"),"1 TWSE trading day",end,end))
    japan=[r for r in rows if r.get("indicator")=="asia_equity_flow" and r.get("market")=="Japan"]
    observations.extend(japan_windows(japan,history))
    observations.extend(asian_daily_windows(rows, history,generated_at))
    gold=[r for r in rows if r.get("indicator")=="gold_flow"]
    for ref in references.values():
        if ref.get("schema")=="glt-wgc-verified-coverage-v1":
            gold.append(dict(ref,indicator="gold_flow",frequency="weekly",unit="USD millions",
                value=ref.get("net_flow_usd_millions"),status="reported_estimate",vintage=ref.get("release_date")))
    if gold:
        row=max(gold,key=lambda r:(r.get("observation_date",""), r.get("complete_funds",0) or 0))
        end=iso(row.get("observation_date"))
        if end:
            observations.append(single(row,"WGC 7 natural days ending reported week",end-timedelta(days=6),end,partial=True))
    return {"schema":SCHEMA,"note":"Derived actual-flow evidence only, not pressure, score, or proof of pre-cutoff availability. Divide disclosed net by inclusive calendar days. Gross only as directly disclosed; partial estimates are not complete and no cross-coverage comparison. No currencies are aggregated. Missing is not zero; comparisons require matched coverage, scope, vintage, native period count and equal natural-day span; partial windows not assigned formal daily speed.", "observations":observations}
