"""GLT V2.2 completed-window trading-pressure evidence (not fund flows)."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
import json
import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

UTC = timezone.utc
NY = ZoneInfo("America/New_York")
ETF = {"UUP": 5, "TLT": 8, "SPY": 5, "GLD": 10, "USO": 5}
CALENDAR = "https://www.nyse.com/trade/hours-calendars"
HOLIDAYS = {
    2026: "01-01 01-19 02-16 04-03 05-25 06-19 07-03 09-07 11-26 12-25",
    2027: "01-01 01-18 02-15 03-26 05-31 06-18 07-05 09-06 11-25 12-24",
}
EARLY = {date(2026, 11, 27), date(2026, 12, 24), date(2027, 11, 26)}
BTC_API = "https://api.binance.us/api/v3/klines"
BTC_MARKET = "Binance.US BTC/USD spot only"


def session_close(day):
    if day.year not in HOLIDAYS:
        raise ValueError("NYSE calendar not verified for year")
    if day.weekday() >= 5 or day.strftime("%m-%d") in HOLIDAYS[day.year].split():
        return None
    return datetime.combine(day, time(13 if day in EARLY else 16), NY)


def etf_days(symbol, captured):
    today = captured.astimezone(NY).date()
    eligible = []
    for n in range(24):
        day = today - timedelta(days=n)
        # Stop after enough observations, without querying unnecessary older years.
        if len(eligible) >= max(ETF[symbol] + 1, 9):
            break
        close = session_close(day)
        if close is not None and close + timedelta(minutes=30) <= captured:
            eligible.append(day)
    end = eligible[0]
    if symbol == "TLT":
        start = end - timedelta(days=7)
        window = [d for d in eligible if d >= start]
        prior = next(d for d in eligible if d < start)
    else:
        window, prior = eligible[:ETF[symbol]], eligible[ETF[symbol]]
        start = window[-1]
    return sorted(window), prior, start


def number(x):
    value = Decimal(str(x).replace(",", "").replace("$", "").strip())
    if not value.is_finite():
        raise ValueError("non-finite number")
    return value


def bar(o, h, low, c, v):
    o, h, low, c, v = map(number, (o, h, low, c, v))
    if not (0 < low <= min(o, c) <= max(o, c) <= h and v > 0):
        raise ValueError("invalid OHLC or nonpositive volume")
    return o, h, low, c, v


def get_json(url):
    with urlopen(Request(url, headers={"Accept": "application/json",
                                       "User-Agent": "GLT-Lite-research/2.2"}), timeout=9) as res:
        return json.loads(res.read(2_000_000))


def market_url(symbol, start, end):
    if symbol == "BTC":
        return BTC_API + "?" + urlencode({"symbol": "BTCUSD", "interval": "1d",
              "startTime": int(datetime.combine(start,time(),UTC).timestamp()) * 1000,
              "endTime": int(datetime.combine(end,time(),UTC).timestamp()) * 1000 - 1, "limit": 10})
    return f"https://api.nasdaq.com/api/quote/{symbol}/historical?" + urlencode({
         "assetclass": "etf", "fromdate": start.isoformat(), "todate": end.isoformat(), "limit": 64})


def parse_rows(symbol, payload, required):
    if symbol == "BTC":
        if not isinstance(payload, list):
            raise ValueError("unexpected BTC API reply")
        raw = payload
    else:
        raw = payload["data"]["tradesTable"]["rows"]
    rows, seen = {}, set()
    for row in raw:
        if symbol == "BTC":
            if not isinstance(row,list) or len(row) < 9 or not isinstance(row[0],int):
                raise ValueError("invalid BTC candle shape")
            if row[0] % 86400000 or row[6] != row[0] + 86399999:
                raise ValueError("BTC bar is not a full UTC day")
            day = datetime.fromtimestamp(row[0] // 1000, UTC).date()
            fields = (*row[1:5],row[7])  # quoted-volume USD, not row[5] BTC volume
        else:
            day = datetime.strptime(row["date"], "%m/%d/%Y").date()
            fields = tuple(row.get(k) for k in ("open","high","low","close","volume"))
        if day not in required:
            continue
        if day in seen:
            raise ValueError("duplicate candle date")
        seen.add(day)
        try:
            rows[day] = bar(*fields)
            if symbol != "BTC" and rows[day][4] != rows[day][4].to_integral_value():
                rows.pop(day)
        except (KeyError, InvalidOperation, ValueError, TypeError):
            # Invalid evidence is missing, never replaced with zero or another day.
            continue
    return rows


def yahoo_url(symbol, start, end):
    return "https://query1.finance.yahoo.com/v8/finance/chart/" + quote(symbol, safe="") + "?" + urlencode({
        "period1": int(datetime.combine(start, time(), NY).timestamp()),
        "period2": int(datetime.combine(end + timedelta(days=1), time(), NY).timestamp()),
        "interval": "1d", "includePrePost": "false", "events": "div,splits"})


def parse_yahoo_etf(symbol, payload, required):
    record = payload["chart"]["result"][0]
    meta = record["meta"]
    if (meta.get("symbol") != symbol or meta.get("currency") != "USD" or
            meta.get("instrumentType") != "ETF" or meta.get("exchangeTimezoneName") != "America/New_York"):
        raise ValueError("Yahoo symbol/currency/instrument/timezone mismatch")
    if record.get("events", {}).get("splits"):
        raise ValueError("split in Yahoo window; do not merge or compare")
    timestamps = record["timestamp"]
    q = record["indicators"]["quote"][0]
    rows = {}
    seen = set()
    for i, t in enumerate(timestamps):
        day = datetime.fromtimestamp(t, NY).date()
        if day not in required:
            continue
        if day in seen:
            raise ValueError("duplicate Yahoo date")
        seen.add(day)
        try:
            values = bar(*(q[k][i] for k in ("open", "high", "low", "close", "volume")))
            if values[4] == values[4].to_integral_value():
                rows[day] = values
        except (ValueError, KeyError, TypeError, IndexError, InvalidOperation):
            continue
    return rows


# Additional same-instrument, whole-window historical HTML sources.
# A verified after-close label, exact identity, closing date, integer share volumes,
# and overlap with an existing raw source are mandatory. Never stitch bars.
HTML_SOURCES = ("ChartExchange", "StockAnalysis")
HTML_EXCHANGE = {"TLT": "nasdaq", "UUP": "nyse", "SPY": "nyse", "GLD": "nyse", "USO": "nyse"}


def html_url(symbol, source):
    if source == "ChartExchange":
        return f"https://chartexchange.com/symbol/{HTML_EXCHANGE[symbol]}-{symbol.lower()}/historical"
    if source == "StockAnalysis":
        return f"https://stockanalysis.com/etf/{symbol.lower()}/history/"
    raise ValueError("unknown HTML source")


def get_html(url):
    with urlopen(Request(url, headers={"Accept": "text/html",
                                        "User-Agent": "GLT-Lite-research/2.3"}), timeout=9) as res:
        raw = res.read(3_000_001)
        if len(raw) > 3_000_000:
            raise ValueError("HTML exceeds bounded response")
        if urlparse(res.geturl()).hostname != urlparse(url).hostname:
            raise ValueError("HTML source redirected outside the provider")
        return raw.decode("utf-8", errors="replace"), hashlib.sha256(raw).hexdigest()


class HistoricalHTML(HTMLParser):
    """Collect visible table cells and metadata; never execute scripts."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.tables = []
        self.table = None
        self.row = None
        self.cell = None
        self.hidden = 0
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if self.hidden:
            return
        if tag == "img":
            alt = dict(attrs).get("alt", "")
            if alt:
                self.text.append(alt)
        if tag == "table":
            self.depth += 1
            if self.depth == 1:
                self.table = []
        if self.depth != 1:
            return
        if tag == "tr":
            self.row = []
        elif tag in ("th", "td"):
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden-1)
            return
        if self.hidden:
            return
        if self.depth == 1:
            if tag in ("th", "td") and self.cell is not None and self.row is not None:
                self.row.append(" ".join(" ".join(self.cell).split()))
                self.cell = None
            if tag == "tr" and self.row is not None and self.table is not None:
                if self.row:
                    self.table.append(self.row)
                self.row = None
            if tag == "table" and self.table is not None:
                self.tables.append(self.table)
                self.table = None
        if tag == "table":
            self.depth = max(0, self.depth-1)

    def handle_data(self, data):
        if self.hidden:
            return
        if data.strip():
            self.text.append(data.strip())
            if self.cell is not None and self.depth == 1:
                self.cell.append(data.strip())


