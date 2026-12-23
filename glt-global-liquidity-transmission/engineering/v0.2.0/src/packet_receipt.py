"""Append a bounded public receipt only after the collector has verified its remote push."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import re

def append_receipt(old, sha, generated, verified, run_id):
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("bad commit SHA")
    t, g = datetime.fromisoformat(verified.replace("Z", "+00:00")), datetime.fromisoformat(generated.replace("Z", "+00:00"))
    if t.utcoffset() is None or g.utcoffset() is None or t < g:
        raise ValueError("bad receipt chronology")
    records = [r for r in old.get("receipts", []) if r.get("packet_commit_sha") != sha]
    records.append({"packet_commit_sha": sha, "packet_generated_at_utc": generated,
                    "available_by_utc": verified, "proof_type": "remote_ref_verified_after_push",
                    "workflow_run_id": run_id})
    records.sort(key=lambda r: datetime.fromisoformat(r["available_by_utc"].replace("Z", "+00:00")), reverse=True)
    return {"schema": "glt-v2.2-packet-receipts-v1", "receipts": records[:12]}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--receipt", type=Path, required=True)
    p.add_argument("--packet", type=Path, required=True)
    p.add_argument("--sha", required=True)
    p.add_argument("--run-id", required=True)
    a = p.parse_args()
    old = json.loads(a.receipt.read_text()) if a.receipt.exists() else {}
    packet = json.loads(a.packet.read_text())
    new = append_receipt(old, a.sha, packet["generated_at"], datetime.now(timezone.utc).isoformat(), a.run_id)
    tmp = a.receipt.with_suffix(".tmp")
    tmp.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(a.receipt)

if __name__ == "__main__":
    main()
