"""GLT V2.3 cutoff evidence selector; read-only, no network/write to production.

Input is an explicitly pinned packet + receipt manifest. The caller must fetch
each packet from its commit SHA and supply the GitHub blob SHA. This stage
produces an evidence index, NOT a report or a freshness/coverage score.
"""
import argparse
import hashlib
import json
from datetime import date, datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

TAIPEI = ZoneInfo("Asia/Taipei")
NY = ZoneInfo("America/New_York")
ASSETS = {"UUP","TLT","SPY","BTC","GLD","USO"}
GOOD = {"reported", "reported_estimate", "estimated", "complete"}
PARTIAL = {"missing_funds", "partial", "rounded_reference_only"}
def timestamp(s):
    if not isinstance(s, str):
        raise ValueError("missing timestamp")
    t = datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.utcoffset() is None:
        raise ValueError("missing timezone")
    return t
def cutoff(day):
    return datetime.combine(date.fromisoformat(day), time(9), TAIPEI)
def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
def validate_packet(record, day, asof):
    receipt, packet, raw = record["receipt"], record["packet"], record["raw"]
    if record["commit"] != receipt["packet_commit_sha"]:
        raise ValueError("commit mismatch")
    if git_blob(raw) != record["blob"] or json.loads(raw) != packet:
        raise ValueError("packet byte/hash mismatch")
    available = timestamp(receipt["available_by_utc"])
    generated = timestamp(receipt["packet_generated_at_utc"])
    if generated > available or available > asof:
        raise ValueError("late or inconsistent receipt")
    if receipt["proof_type"] == "github_readback":
        if (receipt.get("local_date", day) != day or packet.get("local_date") != day
            or receipt.get("content_sha") != record["blob"]
            or receipt.get("status") not in {"complete","partial"}
            or packet.get("schema") != "glt-v2.3-emergency-packet-v1"
            or not (timestamp(packet["started_at_utc"]) <= generated <= timestamp(packet["completed_at_utc"]) <= available)):
            raise ValueError("emergency identity/schema mismatch")
        return packet["packet"], packet, available
    if (receipt["proof_type"] != "remote_ref_verified_after_push"
        or packet.get("schema") != "glt-v2.2-report-evidence-v1"
        or timestamp(packet["generated_at"]) != generated):
        raise ValueError("primary identity/schema mismatch")
    return packet, {}, available
def candidates(packet, outer):
    d=packet.get("data",{})
    for key,row in d.get("fred",{}).get("series",{}).items():
        yield "macro:"+key, dict(row, value=row.get("value_current_vintage"), status="reported")
    for key,row in d.get("official",{}).get("observations",{}).items():
        yield "macro:"+key, dict(row,status="reported")
    for key,row in outer.get("direct_official",{}).items():
        yield ("flow:"+key if key in {"us_equity_flow","bond_flow"} else "macro:"+key), row
    for row in d.get("flows",{}).get("observations",[]):
        yield "flow:"+str(row["indicator"])+(":"+row["market"] if row.get("market") else ""), row
    for row in d.get("pressure",{}).get("observations",[]):
        yield "pressure:"+row["asset"], row
    for row in packet.get("last_complete_pressure",{}).get("observations",[]):
        yield "pressure_history:"+row["asset"], row
    for key,row in d.get("pressure",{}).get("market_references",{}).items():
        if key=="DXY":
            # Never select the unvalidated latest attempt separately.
            yield "macro:DXY",row
    for row in [*packet.get("selected_market_benchmarks",[]),*outer.get("supplemental_market_benchmarks",[])]:
        yield "benchmark:"+row["market"], row