def _parse_visible_day(text):
    return datetime.strptime(text, "%b %d, %Y").date()


def parse_html_etf(symbol, source, html, required, started):
    page = HistoricalHTML()
    page.feed(html)
    visible = " ".join(" ".join(page.text).split())
    end = max(required)
    if session_close(end) + timedelta(minutes=30) > started:
        raise ValueError("session not yet eligible")
    # Layout headings and identity are checked on the HTML itself, not just its URL.
    date_pat = r"([A-Z][a-z]{2} \d{1,2}, \d{4})"
    if source == "ChartExchange":
        stock = f"{HTML_EXCHANGE[symbol].upper()} ETF"
        if not re.search(r"\b" + re.escape(symbol) + r" Historical Prices\b", visible, re.I):
            raise ValueError("ChartExchange wrong history ticker")
        if stock not in visible.upper() or not re.search(r"\bUSD\b", visible):
            raise ValueError("ChartExchange ETF/exchange/currency not proven")
        dates = re.findall(r"At Close\s*:?\s*" + date_pat, visible, re.I)
    else:
        exchange = "NASDAQ" if symbol == "TLT" else "NYSEARCA"
        if not re.search(r"\b" + symbol + r" Stock Price History\b", visible, re.I):
            raise ValueError("StockAnalysis wrong history ticker")
        if not re.search(r"\b" + exchange + r"\s*:\s*" + symbol + r"\b", visible, re.I) or not re.search(r"\bUSD\b",visible):
            raise ValueError("StockAnalysis ETF/exchange/currency not proven")
        if "S&P Global Market Intelligence" not in visible:
            raise ValueError("StockAnalysis historical source not identified")
        dates = re.findall(r"At close\s*:?\s*" + date_pat, visible, re.I)
        dates += re.findall(date_pat + r"\s*,?\s*\d{1,2}:\d{2}\s*[AP]M\s*E[DS]T\s*[-–]\s*Market closed", visible, re.I)
    close_dates = [_parse_visible_day(d) for d in dates]
    if not any(end <= d <= started.astimezone(NY).date() for d in close_dates):
        raise ValueError("no dated regular-session close proof for latest required date")
    tables = []
    for table in page.tables:
        for i, row in enumerate(table):
            header = [" ".join(x.lower().split()) for x in row]
            if len(header) != len(set(header)):
                continue
            basic = {"open", "high", "low", "close", "volume"}
            if not basic.issubset(header):
                continue
            if source == "ChartExchange":
                date_columns = [j for j,x in enumerate(header) if re.fullmatch(r"date\s*\(\s*e[ds]t\s*\)", x)]
            else:
                date_columns = [j for j,x in enumerate(header) if x == "date"]
                if "adj. close" not in header and "adj close" not in header:
                    continue
            if len(date_columns) == 1:
                tables.append((table[i+1:], header, date_columns[0]))
    if len(tables) != 1:
        raise ValueError("ambiguous/missing historical OHLCV table")
    raw, header, date_idx = tables[0]
    indices = [header.index(x) for x in ("open","high","low","close","volume")]
    rows, seen = {}, set()
    for row in raw:
        if len(row) != len(header):
            continue
        try:
            day = date.fromisoformat(row[date_idx]) if source == "ChartExchange" else _parse_visible_day(row[date_idx])
        except ValueError:
            continue
        if day not in required:
            continue
        if day in seen:
            raise ValueError("duplicate HTML candle date")
        seen.add(day)
        if "events" in header and re.search(r"split|reverse|\d\s*[:/]\s*\d", row[header.index("events")], re.I):
            raise ValueError("split in HTML window")
        try:
            values = bar(*(row[j] for j in indices))
            if values[4] == values[4].to_integral_value():
                rows[day] = values
        except (ValueError, InvalidOperation, TypeError):
            continue
    if set(rows) != required:
        raise ValueError("missing or invalid complete HTML dates: " + ",".join(str(d) for d in sorted(required-set(rows))))
    return rows


