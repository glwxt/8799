#!/usr/bin/env python3
"""Audit a pinned, independently read-back GLT batch. Never contacts GitHub or dispatches."""
import argparse
import datetime as dt
import json
import math
import re
from pathlib import Path
from zoneinfo import ZoneInfo

TAIPEI = ZoneInfo("Asia/Taipei")
FRED = frozenset("WRESBAL WALCL RRPONTSYD DFII10 DGS10 BAMLH0A0HYM2 VIXCLS SWPT SOFR IORB".split())
OFFICIAL = frozenset({"TGA", "TWSE_FOREIGN_NET"})
FLOWS = frozenset({"btc_flow", "asia_equity_flow", "gold_flow"})


def zoned(value):
    time = dt.datetime.fromisoformat(value)
    if time.utcoffset() is None:
        raise ValueError("timestamp must include an offset")
    return time


def assess(folder, sha, readback, cutoff):
    """Caller must load all files from the single SHA actually observed at readback."""
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("a full pinned Git SHA is required")
    readback, cutoff = zoned(readback), zoned(cutoff)
    local = cutoff.astimezone(TAIPEI)
    start = local.replace(hour=7, minute=10, second=0, microsecond=0)
    if cutoff < start:
        raise ValueError("cutoff precedes the scheduled start")

    reasons = []
    warnings = []

    def load(name):
        try:
            doc = json.loads((folder / (name + ".json")).read_text(encoding="utf-8"))
            if not isinstance(doc, dict):
                raise ValueError()
            return doc
        except (ValueError, OSError):
            reasons.append(name + ": missing or malformed JSON")
            return {}

    def timestamp(doc, key, label, earliest):
        try:
            time = zoned(doc[key])
        except (KeyError, TypeError, ValueError):
            reasons.append(label + ": invalid or missing timestamp")
            return None
        if not earliest <= time <= cutoff:
            reasons.append(label + ": timestamp outside morning cutoff window")
        if time > readback:
            reasons.append(label + ": timestamp later than actual readback")
        return time

    def numeric_record(record, value_key):
        v = record.get(value_key)
        if not isinstance(v, (float, int)) or isinstance(v, bool) or not math.isfinite(v):
            raise ValueError()
        if dt.date.fromisoformat(record["observation_date"]) > local.date():
            raise ValueError()

    if readback > cutoff:
        reasons.append("commit was read back after cutoff; earlier visibility not proven")
    if readback < start:
        reasons.append("commit was read back before the morning collection window")

    fred, official, flows = (load(name) for name in (
        "fred_latest", "official_latest", "l4_scheduled_latest"
    ))
    fred_time = timestamp(fred, "data_retrieved_at_utc", "FRED", start)
    fred_generated = timestamp(fred, "generated_at_utc", "FRED generated", fred_time or start)
    series = fred.get("series")
    if (fred.get("schema") != "glt-fred-evidence-summary-v1"
            or fred.get("eligible_for_official_glt_score") is not False
            or fred.get("local_calendar_date") != local.date().isoformat()
            or fred.get("collection_status") != "OK"
            or (fred.get("expected_series"), fred.get("success_count"), fred.get("failure_count")) != (10, 10, 0)
            or fred.get("errors") != {}
            or not isinstance(series, dict) or series.keys() != FRED):
        reasons.append("FRED does not contain a complete non-scoring 10/10 batch")
    else:
        for name, record in series.items():
            try:
                numeric_record(record, "value_current_vintage")
                t = timestamp(record, "retrieved_at_utc", name, fred_time or start)
                if t and fred_generated and t > fred_generated:
                    reasons.append(name + ": retrieved after FRED summary generation")
            except (AttributeError, KeyError, TypeError, ValueError):
                reasons.append(name + ": malformed observation")

    official_start = timestamp(official, "started_at", "Treasury/TWSE batch", fred_generated or start)
    l4_start = timestamp(flows, "started_at", "L4 batch", official_start or start)
    if fred_time and l4_start and l4_start - fred_time > dt.timedelta(minutes=18):
        reasons.append("FRED and L4 are not from the same normal runner window")
    observations = official.get("observations")
    if (official.get("eligible_for_official_score") is not False
            or official.get("errors") != {}
            or not isinstance(observations, dict) or observations.keys() != OFFICIAL):
        reasons.append("Treasury/TWSE batch does not contain both successful observations")
    else:
        for name, record in observations.items():
            try:
                numeric_record(record, "value")
                t = timestamp(record, "retrieved_at", name, official_start or start)
                if t and l4_start and t > l4_start:
                    reasons.append(name + ": retrieved after L4 began")
            except (AttributeError, KeyError, TypeError, ValueError):
                reasons.append(name + ": malformed observation")

    rows, errors = flows.get("observations"), flows.get("errors")
    if (flows.get("schema") != "glt-l4-scheduled-evidence-v1"
            or flows.get("eligible_for_official_score") is not False
            or not isinstance(rows, list) or not rows
            or not isinstance(errors, dict)):
        reasons.append("L4 attempt batch missing or malformed")
    else:
        found = set()
        markets = set()
        seen = set()
        for row in rows:
            try:
                name = row["indicator"]
                status = row["status"]
                if not isinstance(name, str) or not isinstance(status, str) or not status:
                    raise ValueError()
                key = (name, row.get("market"), row.get("observation_date"))
                if key in seen:
                    reasons.append("L4 duplicate observation: " + str(key))
                seen.add(key)
                found.add(name)
                if name=="asia_equity_flow" and row.get("market") and row.get("value") is not None:
                    markets.add(row["market"])
                timestamp(row, "retrieved_at", "L4 " + name, l4_start or start)
                if status == "partial":
                    warnings.append("L4 partial: " + name)
                else:
                    numeric_record(row, "value")
            except (AttributeError, KeyError, TypeError, ValueError):
                reasons.append("L4 malformed observation")
        warnings.extend("L4 missing observation: " + s for s in sorted(FLOWS - found))
        warnings.extend("L4 missing Asian market: " + m for m in sorted({"Japan","Hong Kong","South Korea","Mainland China"} - markets))
        if not {"us_equity_flow", "bond_flow"} <= found:
            warnings.append("ICI equity/bond evidence not both present")
        warnings.extend("L4 source error: " + s for s in sorted(errors))

    return {
        "sha": sha, "readback": readback.isoformat(), "cutoff": cutoff.isoformat(),
        "timing_gate": "UNPROVEN" if reasons else "TIMELY_BUNDLE",
        "source_health": "DEGRADED" if warnings or reasons else "NO_RECORDED_GAPS",
        "blockers": reasons, "source_warnings": warnings,
        "proves_scheduled_trigger": False, "proves_first_source_publication": False,
        "eligible_for_official_score": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed-dir", type=Path, required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--readback", required=True, help="Actual observed visibility time for pinned SHA, with offset")
    parser.add_argument("--cutoff", required=True, help="Actual report cutoff, with offset")
    args = parser.parse_args()
    try:
        result = assess(args.feed_dir, args.sha, args.readback, args.cutoff)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result["timing_gate"] == "UNPROVEN" else 0


if __name__ == "__main__":
    raise SystemExit(main())
