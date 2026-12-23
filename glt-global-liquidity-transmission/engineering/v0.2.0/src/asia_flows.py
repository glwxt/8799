"""Asian equity evidence, independent per market; no zero filling or cash-flow inference from turnover."""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

TAIPEI = ZoneInfo("Asia/Taipei")
HKEX = "https://www.hkex.com.hk/eng/csm/DailyStat/data_tab_daily_{day}e.js"
KRX = "https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd"
KRX_PAGE = "https://data.krx.co.kr/contents/MDC/MDI/outerLoader/index.cmd?screenId=MDCSTAT022"
SSE = "https://query.sse.com.cn/commonQuery.do"
SSE_PAGE = "https://www.sse.com.cn/assortment/fund/etf/list/scale/"
NAV = "https://stock.finance.sina.com.cn/fundInfo/view/FundInfo_LSJZ.php?symbol=510300"
FUND = "510300"
MARKETS = ("Hong Kong", "South Korea", "Mainland China")
UA = "Mozilla/5.0 (compatible; GLT research evidence collector/1.0)"
TIMEOUT = 10

def number(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("missing numeric amount")
    try:
        x = Decimal(str(value).strip().replace(",", ""))
    except InvalidOperation as e:
        raise ValueError("invalid amount") from e
    if not x.is_finite():
        raise ValueError("nonfinite amount")
    return x

def plain(x):
    return int(x) if x == x.to_integral_value() else float(x)

def day_value(value):
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y%m%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError("unrecognized observation date")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def fetch(url, params=None, referer=None, post=None):
    if params:
        url += "?" + urlencode(params)
    headers = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    data = None
    if post is not None:
        headers.update({"Content-Type": "application/x-www-form-urlencoded", "Origin": "https://data.krx.co.kr"})
        data = urlencode(post).encode()
    with urlopen(Request(url, data=data, headers=headers), timeout=TIMEOUT) as response:
        original_host = __import__("urllib.parse", fromlist=["urlparse"]).urlparse(url).hostname
        if __import__("urllib.parse", fromlist=["urlparse"]).urlparse(response.geturl()).hostname != original_host:
            raise ValueError("unexpected source redirect")
        raw = response.read(5_000_001)
    if not raw or len(raw) > 5_000_000:
        raise ValueError("empty or oversized response")
    return url, raw

def base(market, day, unit, scope, value, url, raw, **extra):
    return dict(indicator="asia_equity_flow", market=market, observation_date=day.isoformat(),
        frequency="daily", unit=unit, value=plain(value), status="reported", scope=scope,
        source_url=url, sha256=digest(raw), retrieved_at=datetime.now(timezone.utc).isoformat(),
        published_at=None, **extra)

def hk_parse(raw, day):
    txt = raw.decode("utf-8-sig")
    payload = json.loads(txt[txt.index("["):txt.rindex("]")+1])
    channels = {}
    for section in payload:
        market = section.get("market")
        if market not in ("SSE Southbound", "SZSE Southbound"):
            continue
        if day_value(section.get("date")) != day:
            raise ValueError("HKEX returned another date")
        if market in channels:
            raise ValueError("duplicate HKEX market")
        for content in section.get("content", []):
            t = content.get("table", {})
            headings = (t.get("schema") or [[]])[0]
            if not headings or headings[0] != "Total Turnover" or not {"Buy Turnover","Sell Turnover"}.issubset(headings):
                continue
            vals = [cell[0] if isinstance(cell,list) else cell for row in t.get("tr",[]) for cell in row.get("td",[])]
            if len(vals) < len(headings):
                raise ValueError("HKEX incomplete summary")
            a = dict(zip(headings,vals))
            buy, sell, gross = (number(a[k]) for k in ("Buy Turnover","Sell Turnover","Total Turnover"))
            if min(buy,sell,gross) < 0 or abs(buy+sell-gross) > Decimal("0.02"):
                raise ValueError("HKEX gross does not reconcile")
            channels[market] = (buy,sell,gross)
            break
    if set(channels) != {"SSE Southbound","SZSE Southbound"}:
        raise ValueError("HKEX requires both southbound channels")
    buy = sum(x[0] for x in channels.values())
    sell = sum(x[1] for x in channels.values())
    if buy + sell <= 0:
        raise ValueError("HKEX no trading confirmed; not a zero observation")
    return buy, sell, channels

def hong_kong(day, raw_dir):
    url, raw = fetch(HKEX.format(day=day.strftime("%Y%m%d")), referer="https://www.hkex.com.hk/")
    buy, sell, channels = hk_parse(raw, day)
    (raw_dir / ("hkex_"+day.isoformat()+".js")).write_bytes(raw)
    return base("Hong Kong",day,"HKD millions","HKEX Shanghai and Shenzhen Southbound Stock Connect only",buy-sell,url,raw,
        purchases=plain(buy), sales=plain(sell), channel_count=2,
        channels={k:{"buy":plain(v[0]),"sell":plain(v[1]),"gross":plain(v[2])} for k,v in channels.items()},
        source_page="https://www.hkex.com.hk/Mutual-Market/Stock-Connect/Statistics/Daily-Statistics?sc_lang=en",
        coverage_key="HKEX_SSE_SZSE_SOUTHBOUND_V1")

def kr_parse(raw, day):
    p = json.loads(raw)
    rows = p.get("output") or p.get("OutBlock_1")
    if not isinstance(rows,list):
        raise ValueError("KRX response missing investor table")
    vals = {}
    for row in rows:
        label = re.sub(r"\s+","",str(row.get("INVST_TP_NM","")))
        if not label:
            continue
        if label in vals:
            raise ValueError("KRX duplicate investor category")
        for k in ("TRD_DD","BAS_DD"):
            if row.get(k) and day_value(row[k]) != day:
                raise ValueError("KRX date mismatch")
        buy,sell,net=(number(row[k]) for k in ("BID_TRDVAL","ASK_TRDVAL","NETBID_TRDVAL"))
        if min(buy,sell)<0 or buy-sell!=net:
            raise ValueError("KRX amount reconciliation failed")
        vals[label]=(buy,sell,net)
    total=vals.get("전체") or vals.get("합계")
    if not total or total[0]<=0 or total[1]<=0 or total[2]!=0:
        raise ValueError("KRX no confirmed market trading total")
    parts=[vals.get("외국인"),vals.get("기타외국인")]
    if not all(parts):
        raise ValueError("KRX foreign components missing")
    buy,sell,net=(sum(r[i] for r in parts) for i in range(3))
    for k in ("외국인합계","외국인계"):
        if k in vals and vals[k]!=(buy,sell,net):
            raise ValueError("KRX foreign subtotal mismatch")
    return buy,sell,net

def korea(day, raw_dir):
    d=day.strftime("%Y%m%d")
    common={"strtDd":d,"endDd":d,"mktId":"STK","etf":"","etn":"","elw":"","money":"1","locale":"ko_KR","inqTpCd":"1","share":"1","csvxls_isNo":"false"}
    errors=[]
    for bld in ("dbms/MDC_OUT/STAT/standard/MDCSTAT02201_OUT","dbms/MDC/STAT/standard/MDCSTAT02201"):
        try:
            url, raw=fetch(KRX,referer=KRX_PAGE,post=dict(common,bld=bld))
            buy,sell,net=kr_parse(raw,day)
            (raw_dir / ("krx_"+day.isoformat()+".json")).write_bytes(raw)
            return base("South Korea",day,"KRW","KRX KOSPI (STK) stocks; foreign investors plus other foreigners",net,url,raw,
                purchases=plain(buy),sales=plain(sell),source_page=KRX_PAGE,query_date=d,
                request_bld=bld,coverage_key="KRX_STK_FOREIGN_V1")
        except (OSError,ValueError,KeyError,TypeError,UnicodeError) as exc:
            errors.append(f"{bld}: {type(exc).__name__}: {exc}")
    raise ValueError("; ".join(errors))

class NavTables(HTMLParser):
    def __init__(self,text):
        super().__init__(); self.rows=[]; self.row=None; self.cell=None
        self.feed(text)
    def handle_starttag(self,tag,attrs):
        if tag=="tr": self.row=[]
        elif tag in ("td","th") and self.row is not None: self.cell=[]
    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.row is not None and self.cell is not None:
            self.row.append("".join(self.cell).strip()); self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row); self.row=None