def check_html_overlap(rows, references, required, include_latest=False):
    """Whole HTML window only; existing quotes corroborate, never supply its bars."""
    end, prior = max(required), min(required)
    for reference in references:
        overlap = sorted((required if include_latest else required - {end}) & reference.keys())
        if prior not in overlap or len(overlap) < 2 or (include_latest and set(overlap) != required):
            continue
        ok = True
        for day in overlap:
            a, b = rows[day], reference[day]
            # Reject adjusted/split-like price series and material volume differences.
            if any(abs(x-y) > max(Decimal("0.02"), abs(y)*Decimal("0.005")) for x,y in zip(a[:4],b[:4])):
                ok = False
            if abs(a[4]-b[4]) > b[4]*Decimal("0.15"):
                ok = False
        if ok:
            dates = sorted(required)
            if any(abs(rows[b][3]/rows[a][3]-1) > Decimal("0.25") for a,b in zip(dates,dates[1:])):
                raise ValueError("large price discontinuity; independently verify splits")
            return [str(d) for d in overlap]
    raise ValueError("no sufficient same-instrument price/volume overlap with Nasdaq or Yahoo")


def pressure(symbol, days, prior, rows):
    missing = [d.isoformat() for d in days if d not in rows]
    if missing:
        return {"status": "missing", "reason": "missing or invalid required bars", "missing_dates": missing}
    b = s = gross = alt = Decimal(0)
    previous = rows[prior][3] if prior in rows else None
    have_previous = previous is not None
    flat = []
    for day in days:
        o, h, low, c, v = rows[day]
        notional = v if symbol == "BTC" else v * c
        if h == low:
            flat.append(day.isoformat())
        clv = (2*c - h - low)/(h-low) if h != low else Decimal(0)
        flow = clv * notional
        b += max(Decimal(0), flow)
        s += max(Decimal(0), -flow)
        gross += notional
        if previous is not None:
            alt += ((c > previous) - (c < previous)) * notional
        previous = c
    net = b - s
    return {"status": "complete", "buy_pressure_usd": float(b), "sell_pressure_usd": float(s),
            "net_pressure_usd": float(net), "turnover_notional_usd": float(gross),
            "second_proxy_usd": float(alt) if have_previous else None,
            "second_proxy_missing_reason": None if have_previous else "no prior close",
            "proxy_sign_conflict": have_previous and net * alt < 0, "flat_range_dates": flat,
            "last_close": float(rows[days[-1]][3]), "historical_percentile": None, "trend_7": None, "turnover_speed": None}


