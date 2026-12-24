import tempfile,unittest,json,datetime as dt
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from emergency_collect import collect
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
   out=root/'output.json';r=collect(root,'a'*40,out,15)
   self.assertFalse(r['source_results']['official']['new_output'])
   self.assertFalse(r['source_results']['pressure']['new_output'])
   self.assertTrue(r['source_results']['flows']['new_output'])
   self.assertEqual(r['packet']['names'],['l4_scheduled_latest.json'])
   self.assertEqual((feeds/'official_latest.json').read_text(),'{"old":true}')
   with self.assertRaises(FileExistsError):collect(root,'a'*40,out)
 def test_bad_pin(self):
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaises(ValueError):collect(Path(tmp),'main',Path(tmp)/'out.json')
if __name__=='__main__':unittest.main()
