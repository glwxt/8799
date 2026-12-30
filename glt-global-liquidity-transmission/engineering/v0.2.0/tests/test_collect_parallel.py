import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from collect_parallel import collect,run_group,OUTPUTS
class ParallelTests(unittest.TestCase):
    def test_timeout_copied_seed_not_promoted(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);seed=p/"seed";seed.mkdir();(seed/"pressure_latest.json").write_text('{"old":true}')
            scripts=p/"scripts";scripts.mkdir();(scripts/"pressure_evidence.py").write_text("import time; time.sleep(15)")
            q=run_group("pressure",p,seed,1,scripts)
            self.assertFalse(q["new_output"]);self.assertIn("deadline",q["error"])
    def test_partial_and_errors_are_isolated(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);out=p/"run"
            def runner(name,root,seed,timeout,source_dir):
                if name=="fred":raise TimeoutError
                d=root/name;d.mkdir()
                f=d/OUTPUTS[name];raw=b'{"observations": [], "schema": "test"}'
                f.write_bytes(raw)
                return {"new_output":True,"path":str(f),"output_sha256":hashlib.sha256(raw).hexdigest() if name!="flows" else "bad"}
            r=collect(out,runner=runner,base_commit="a"*40)
            self.assertFalse(r["source_results"]["fred"]["new_output"])
            self.assertFalse(r["source_results"]["flows"]["new_output"])
            self.assertTrue(r["source_results"]["official"]["new_output"])
            self.assertTrue((out/"fresh_feeds"/"official_latest.json").is_file())
            self.assertFalse((out/"fresh_feeds"/"l4_scheduled_latest.json").exists())
    def test_existing_run_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileExistsError):collect(root)
if __name__=="__main__":unittest.main()