def collect(symbol, started):
    result = {"asset": symbol, "window": "3 UTC days" if symbol == "BTC" else
              ("8 calendar days" if symbol == "TLT" else f"{ETF[symbol]} trading sessions"),
              "source_scope": BTC_MARKET if symbol == "BTC" else "Nasdaq historical ETF OHLC and share volume",
              "volume_basis": "source USD notional" if symbol == "BTC" else "unadjusted close × whole shares",
              "source_published_at": None}
    try:
        if symbol == "BTC":
            end = started.date() - timedelta(days=1)
            start = end - timedelta(days=2)
            days = [start + timedelta(days=n) for n in range(3)]
            prior = start - timedelta(days=1)
            end_time = datetime.combine(end + timedelta(days=1), time(), UTC)
        else:
            days, prior, start = etf_days(symbol, started)
            end = days[-1]
            end_time = session_close(end)
        url = market_url(symbol, prior, end + timedelta(days=1) if symbol == "BTC" else end)
        result.update({"window_start": start.isoformat(), "window_end": end.isoformat(),
                       "last_session_close": end_time.isoformat(), "required_bar_count": len(days),
                       "source_url": url})
        required = set(days + [prior])
        reference_rows = []
        try:
            data = get_json(url)
            result["retrieved_at"] = datetime.now(UTC).isoformat()
            rows = parse_rows(symbol, data, required)
            reference_rows.append(rows)
            result.update(pressure(symbol, days, prior, rows))
        except (OSError, ValueError, KeyError, TypeError, IndexError, InvalidOperation) as exc:
            result.update({"status": "missing", "reason": f"{type(exc).__name__}: {exc}"[:250]})
        if symbol != "BTC" and result["status"] != "complete":
            # Never splice providers; the entire required window must be present in one source.
            result["primary_failure"] = {"source_url": url, "reason": result.get("reason"),
                                         "missing_dates": result.get("missing_dates")}
            fallback = yahoo_url(symbol, prior, end)
            result["fallback_source_url"] = fallback
            try:
                payload = get_json(fallback)
                candidate = parse_yahoo_etf(symbol, payload, required)
                reference_rows.append(candidate)
                computed = pressure(symbol, days, prior, candidate)
                if computed["status"] == "complete":
                    result.pop("reason", None)
                    result.pop("missing_dates", None)
                    result.update(computed, source_url=fallback,
                                  source_scope="Yahoo Finance historical ETF quote OHLC and share volume; no reported split in window",
                                  volume_basis="provider quote close × whole shares; no adjusted-close series",
                                  retrieved_at=datetime.now(UTC).isoformat())
                else:
                    result["fallback_failure"] = computed
            except (OSError, ValueError, KeyError, TypeError, IndexError, InvalidOperation) as exc:
                result["fallback_failure"] = {"reason": f"{type(exc).__name__}: {exc}"[:250]}

        if symbol != "BTC" and result["status"] != "complete":
            result["html_fallback_attempts"] = []
            parsed_html = []
            for source in HTML_SOURCES:
                candidate_url = html_url(symbol, source)
                audit = {"source": source, "source_url": candidate_url}
                result["html_fallback_attempts"].append(audit)
                try:
                    html, digest = get_html(candidate_url)
                    audit.update(retrieved_at=datetime.now(UTC).isoformat(), sha256=digest)
                    candidate = parse_html_etf(symbol, source, html, required, started)
                    audit.update(status="complete_unconfirmed")
                    parsed_html.append((source, candidate_url, candidate, audit))
                    try:
                        overlap = check_html_overlap(candidate, reference_rows, required)
                        chosen = (source, candidate_url, candidate, audit)
                        method = "Nasdaq/Yahoo historical overlap"
                    except ValueError:
                        if len(parsed_html) != 2:
                            raise
                        # If two original interfaces are entirely unavailable, use
                        # two independent, complete alternative windows. Select only
                        # one provider and ensure even the latest bar corroborates.
                        first = parsed_html[0]
                        overlap = check_html_overlap(first[2], [candidate], required, include_latest=True)
                        chosen = first
                        method = "two complete HTML providers, including latest session"
                        audit.update(status="corroborating_complete", overlap_dates=overlap)
                    source, candidate_url, candidate, selected_audit = chosen
                    computed = pressure(symbol, days, prior, candidate)
                    if computed["status"] != "complete":
                        raise ValueError("incomplete computed window")
                    selected_audit.update(status="complete", overlap_dates=overlap, verification_method=method)
                    selected_audit.pop("reason", None)
                    result.pop("reason", None)
                    result.pop("missing_dates", None)
                    result.update(computed, source_url=candidate_url,
                                  source_scope=f"{source} historical ETF OHLC and share volume; entire provider window, split/overlap checked",
                                  volume_basis="provider close (not dividend-adjusted series) × whole shares",
                                  retrieved_at=selected_audit["retrieved_at"],
                                  fallback_verified_overlap_dates=overlap,
                                  fallback_verification_method=method,
                                  fallback_page_sha256=selected_audit["sha256"],
                                  fallback_bars=[{"date":str(d),"open":str(v[0]),"high":str(v[1]),"low":str(v[2]),"close":str(v[3]),"volume":str(v[4])}
                                                 for d,v in sorted(candidate.items())])
                    break
                except (OSError, ValueError, KeyError, TypeError, IndexError, InvalidOperation) as exc:
                    audit.update(status="missing", reason=f"{type(exc).__name__}: {exc}"[:250])
    except (OSError, ValueError, KeyError, TypeError, IndexError, InvalidOperation) as exc:
        result.update({"status": "missing", "reason": f"{type(exc).__name__}: {exc}"[:250]})
    return result