def nav_parse(raw):
    try: text=raw.decode("utf-8")
    except UnicodeDecodeError: text=raw.decode("gb18030")
    if FUND not in text or "单位净值" not in text:
        raise ValueError("NAV page identity/header missing")
    rows={}
    for row in NavTables(text).rows:
        if len(row)<3: continue
        try:
            day=day_value(row[0]); nav=number(row[1])
        except ValueError: continue
        if nav<=0: raise ValueError("nonpositive NAV")
        if day in rows and rows[day]!=nav: raise ValueError("conflicting NAV")
        rows[day]=nav
    if len(rows)<2: raise ValueError("insufficient dated NAV history")
    return rows

def shares_parse(raw, day):
    p=json.loads(raw)
    rows=p.get("result") or (p.get("pageHelp") or {}).get("data")
    if not isinstance(rows,list): raise ValueError("SSE ETF share response missing")
    matching=[r for r in rows if str(r.get("SEC_CODE"))==FUND]
    if len(matching)!=1 or day_value(matching[0].get("STAT_DATE"))!=day:
        raise ValueError("SSE fund/date missing or duplicate")
    shares=number(matching[0]["TOT_VOL"])*10000
    if shares<=0: raise ValueError("nonpositive shares")
    return shares

def shares(day, raw_dir):
    params={"isPagination":"true","pageHelp.pageSize":"10000","pageHelp.pageNo":"1","pageHelp.beginPage":"1","pageHelp.cacheSize":"1","pageHelp.endPage":"1","sqlId":"COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L","STAT_DATE":day.isoformat()}
    url,raw=fetch(SSE,params=params,referer="https://www.sse.com.cn/")
    amount=shares_parse(raw,day)
    (raw_dir / ("sse_etf_"+day.isoformat()+".json")).write_bytes(raw)
    return amount,url,raw

