"""Stage BTC, ICI, JPX and WGC net-flow evidence for GLT research reports."""

import argparse
import hashlib
import json
import re
import subprocess
from io import BytesIO
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from asia_flows import collect_asia, COVERAGE, SCOPES, HISTORY_DAYS, valid_history

BTC = "https://farside.co.uk/bitcoin-etf-flow-all-data/"
ICI = "https://www.ici.org/research/stats/etf_flows"
ICI_GLOBAL = "https://www.iciglobal.org/research/stats/etf_flows"
JPX = "https://www.jpx.co.jp/english/markets/statistics-equities/investor-type/"
WGC_INDEX = "https://www.gold.org/goldhub/gold-focus/author/weekly-markets-monitor"


class Tables(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.tables = []
        self.links = []
        self.table = self.row = self.cell = None
        self.depth = 0
        self.feed(raw.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
        if tag == "table":
            self.depth += 1
            if self.depth == 1:
                self.table = []
        elif self.depth == 1 and tag == "tr":
            self.row = []
        elif self.depth == 1 and self.row is not None and tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.depth == 1 and self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.depth == 1 and tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif self.depth == 1 and tag == "tr" and self.row is not None:
            if self.row:
                self.table.append(self.row)
            self.row = None
        if tag == "table" and self.depth:
            if self.depth == 1:
                self.tables.append(self.table)
                self.table = self.row = self.cell = None
            self.depth -= 1


def amount(cell):
    cell = cell.replace(",", "")
    if cell.startswith("(") and cell.endswith(")"):
        cell = "-" + cell[1:-1]
    value = Decimal(cell)
    if not value.is_finite():
        raise ValueError("Non-finite flow amount")
    return value


def bitcoin(tables, today, history=None):
    table = next(t for t in tables if t and t[0][0] == "Date" and t[0][-1] == "Total")
    funds = table[0][1:-1]
    if "IBIT" not in funds or "FBTC" not in funds or len(set(funds)) != len(funds):
        raise ValueError("Unexpected Farside fund headers")
    rows = {}
    for cells in table[1:]:
        try:
            day = datetime.strptime(cells[0], "%d %b %Y").date()
        except ValueError:
            continue
        if day > today:
            continue
        if len(cells) != len(funds) + 2 or day in rows:
            raise ValueError("Malformed or duplicate Farside date row")
        reports = [amount(cell) for cell in cells[1:-1] if cell not in ("", "-", "–", "—")]
        complete = len(reports) == len(funds)
        total = amount(cells[-1]) if complete else None
        if complete and abs(total - sum(reports)) > Decimal("0.05") * (len(funds) + 1):
            raise ValueError("Farside total does not reconcile within rounding tolerance")
        rows[day] = {
            "indicator": "btc_flow", "observation_date": day.isoformat(),
            "frequency": "daily", "unit": "USD millions",
            "value": float(total) if complete else None, "reported_funds": len(reports),
            "reported_subtotal": float(sum(reports)) if reports and not complete else None,
            "expected_funds": len(funds), "fund_ids": funds, "status": "complete" if complete else "missing_funds",
            "scope": "US spot bitcoin ETFs covered by Farside",
        }
    latest = max(rows)
    if history is not None:
        history.extend(rows[day] for day in sorted(rows) if day >= latest - timedelta(days=85))
    complete_dates = [day for day, row in rows.items() if row["status"] == "complete"]
    selected = {latest}
    if complete_dates:
        selected.add(max(complete_dates))
    return [rows[day] for day in sorted(selected)]


def issuance(tables, today, history=None):
    table = next(t for t in tables if {"Domestic", "World", "Bond", "Taxable", "Municipal"}
                 <= {row[0] for row in t})
    labels = {row[0]: row for row in table}
    day = datetime.strptime(table[0][1], "%m/%d/%Y").date()
    if day > today:
        raise ValueError("ICI date is after collection cutoff")
    values = {name: amount(labels[name][1])
              for name in ("Equity", "Domestic", "World", "Bond", "Taxable", "Municipal")}
    if (abs(values["Equity"] - values["Domestic"] - values["World"]) > 2
            or abs(values["Bond"] - values["Taxable"] - values["Municipal"]) > 2):
        raise ValueError("ICI totals do not reconcile within rounding tolerance")
    latest = issuance_rows(day, values)
    if history is not None:
        for i, label in enumerate(table[0][1:], start=1):
            try:
                past = datetime.strptime(label, "%m/%d/%Y").date()
                if past > today:
                    continue
                here = {name: amount(labels[name][i]) for name in values}
                if (abs(here["Equity"] - here["Domestic"] - here["World"]) > 2
                        or abs(here["Bond"] - here["Taxable"] - here["Municipal"]) > 2):
                    continue
                history.extend(issuance_rows(past, here))
            except (ValueError, KeyError, IndexError, ArithmeticError):
                continue
    return latest


def issuance_rows(day, values):
    return [
        {"indicator": key, "observation_date": day.isoformat(),
         "period_start": (day - timedelta(days=6)).isoformat(), "frequency": "weekly",
         "unit": "USD millions", "value": float(values[name]), "status": "estimated",
         "scope": scope}
        for key, name, scope in (
            ("us_equity_flow", "Domestic", "ICI domestic equity ETF estimated net issuance"),
            ("bond_flow", "Bond", "ICI bond ETF estimated net issuance (taxable and municipal)"),
        )
    ]


def workbook_issuance(raw, today, history=None):
    import xlrd

    try:
        sheet = xlrd.open_workbook(file_contents=raw).sheet_by_name("Weekly ETF Public Report")
    except xlrd.XLRDError as error:
        raise ValueError("Unexpected ICI workbook") from error
    labels = {(4, 3): "Equity", (5, 5): "Domestic", (5, 7): "World",
              (4, 11): "Bond", (5, 13): "Taxable", (5, 15): "Municipal"}
    if any(sheet.cell_value(*cell) != name for cell, name in labels.items()):
        raise ValueError("Unexpected ICI workbook columns")
    weekly = False
    dates = {}
    for row in range(6, sheet.nrows):
        label = str(sheet.cell_value(row, 0)).strip()
        if label.lower() == "estimated weekly net issuance":
            weekly = True
        if not weekly:
            continue
        try:
            day = datetime.strptime(label, "%m/%d/%Y").date()
        except ValueError:
            continue
        if day <= today:
            dates[day] = row
    day = max(dates)
    values = {name: amount(str(sheet.cell_value(dates[day], col)))
              for (_, col), name in labels.items()}
    if (abs(values["Equity"] - values["Domestic"] - values["World"]) > 2
            or abs(values["Bond"] - values["Taxable"] - values["Municipal"]) > 2):
        raise ValueError("ICI workbook totals do not reconcile")
    latest = issuance_rows(day, values)
    if history is not None:
        for past in sorted(dates, reverse=True)[:12]:
            try:
                here = {name: amount(str(sheet.cell_value(dates[past], col))) for (_, col), name in labels.items()}
                if (abs(here["Equity"] - here["Domestic"] - here["World"]) > 2
                        or abs(here["Bond"] - here["Taxable"] - here["Municipal"]) > 2):
                    continue
                history.extend(issuance_rows(past, here))
            except (ValueError, KeyError, IndexError, ArithmeticError):
                continue
    return latest


def download(url):
    req = Request(url, headers={"User-Agent": "GLT research evidence collector"})
    with urlopen(req, timeout=18) as response:
        raw = response.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError("Evidence response too large")
    return raw


def jpx_workbook(raw, start, end):
    from openpyxl import load_workbook

    book = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    try:
        sheet = next(s for s in book if "Stocks by Investor" in s.title)
        rows = iter(sheet.values)
        headers = [next(rows) for _ in range(7)]
        column = next(i for i, label in enumerate(headers[3])
                      if isinstance(label, str) and "Foreigners" in label)
        # The "Foreigners" header spans two four-column investor groups.
        # T:W alone is foreign institutions, not the Tokyo/Nagoya foreign total.
        group_count = 2
        for i, group in enumerate(("Institutions", "Individuals")):
            group_col = column + 4 * i
            if (group not in str(headers[4][group_col])
                    or not all(label in str(headers[6][group_col + j])
                               for j, label in enumerate(("Sales", "Purchases", "Balance", "Total")))):
                raise ValueError("JPX foreign investor subgroup columns changed")
        if "1,000 yen" not in str(headers[6][2]):
            raise ValueError("JPX source unit changed")
        market = None
        for row in rows:
            if row[1]:
                market = " ".join(str(row[1]).split())
            if not market or "Tokyo & Nagoya Markets" not in market or "Value" not in str(row[2]):
                continue
            breakdown = {}
            for i, group in enumerate(("institutions", "individuals")):
                group_col = column + 4 * i
                sales, purchases, balance, turnover = row[group_col:group_col + 4]
                values = (sales, purchases, balance, turnover)
                if any(v is None or v in ("", "-", "–", "—") for v in values):
                    breakdown[group] = None
                    continue
                if any(type(v) is not int for v in values):
                    raise ValueError("Unexpected JPX value cell")
                if min(sales, purchases) < 0 or purchases - sales != balance or sales + purchases != turnover:
                    raise ValueError("JPX foreign investor subgroup gross/net mismatch")
                breakdown[group] = {"sales": sales * 1000, "purchases": purchases * 1000,
                                    "net": balance * 1000}
            complete = len(breakdown) == group_count and all(v is not None for v in breakdown.values())
            totals = {key: sum(v[key] for v in breakdown.values()) if complete else None
                      for key in ("sales", "purchases", "net")}
            return {
                "indicator": "asia_equity_flow", "observation_date": end.isoformat(),
                "period_start": start.isoformat(), "frequency": "weekly",
                "unit": "JPY", "value": totals["net"],
                "status": "reported" if complete else "missing",
                "scope": "JPX Tokyo and Nagoya markets aggregate, foreign institutions and individuals",
                "sales": totals["sales"], "purchases": totals["purchases"],
                "foreign_investor_breakdown_jpy": breakdown,
                "market": "Japan", "published_at": None, "index_url": JPX,
            }
    finally:
        book.close()
    raise ValueError("JPX Tokyo and Nagoya value row not found")


def collect_jpx(started_at, raw_dir, prior_history=(), history_out=None, errors_out=None):
    from zipfile import BadZipFile

    index = download(JPX)
    (raw_dir / "jpx_index.html").write_bytes(index)
    pattern = re.compile(r"/english/markets/statistics-equities/investor-type/"
                         r"[a-zA-Z0-9-]+/stock_1_w_(\d{8})_(\d{8})\.xlsx")
    today = started_at.astimezone(ZoneInfo("Asia/Tokyo")).date()
    candidates = []
    for href in Tables(index).links:
        match = pattern.fullmatch(href)
        if match:
            start, end = (datetime.strptime(part, "%Y%m%d").date() for part in match.groups())
            if start <= end <= today and (end - start).days <= 6:
                candidates.append((end, start, href))
    if not candidates:
        raise ValueError("No dated JPX weekly workbook link")
    def collect(candidate):
        end,start,href=candidate
        url=urljoin(JPX,href)
        raw=download(url)
        (raw_dir / ("jpx_"+end.isoformat()+".xlsx")).write_bytes(raw)
        return url,raw,jpx_workbook(raw,start,end)
    if history_out is None:
        try:
            return collect(max(candidates))
        except BadZipFile as error:
            raise ValueError("Invalid JPX workbook") from error
    # Each workbook is a distinct weekly official vintage. Keep exact period and per-file hash.
    previous={r.get("observation_date"):r for r in prior_history if valid_jpx_history(r,today)}
    latest=max(candidates)
    # Always re-read latest listed period; recover missing visible weekly reports with a bounded effort.
    wanted=[latest]+[c for c in sorted(set(candidates),reverse=True) if c!=latest and c[0].isoformat() not in previous][:7]
    newest=None
    for candidate in wanted:
        try:
            url, raw, row = collect(candidate)
            if row["status"]!="reported":
                raise ValueError("foreign investor categories incomplete")
            row=dict(row,source_url=url,sha256=hashlib.sha256(raw).hexdigest(),retrieved_at=datetime.now(timezone.utc).isoformat(),
                     coverage_key="JPX_TOKYO_NAGOYA_FOREIGN_V1")
            previous[row["observation_date"]]=row
            if candidate==latest: newest=(url,raw,row)
        except (OSError,ValueError,KeyError,TypeError,StopIteration,BadZipFile,ImportError) as exc:
            if errors_out is not None: errors_out.append(f"{candidate[0]}: {type(exc).__name__}: {exc}")
    history_out.extend(sorted(previous.values(),key=lambda r:r["observation_date"]))
    if newest is None:
        raise ValueError("latest listed JPX workbook did not yield a complete observation")
    return newest

def valid_jpx_history(row,today):
    try:
        start=date.fromisoformat(row["period_start"])
        end=date.fromisoformat(row["observation_date"])
        t=datetime.fromisoformat(row["retrieved_at"].replace("Z","+00:00"))
        return (row.get("indicator")=="asia_equity_flow" and row.get("market")=="Japan"
            and row.get("status")=="reported" and row.get("unit")=="JPY"
            and row.get("scope")=="JPX Tokyo and Nagoya markets aggregate, foreign institutions and individuals"
            and today-timedelta(days=HISTORY_DAYS)<=start<=end<=today and (end-start).days<=6
            and t.utcoffset() is not None and re.fullmatch(r"[0-9a-f]{64}",row.get("sha256",""))
            and bool(row.get("source_url")) and all(type(row[k]) is int for k in ("value","sales","purchases"))
            and min(row["sales"],row["purchases"])>=0 and row["purchases"]-row["sales"]==row["value"])
    except (ValueError,KeyError,TypeError,AttributeError): return False


def gold_pdf_observation(pdf, started_at, published_at):
    extracted = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True,
                               capture_output=True, text=True, timeout=25).stdout
    pages = [i for i, page in enumerate(extracted.split("\f"), 1)
             if re.search(r"^\s*Weekly ETF Flows\s*$", page, re.MULTILINE | re.IGNORECASE)]
    if len(pages) != 1:
        raise ValueError("WGC weekly ETF flow page could not be uniquely located")
    page = str(pages[0])
    prefix = pdf.with_suffix("")
    subprocess.run(["pdftoppm", "-f", page, "-l", page, "-r", "245", "-png",
                    "-singlefile", str(pdf), str(prefix)], check=True,
                   capture_output=True, timeout=30)
    try:
        ocr = subprocess.run(["tesseract", str(prefix.with_suffix(".png")), "stdout",
                              "--psm", "6"], check=True, capture_output=True,
                             text=True, timeout=30).stdout
    finally:
        prefix.with_suffix(".png").unlink(missing_ok=True)
    (pdf.parent / "wgc_weekly_ocr.txt").write_text(ocr, encoding="utf-8")
    return parse_wgc_ocr(ocr, started_at, published_at, int(page))


def parse_wgc_ocr(ocr, started_at, published_at, page):
    if not re.search(r"Fund\s+Flows", ocr, re.IGNORECASE):
        raise ValueError("WGC weekly flow column not found")
    number = r"([+-]?\d[\d,]*\.\d)"
    pattern = rf"^Total\s+{number}\s+{number}\s+{number}(?=\s)"
    total = re.search(pattern, ocr, re.MULTILINE)
    inflow = re.search(rf"^Global inflows\s*/\s*Positive Demand\s+{number}", ocr, re.MULTILINE)
    # A light unary minus in this row is sometimes read as '~' by Tesseract.
    # The semantic Negative Demand label and reconciliation below guard OCR sign loss.
    outflow = re.search(r"^Global outflows\s*/\s*Negative Demand\s+([+\-−–~]?\d[\d,]*\.\d)(?=\s)",
                        ocr, re.MULTILINE)
    period = re.search(r"Week ending\s+(\d{1,2} [A-Za-z]+,\s*\d{4})", ocr)
    if not all((total, inflow, outflow, period)):
        raise ValueError("WGC weekly total, gross flows or period not readable")
    net = amount(total[2])
    gross_in = amount(inflow[1])
    # Negative Demand is semantically an outflow magnitude. A faint printed minus
    # may be lost by OCR (confirmed on the 2026-12-18 report). A visibly positive
    # sign contradicts the label and is rejected; unsigned magnitude is permitted
    # only with the same net/gross reconciliation below.
    if outflow[1].startswith("+"):
        raise ValueError("WGC reported total failed gross-flow reconciliation: Negative Demand has contradictory positive sign")
    gross_out = -abs(amount(re.sub(r"^[−–~]", "-", outflow[1])))
    reconciled = gross_in + gross_out
    if (gross_in < 0 or gross_out > 0 or abs(abs(reconciled) - abs(net)) > Decimal("0.2")
            or (net < 0 and reconciled >= 0) or (total[2].startswith("+") and reconciled < 0)):
        raise ValueError("WGC reported total failed gross-flow reconciliation")
    # OCR can drop a leading minus; the independently reported gross flows restore it.
    net = abs(net).copy_sign(reconciled)
    end = datetime.strptime(period[1], "%d %B, %Y").date()
    if not end <= published_at.date() <= end + timedelta(days=9) or published_at > started_at:
        raise ValueError("WGC dates failed observation and publication validation")
    coverage = re.search(r"\b\d+\s*\((\d{1,3})%\).*?\b\d+\s*\((\d{1,3})%\)", ocr)
    pct = int(coverage[1]) if coverage and int(coverage[1]) + int(coverage[2]) == 100 else None
    return {
        "indicator": "gold_flow", "observation_date": end.isoformat(),
        "frequency": "weekly", "unit": "USD millions", "value": float(net),
        "status": "reported_estimate", "scope": "WGC global physically backed gold ETF flow estimate",
        "published_at": published_at.isoformat(), "source_page": int(page),
        "reported_complete_funds_pct": pct, "gross_inflow": float(gross_in), "gross_outflow": float(-gross_out),
        "extraction": "OCR checked against gross flows; Negative Demand magnitude sign normalized only under reconciliation",
        "outflow_sign_in_ocr": "unsigned" if outflow[1][0].isdigit() else "negative",
    }


def collect_wgc(started_at, raw_dir):
    index = download(WGC_INDEX)
    (raw_dir / "wgc_index.html").write_bytes(index)
    release_pattern = re.compile(r"/goldhub/gold-focus/\d{4}/\d{2}/weekly-markets-monitor[-a-z0-9]+")
    releases = list(dict.fromkeys(link for link in Tables(index).links if release_pattern.fullmatch(link)))
    candidates = []
    for link in releases[:3]:
        url = urljoin(WGC_INDEX, link)
        raw = download(url)
        stamp = re.search(rb'"datePublished"\s*:\s*"([^"]+)"', raw)
        if not stamp:
            continue
        published = datetime.fromisoformat(stamp[1].decode().replace("Z", "+00:00"))
        if published.tzinfo is not None and published <= started_at:
            candidates.append((published, url, raw))
    if not candidates:
        raise ValueError("No published WGC weekly release with timestamp")
    published, release_url, html = max(candidates, key=lambda item: item[0])
    (raw_dir / "wgc_release.html").write_bytes(html)
    pdf_links = [link for link in Tables(html).links
                 if re.fullmatch(r"/download/file/\d+/WMM[^/]+\.pdf", link, re.IGNORECASE)]
    if len(set(pdf_links)) != 1:
        raise ValueError("WGC weekly release PDF could not be uniquely located")
    url = urljoin(WGC_INDEX, pdf_links[0])
    raw = download(url)
    pdf = raw_dir / "wgc_weekly.pdf"
    pdf.write_bytes(raw)
    row = gold_pdf_observation(pdf, started_at, published)
    row["release_url"] = release_url
    return url, raw, row


def collect_ici(today, raw_dir):
    """Try publisher routes only; each must parse as the exact ETF-only report."""
    failures = {}
    candidates = []
    for url, basename, is_workbook in (
        (ICI, "ici.html", False),
        (ICI_GLOBAL, "ici_global.html", False),
        (f"https://www.ici.org/etf_flows_data_{today.year}.xls", "ici.xls", True),
        (f"https://www.iciglobal.org/etf_flows_data_{today.year}.xls", "ici_global.xls", True),
    ):
        try:
            raw = download(url)
            parsed = workbook_issuance(raw, today) if is_workbook else issuance(Tables(raw).tables, today)
            (raw_dir / basename).write_bytes(raw)
            seen = datetime.now(timezone.utc).isoformat()
            batch = (max(row["observation_date"] for row in parsed), url, raw, parsed, seen)
            # At 10 calendar days the scheduled weekly update is already overdue;
            # try other official formats in case this response is an older cache.
            if (today - datetime.fromisoformat(batch[0]).date()).days < 10:
                return batch, failures
            candidates.append(batch)
        except (OSError, ValueError, KeyError, IndexError, StopIteration, ArithmeticError, ImportError) as error:
            failures[url] = f"{type(error).__name__}: {error}"
    if not candidates:
        return None, failures
    latest = max(x[0] for x in candidates)
    same_period = [x for x in candidates if x[0] == latest]
    signatures = {tuple((r["indicator"], r["value"]) for r in x[3]) for x in same_period}
    if len(signatures) > 1:
        failures["same_period_check"] = "Official routes disagree for the same week; no data staged."
        return None, failures
    return same_period[0], failures


def previous_wgc_rows(output):
    """Only reuse already verified timestamps, not older generic retrieval times."""
    try:
        rows = json.loads(output.read_text(encoding="utf-8")).get("wgc_recent_verified_versions", [])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []
    required = {"indicator", "observation_date", "sha256", "pdf_first_verified_at"}
    return ([row for row in rows if isinstance(row, dict) and required <= row.keys()][:8]
            if isinstance(rows, list) else [])


def wgc_vintage_metadata(observation, raw, verified_at, previous):
    """A publisher's article timestamp is not this PDF version's first availability."""
    digest = hashlib.sha256(raw).hexdigest()
    first_verified = verified_at
    for row in previous:
        if (not isinstance(row, dict) or row.get("indicator") != "gold_flow"
                or row.get("observation_date") != observation["observation_date"]
                or row.get("sha256") != digest):
            continue
        try:
            candidate = datetime.fromisoformat(row["pdf_first_verified_at"].replace("Z", "+00:00"))
            article = datetime.fromisoformat(observation["published_at"].replace("Z", "+00:00"))
            if candidate.tzinfo is not None and article <= candidate <= verified_at:
                first_verified = min(first_verified, candidate)
        except (AttributeError, KeyError, TypeError, ValueError):
            pass
    return {
        "article_published_at": observation["published_at"],
        "pdf_first_available_at": None,
        "pdf_first_verified_at": first_verified.astimezone(timezone.utc).isoformat(),
        "pdf_timing_note": "First successful retrieval and validation for this exact SHA-256 observed by this collector, not source first publication.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--ici-only", action="store_true", help="Check ICI alone; use a separate output path.")
    args = parser.parse_args()
    args.raw_dir.mkdir(parents=True, exist_ok=True)
    start = datetime.now(timezone.utc)
    today = start.astimezone(ZoneInfo("America/New_York")).date()
    observations, errors = [], {}
    history, bitcoin_history = [], []
    previous = previous_wgc_rows(args.output)
    try:
        old=json.loads(args.output.read_text(encoding="utf-8"))
        prior_history=[*old.get("history_observations",[]),*old.get("observations",[])]
    except (OSError,ValueError,TypeError,AttributeError):
        prior_history=[]
    jpx_history=[]
    jpx_errors=[]
    attempts = {}
    if not args.ici_only:
        try:
            raw = download(BTC)
            (args.raw_dir / "farside.html").write_bytes(raw)
            selected = bitcoin(Tables(raw).tables, today, bitcoin_history)
            stamp = datetime.now(timezone.utc).isoformat()
            digest = hashlib.sha256(raw).hexdigest()
            observations.extend(dict(row, source_url=BTC, sha256=digest, retrieved_at=stamp) for row in selected)
            history.extend(dict(row, source_url=BTC, sha256=digest, retrieved_at=stamp) for row in bitcoin_history)
        except (OSError, ValueError, KeyError, IndexError, StopIteration, ArithmeticError) as error:
            errors["farside"] = f"{type(error).__name__}: {error}"
    ici, attempts = collect_ici(today, args.raw_dir)
    if ici:
        _, url, raw, rows, seen = ici
        digest = hashlib.sha256(raw).hexdigest()
        observations.extend(dict(row, source_url=url, sha256=digest,
                                 retrieved_at=seen, published_at=None) for row in rows)
        ici_history = []
        try:
            if url.endswith(".xls"):
                workbook_issuance(raw, today, ici_history)
            else:
                issuance(Tables(raw).tables, today, ici_history)
            history.extend(dict(row, source_url=url, sha256=digest,
                                retrieved_at=seen, published_at=None) for row in ici_history)
        except (ValueError, KeyError, IndexError, StopIteration, ArithmeticError, ImportError) as error:
            errors["ici_history"] = f"{type(error).__name__}: {error}"
    else:
        errors["ici"] = "; ".join(f"{url}: {why}" for url, why in attempts.items())
    for name, collect in (() if args.ici_only else (("jpx", collect_jpx), ("wgc", collect_wgc))):
        try:
            if name=="jpx":
                url,raw,observation=collect(start,args.raw_dir,prior_history,jpx_history,jpx_errors)
            else:
                url,raw,observation=collect(start,args.raw_dir)
            verified_at = datetime.now(timezone.utc)
            metadata = wgc_vintage_metadata(observation, raw, verified_at, previous) if name == "wgc" else {}
            row = dict(observation, source_url=url, sha256=hashlib.sha256(raw).hexdigest(),
                       retrieved_at=verified_at.isoformat(), **metadata)
            observations.append(row)
            if name == "wgc":
                version = {field: row[field] for field in
                           ("indicator", "observation_date", "sha256", "pdf_first_verified_at")}
                previous = [version] + [p for p in previous
                                        if (p["observation_date"], p["sha256"])
                                        != (version["observation_date"], version["sha256"])]
        except (OSError, ValueError, KeyError, IndexError, StopIteration, ImportError,
                subprocess.SubprocessError) as error:
            errors[name] = f"{type(error).__name__}: {error}"
    if not args.ici_only:
        # JPX early failure (e.g. index unavailable) must not erase the prior verified weekly library.
        local_date=start.astimezone(ZoneInfo("Asia/Tokyo")).date()
        jpx_by_day={r["observation_date"]:dict(r,coverage_key="JPX_TOKYO_NAGOYA_FOREIGN_V1")
                    for r in prior_history if valid_jpx_history(r,local_date)}
        for r in jpx_history:
            jpx_by_day[r["observation_date"]]=dict(r,coverage_key="JPX_TOKYO_NAGOYA_FOREIGN_V1")
        if jpx_by_day:
            latest=max(jpx_by_day.values(),key=lambda r:r["observation_date"])
            live=next((r for r in observations if r.get("market")=="Japan"),None)
            if live is None or live.get("observation_date","")<latest["observation_date"]:
                observations=[r for r in observations if r.get("market")!="Japan"]
                observations.append(dict(latest,selection_status="carried_forward"))
            history.extend(sorted(jpx_by_day.values(),key=lambda r:r["observation_date"]))
        if jpx_errors:
            errors["jpx_history"]="; ".join(jpx_errors)
        # Seed Taiwan using the independently fetched same-scope official record already written in
        # this workflow, saving a redundant request for previous sessions.
        try:
            tw=json.loads((args.output.parent/"official_latest.json").read_text(encoding="utf-8"))["observations"]["TWSE_FOREIGN_NET"]
            prior_history.append(dict(tw,indicator="asia_equity_flow",market="Taiwan",frequency="daily",
                           status="reported",coverage_key=COVERAGE["Taiwan"]))
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            pass
        asia, asia_history, asia_errors = collect_asia(start, args.raw_dir, prior_history)
        observations.extend(asia)
        history.extend(asia_history)
        errors.update(asia_errors)
    result = {
        "schema": "glt-l4-scheduled-evidence-v1", "started_at": start.isoformat(),
        "eligible_for_official_score": False, "observations": observations, "history_observations": history, "errors": errors,
        "wgc_recent_verified_versions": previous[:8],
        "ici_route_errors": attempts,
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Funds-flow evidence: {len(observations)} observations, {len(errors)} source errors")


if __name__ == "__main__":
    main()