def collect_dxy(started):
    symbol = "DX-Y.NYB"
    local = started.astimezone(NY)
    end = local.date() if local.hour >= 18 else local.date() - timedelta(days=1)
    url = yahoo_url(symbol, end - timedelta(days=10), end)
    out = {"indicator": "dxy", "symbol": symbol, "source_url": url,
           "scope": "Yahoo Finance US Dollar Index historical quote (not UUP)", "unit": "index points"}
    try:
        record = get_json(url)["chart"]["result"][0]
        meta = record["meta"]
        if meta.get("symbol") != symbol or meta.get("exchangeTimezoneName") != "America/New_York":
            raise ValueError("DXY symbol/timezone mismatch")
        pairs = zip(record["timestamp"], record["indicators"]["quote"][0]["close"])
        valid = []
        for t, c in pairs:
            day = datetime.fromtimestamp(t, NY).date()
            if day > end or c is None:
                continue
            value = number(c)
            if value > 0:
                valid.append((day, value))
        if not valid:
            raise ValueError("no completed DXY session")
        day, value = max(valid)
        out.update(status="reported", observation_date=day.isoformat(), value=float(value),
                   retrieved_at=datetime.now(UTC).isoformat())
    except (OSError, ValueError, KeyError, TypeError, IndexError, InvalidOperation) as exc:
        out.update(status="missing", reason=f"{type(exc).__name__}: {exc}"[:250])
    return out