def proxy_value(prev_shares, curr_shares, prev_nav, curr_nav):
    if abs(curr_shares/prev_shares-1)>Decimal("0.5") or abs(curr_nav/prev_nav-1)>Decimal("0.2"):
        raise ValueError("possible share split or extraordinary NAV/share change; manual review")
    return (curr_shares-prev_shares)*curr_nav

def mainland(today, raw_dir):
    nav_url, raw_nav = fetch(NAV,referer="https://stock.finance.sina.com.cn/")
    navs=nav_parse(raw_nav)
    days=sorted((d for d in navs if d<today), reverse=True)
    if len(days)<2: raise ValueError("NAV history lacks two prior dated sessions")
    (raw_dir / "510300_nav.html").write_bytes(raw_nav)
    day,previous=days[:2]
    if (today-day).days>7 or (day-previous).days>8:
        raise ValueError("NAV history stale or consecutive sessions not evidenced")
    # Require matching dated exchange share observations; never use stale shares for newer NAV.
    cur, url, raw=shares(day,raw_dir)
    prev, prior_url, prior_raw=shares(previous,raw_dir)
    val=proxy_value(prev,cur,navs[previous],navs[day])
    row=base("Mainland China",day,"CNY",
        "Fixed 510300 Huatai-PineBridge CSI 300 ETF only: estimated net creation/redemption using same-day NAV; not mainland foreign or all A-share flows",
        val,url,raw,source_page=SSE_PAGE,coverage_key="SSE_510300_SHARE_DELTA_NAV_V1",fund_ids=[FUND],
        reported_funds=1,expected_funds=1,proxy_method="(current official shares - previous dated session shares) × same-day unadjusted fund NAV",
        previous_observation_date=previous.isoformat(),current_shares=plain(cur),previous_shares=plain(prev),
        net_share_change=plain(cur-prev),nav=plain(navs[day]),nav_date=day.isoformat(),nav_source_url=nav_url,
        nav_sha256=digest(raw_nav),previous_share_source_url=prior_url,previous_share_sha256=digest(prior_raw))
    row["status"]="estimated"
    return row

def candidate_days(today):
    return [today-timedelta(days=i) for i in range(1,8) if (today-timedelta(days=i)).weekday()<5][:3]

def run_market(name, today, raw_dir):
    errors=[]
    if name=="Mainland China":
        try: return [mainland(today,raw_dir)],errors
        except Exception as exc: return [],[f"{type(exc).__name__}: {exc}"]
    fn=hong_kong if name=="Hong Kong" else korea
    # Newest requested session and two recent candidates; direct requests only, no interpolation.
    seen=[]
    for day in candidate_days(today):
        try: seen.append(fn(day,raw_dir))
        except Exception as exc:
            errors.append(f"{day}: {type(exc).__name__}: {exc}")
    return seen,errors

def collect_asia(start, raw_dir, old_history=()):
    today=start.astimezone(TAIPEI).date()
    observations=[]; errors={}; history={}
    for row in old_history:
        if row.get("market") in MARKETS and row.get("indicator")=="asia_equity_flow" and row.get("status") in ("reported","estimated"):
            try:
                d=day_value(row["observation_date"])
                if today-timedelta(days=120)<=d<today and row.get("coverage_key") and row.get("sha256") and row.get("retrieved_at"):
                    history[(row["market"],row["observation_date"])]=row
            except (ValueError,KeyError): pass
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures={name:pool.submit(run_market,name,today,raw_dir) for name in MARKETS}
        for name in MARKETS:
            rows, issues=futures[name].result()
            if rows:
                latest=max(rows,key=lambda r:r["observation_date"])
                observations.append(latest)
                for r in rows: history[(name,r["observation_date"])]=r
                # An older result is visible but never certified as the newest session.
                expect=candidate_days(today)[0].isoformat()
                if latest["observation_date"]<expect:
                    issues.insert(0,f"latest requested {expect}; newest verified {latest['observation_date']}; check disclosure/holiday")
            else: issues.insert(0,"no new verified observation")
            if issues: errors["asia_"+name.replace(" ","_")]="; ".join(issues)
    return observations,sorted(history.values(),key=lambda r:(r["market"],r["observation_date"])),errors