def normalize(key,row,available,commit,asof):
    status=row.get("status")
    if status not in GOOD|PARTIAL:
        return None
    observed=row.get("observation_date") or row.get("window_end")
    if not observed or date.fromisoformat(observed)>asof.date():
        return None
    retrieved=timestamp(row.get("retrieved_at") or row.get("retrieved_at_utc"))
    if retrieved>available or retrieved>asof:
        return None
    if row.get("published_at") and timestamp(row["published_at"])>asof:
        return None
    if not row.get("source_url"):
        return None
    close=row.get("last_session_close") or row.get("session_close_regular_bound")
    if close and timestamp(close)>asof:
        return None
    if key=="macro:DXY":
        session=date.fromisoformat(observed)
        # Strict completed index session rule, conservative on holiday/early closes.
        if session.weekday()>=5 or retrieved<datetime.combine(session,time(19,15),NY):
            return None
        if row.get("symbol")!="DX-Y.NYB":
            return None
    if key.startswith("pressure"):
        if row.get("asset") not in ASSETS or status!="complete" or row.get("net_pressure_usd") is None:
            return None
    else:
        if row.get("value") is None and row.get("reported_subtotal") is None:
            return None
    # Full sample coverage is not inferred from a provider's "reported estimate".
    partial=status in PARTIAL or (row.get("expected_funds") is not None and row.get("reported_funds")!=row.get("expected_funds")) or (key=="flow:gold_flow" and not (row.get("complete_funds_pct_as_reported")==100 and row.get("complete_aum_pct_as_reported")==100))
    scope=str(row.get("coverage_key") or row.get("scope") or row.get("source_scope") or row.get("indicator") or key)
    unit=str(row.get("unit") or ("USD" if key.startswith("pressure") else "unspecified"))
    return {"key":key, "scope":scope, "unit":unit, "observation_date":observed, "retrieved_at":retrieved.isoformat(), "available_by":available.isoformat(), "commit":commit,"partial":partial,"record":row}
def build(records, day):
    asof=cutoff(day)
    selected={}; errors=[]; refs=[]; packets=[]
    for rec in records:
        try:
            packet,outer,available=validate_packet(rec,day,asof)
        except (ValueError,KeyError,TypeError) as exc:
            errors.append({"commit":rec.get("commit"),"error":str(exc)})
            continue
        refs.append({"commit":rec["commit"],"available_by":available.isoformat()})
        # Retain derived windows by source packet without stitching.
        packets.append({"commit":rec["commit"],"flow_windows":packet.get("flow_windows"),"dated_references":packet.get("dated_references"),"source_errors":packet.get("errors"),"outer_supplemental_ici":outer.get("supplemental_ici")})
        for key,row in candidates(packet,outer):
            try:
                item=normalize(key,row,available,rec["commit"],asof)
            except (ValueError,KeyError,TypeError):
                continue
            if item is None:
                continue
            group=(key,item["scope"],item["unit"])
            slot=selected.setdefault(group,{"latest_observation":None,"last_nonpartial":None})
            for name in ("latest_observation","last_nonpartial"):
                if name=="last_nonpartial" and item["partial"]:
                    continue
                old=slot[name]
                rank=lambda x:(x["observation_date"],not x["partial"],timestamp(x["retrieved_at"]),timestamp(x["available_by"]))
                if old is None or rank(item)>rank(old):
                    slot[name]=item
    return {"schema":"glt-v2.3-cutoff-index-v1","local_date":day,"cutoff":asof.isoformat(),"status":"evidence_available" if selected else "no_verified_evidence","receipts":refs,"excluded_packets":errors,"candidates":[selected[k] for k in sorted(selected)],"derived_evidence_by_packet":packets,"note":"Candidates only; apply market calendar, coverage, scope and official disclosure rules before formal validity; do not combine scopes, inflate coverage, or use last_nonpartial as current."}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--day",required=True)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    records=[]
    for record in json.loads(args.manifest.read_text()):
        raw=Path(record["packet_path"]).read_bytes()
        records.append(dict(record,raw=raw,packet=json.loads(raw),receipt=json.loads(Path(record["receipt_path"]).read_text())))
    data=build(records,args.day)
    temp=args.output.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(args.output)
    print(data["status"],len(data["receipts"]),len(data["candidates"]))
if __name__=="__main__":
    main()