def select_dxy(current, candidates, now):
    """Retain the newest verified observation, not the newest retrieval attempt."""
    end = now.astimezone(NY)
    end = end.date() if end.hour >= 18 else end.date() - timedelta(days=1)

    def key(row):
        try:
            if (row.get("indicator") != "dxy" or row.get("symbol") != "DX-Y.NYB"
                    or row.get("status") != "reported" or row.get("unit") != "index points"
                    or not row.get("source_url") or number(row["value"]) <= 0):
                return None
            day = date.fromisoformat(row["observation_date"])
            retrieved = datetime.fromisoformat(row["retrieved_at"])
            if retrieved.utcoffset() is None or retrieved > now or day > end:
                return None
            if row.get("evidence_available_by_utc"):
                available = datetime.fromisoformat(row["evidence_available_by_utc"])
                if available.utcoffset() is None or available > now or available < retrieved:
                    return None
            return day, retrieved
        except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
            return None

    valid = [(key(r), i, r) for i,r in enumerate([*candidates, current]) if isinstance(r,dict)]
    valid = [(k,i,r) for k,i,r in valid if k is not None]
    if not valid:
        return {**{k:current.get(k) for k in ("indicator","symbol","source_url","scope","unit")},
                "status":"missing", "selection_status":"missing",
                "selection_reason":"No dated, valid DXY quote"}
    _, _, best = max(valid, key=lambda item: (item[0],item[1]))
    if best is current:
        return dict(best, selection_status="newly_retrieved")
    retained = {k:v for k,v in best.items() if k not in {"selection_status","selection_reason"}}
    retained.update(selection_status="carried_forward",
                    selection_reason="Latest retrieval missing or returned an older observation; retain original date and retrieval time")
    return retained


def dxy_history(output):
    """Use previous raw file and independently pinned dated fallback evidence."""
    candidates = []
    try:
        previous = json.loads(output.read_text(encoding="utf-8"))
        candidates.append(previous.get("market_references", {}).get("DXY"))
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    for path in sorted(output.parent.glob("dxy_verified_*.json")):
        try:
            seed = json.loads(path.read_text(encoding="utf-8"))
            if seed.get("schema") == "glt-dxy-verified-observation-v1" and seed.get("packet_commit_sha") and seed.get("available_by_utc"):
                candidates.append(dict(seed["observation"], evidence_packet_sha=seed["packet_commit_sha"],
                                       evidence_available_by_utc=seed["available_by_utc"]))
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            continue
    return candidates


def batch(started):
    with ThreadPoolExecutor(max_workers=6) as pool:
        dxy_future = pool.submit(collect_dxy, started)
        rows = list(pool.map(lambda symbol: collect(symbol, started), (*ETF, "BTC")))
        dxy = dxy_future.result()
    return {"schema": "glt-v2.2-pressure-v1", "started_at": started.isoformat(),
            "finished_at": datetime.now(UTC).isoformat(), "calendar_source": CALENDAR,
            "is_actual_fund_flow": False, "complete_count_at_collection": sum(r["status"] == "complete" for r in rows),
            "auxiliary_note": "Historical percentile, seven-window trend and AUM/market-cap turnover speed not yet verified.",
            "market_references": {"DXY": dxy}, "observations": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    candidates = dxy_history(args.output)
    result = batch(datetime.now(UTC))
    attempt = result["market_references"]["DXY"]
    result["market_references"]["DXY_latest_attempt"] = attempt
    result["market_references"]["DXY"] = select_dxy(attempt, candidates, datetime.now(UTC))
    target = args.output.with_suffix(".json.tmp")
    target.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")
    target.replace(args.output)
    print(json.dumps({"complete_count": result["complete_count_at_collection"],
                      "statuses": {r["asset"]: r["status"] for r in result["observations"]}}))


if __name__ == "__main__":
    main()
