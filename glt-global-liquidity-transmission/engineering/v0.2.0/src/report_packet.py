"""Pack report evidence for one bounded read; never determine V2.2 validity or scores."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "glt-v2.2-report-evidence-v1"
SOURCES = {
    "fred": "fred_latest.json",
    "official": "official_latest.json",
    "flows": "l4_scheduled_latest.json",
    "pressure": "pressure_latest.json",
}
def pick(row, fields):
    return {k: row[k] for k in fields.split() if k in row}

def build(folder, generated_at=None):
    result = {"schema": SCHEMA, "generated_at": generated_at or datetime.now(timezone.utc).isoformat(),
              "note": "Raw evidence only; validate source time, cutoff, observation period, coverage and freshness independently. Not scores or actual ETF flows from pressure.",
              "source_files": {}, "data": {}, "errors": {}}
    for key, filename in SOURCES.items():
        try:
            raw = (folder / filename).read_bytes()
            d = json.loads(raw)
            if not isinstance(d, dict):
                raise ValueError("expected object")
            result["source_files"][key] = {"path": filename, "sha256": hashlib.sha256(raw).hexdigest()}
            if key == "fred":
                rows = {s: pick(v, "indicator observation_date value_current_vintage unit frequency source_url retrieved_at_utc release_timestamp_verified historical_vintage_verified") for s, v in d["series"].items()}
                result["data"][key] = dict(pick(d, "schema data_retrieved_at_utc data_retrieved_at_taipei generated_at_utc collection_status expected_series success_count failure_count errors"), series=rows)
            elif key == "official":
                rows = {s: pick(v, "observation_date value unit scope source_url retrieved_at") for s, v in d["observations"].items()}
                result["data"][key] = dict(pick(d, "started_at errors source_release_timestamps_verified"), observations=rows)
            elif key == "flows":
                rows = [pick(v, "indicator market observation_date period_start frequency value reported_subtotal unit scope source_url retrieved_at status reported_funds expected_funds published_at source_page complete_funds total_funds complete_funds_pct_as_reported complete_aum_pct_as_reported pdf_first_verified_at") for v in d["observations"]]
                result["data"][key] = dict(pick(d, "schema started_at errors wgc_recent_verified_versions"), observations=rows)
            else:
                if d.get("schema") != "glt-v2.2-pressure-v1":
                    raise ValueError("unrecognized pressure schema")
                rows = [pick(v, "asset window source_scope volume_basis source_published_at window_start window_end last_session_close required_bar_count source_url retrieved_at status buy_pressure_usd sell_pressure_usd net_pressure_usd turnover_notional_usd second_proxy_usd second_proxy_missing_reason proxy_sign_conflict historical_percentile trend_7 turnover_speed missing_reason reason missing_dates error primary_failure fallback_source_url fallback_failure last_close") for v in d["observations"]]
                result["data"][key] = dict(pick(d, "schema started_at finished_at complete_count_at_collection is_actual_fund_flow calendar_source market_references"), observations=rows)
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
            result["errors"][key] = f"{type(e).__name__}: {e}"
    # These are dated, previously verified public reference extracts, not current data.
    result["dated_references"] = {}
    for filename in sorted({p.name for p in folder.glob("ici_etf_release_*.json")} | {p.name for p in folder.glob("wgc_weekly_*_coverage.json")}):
        try:
            result["dated_references"][filename] = json.loads((folder / filename).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            result["errors"][filename] = f"{type(e).__name__}: {e}"
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--feeds", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result = build(args.feeds)
    temp = args.output.with_suffix(".tmp")
    temp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(args.output)
    print("Report packet built:", sorted(result["data"]), "errors:", sorted(result["errors"]))

if __name__ == "__main__":
    main()
