"""Independent replay guards for report_input. Run from engineering/v0.2.0."""
import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from report_input import build,git_blob

DAY="2026-12-30"
def make(rows, available="2026-12-30T00:24:00Z", generated="2026-12-30T00:23:59Z", commit="a"*40):
    packet={"schema":"glt-v2.2-report-evidence-v1","generated_at":generated,"data":{"flows":{"observations":rows}}}
    raw=json.dumps(packet).encode()
    return {"commit":commit,"blob":git_blob(raw),"raw":raw,"packet":packet,"receipt":{"packet_commit_sha":commit,"packet_generated_at_utc":generated,"available_by_utc":available,"proof_type":"remote_ref_verified_after_push"}}
def row(date,value,status="complete",count=12,scope="Farside US spot"):
    return {"indicator":"btc_flow","observation_date":date,"value":value,"reported_subtotal":-1 if value is None else None,"status":status,"reported_funds":count,"expected_funds":12,"unit":"USD millions","scope":scope,"source_url":"https://farside.co.uk/bitcoin-etf-flow-all-data/","retrieved_at":"2026-12-30T00:23:00Z"}
class ReaderTests(unittest.TestCase):
    def test_older_newer_packet_cannot_replace_recent(self):
        r1=make([row("2026-12-29",12)])
        r2=make([row("2026-12-28",99)],available="2026-12-30T00:45:00Z",commit="b"*40)
        slot=build([r2,r1],DAY)["candidates"][0]
        self.assertEqual(slot["latest_observation"]["record"]["value"],12)
    def test_partial_has_no_full_value_and_keeps_prior(self):
        slot=build([make([row("2026-12-29",None,"missing_funds",5),row("2026-12-28",147.8)])],DAY)["candidates"][0]
        self.assertTrue(slot["latest_observation"]["partial"])
        self.assertIsNone(slot["latest_observation"]["record"]["value"])
        self.assertEqual(slot["last_nonpartial"]["record"]["value"],147.8)
    def test_full_same_observation_not_replaced_by_partial(self):
        full=row("2026-12-29",12);partial=row("2026-12-29",None,"missing_funds",5)
        slot=build([make([partial,full])],DAY)["candidates"][0]
        self.assertEqual(slot["latest_observation"]["record"]["value"],12)
    def test_official_zero_not_missing(self):
        slot=build([make([row("2026-12-29",0)])],DAY)["candidates"][0]
        self.assertEqual(slot["latest_observation"]["record"]["value"],0)
    def test_late_or_modified_packet_rejected(self):
        late=make([row("2026-12-29",12)],available="2026-12-30T01:00:01Z")
        changed=copy.deepcopy(make([row("2026-12-29",12)]));changed["raw"]+=b" "
        for rec in (late,changed):
            self.assertEqual(build([rec],DAY)["status"],"no_verified_evidence")
    def test_scope_not_merged(self):
        out=build([make([row("2026-12-29",12),row("2026-12-29",100,scope="other")])],DAY)
        self.assertEqual(len(out["candidates"]),2)
    def test_retrieval_after_receipt_rejected(self):
        x=row("2026-12-29",12);x["retrieved_at"]="2026-12-30T00:25:00Z"
        self.assertEqual(build([make([x])],DAY)["status"],"no_verified_evidence")
if __name__=="__main__":
    unittest.main()
