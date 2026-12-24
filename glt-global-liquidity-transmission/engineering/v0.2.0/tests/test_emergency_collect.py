import tempfile,unittest,json,datetime as dt
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from emergency_collect import collect,direct_official
class TestCollector(unittest.TestCase):
 def test_failed_source_does_not_relabel_old(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); src=root/'engineering/v0.2.0/src'; feeds=root/'data/feeds';src.mkdir(parents=True);feeds.mkdir(parents=True)
   (feeds/'official_latest.json').write_text('{"old":true}')
   (feeds/'pressure_latest.json').write_text('{"old":true}')
   (src/'official_sources.py').write_text('raise SystemExit(1)')
   (src/'fund_flows.py').write_text('import sys,pathlib; pathlib.Path(sys.argv[2]).write_text(\'{"new":true}\')')
   (src/'pressure_evidence.py').write_text('pass')
   (src/'market_benchmarks.py').write_text('raise SystemExit(1)')
   (src/'batch_stage.py').write_text('raise SystemExit(1)')
   (src/'report_packet.py').write_text('import sys,pathlib,json; p=pathlib.Path(sys.argv[2]); pathlib.Path(sys.argv[4]).write_text(json.dumps({"errors":{},"names":sorted(x.name for x in p.glob("*.json")),"generated_at":"2026-12-24T00:00:00+00:00"}))')
   out=root/'output.json';
   with patch('emergency_collect.direct_official',return_value={}):r=collect(root,'a'*40,out,15)
   self.assertFalse(r['source_results']['official']['new_output'])
   self.assertFalse(r['source_results']['pressure']['new_output'])
   self.assertTrue(r['source_results']['flows']['new_output'])
   self.assertEqual(r['packet']['names'],['l4_scheduled_latest.json'])
   self.assertEqual((feeds/'official_latest.json').read_text(),'{"old":true}')
   with self.assertRaises(FileExistsError):collect(root,'a'*40,out)
 def test_official_exact_scope_and_future_exclusion(self):
  xml=b'<feed xmlns:m="urn:m"><m:properties><NEW_DATE>2026-12-23T00:00:00</NEW_DATE><TC_10YEAR>2.86</TC_10YEAR><BC_10YEAR>5.03</BC_10YEAR></m:properties><m:properties><NEW_DATE>2026-12-24T00:00:00</NEW_DATE><TC_10YEAR>9.99</TC_10YEAR><BC_10YEAR>9.99</BC_10YEAR></m:properties></feed>'
  csv=b"DATE,CLOSE\n12/23/2026,15.68\n12/24/2026,99.0\n"
  r=direct_official(dt.datetime(2026,12,24,1,tzinfo=dt.timezone.utc),fetch=lambda u:csv if "cboe.com" in u else xml)
  self.assertEqual([r[k]["value"] for k in ("DFII10","DGS10","VIXCLS")],[2.86,5.03,15.68])
  self.assertTrue(all(x["observation_date"]=="2026-12-23" for x in r.values()))
  self.assertTrue(all(x["sha256"] for x in r.values()))
 def test_bad_pin(self):
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaises(ValueError):collect(Path(tmp),'main',Path(tmp)/'out.json')
if __name__=='__main__':unittest.main()
