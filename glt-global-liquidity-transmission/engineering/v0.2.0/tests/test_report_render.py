import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from report_render import render,CORE,FLOWS,PRESSURE,MARKETS
D="2026-12-30"
class RenderTests(unittest.TestCase):
    def facts(self): return {"local_date":D,"cutoff":D+"T09:00:00+08:00"}
    def test_all_missing_still_full_no_score(self):
        text=render(D,"daily",self.facts()).decode()
        self.assertIn("09:00截点有效0/13",text)
        self.assertIn("无法判断",text)
        self.assertEqual(text.count("## "),8)
        for key in list(CORE)+list(FLOWS)+list(PRESSURE)+list(MARKETS):
            self.assertIn("|"+key+"|",text)
    def test_valid_zero_requires_provenance(self):
        f=self.facts()
        f["core"]={"TGA":{"value":0,"status":"有效","unit":"USD","period":"2026-12-29","source":"DTS","available_by":D+"T08:24:00+08:00"}}
        txt=render(D,"daily",f).decode()
        self.assertIn("|TGA|0|USD",txt)
        self.assertIn("有效1/13",txt)
        f["core"]["TGA"]["available_by"]=D+"T09:01:00+08:00"
        with self.assertRaises(ValueError):render(D,"daily",f)
    def test_analysis_cannot_replace_fact_table(self):
        f=self.facts();f["core"]={"TGA":{"value":7,"status":"有效","unit":"USD","period":"2026-12-29","source":"DTS","available_by":D+"T08:24:00+08:00"}}
        a={"conclusion":"判断震荡","core":{"TGA":{"value":999}}}
        text=render(D,"daily",f,a).decode()
        self.assertIn("|TGA|7|USD",text)
        self.assertNotIn("|TGA|999",text)
    def test_weekly_title(self): self.assertTrue(render(D,"weekly",self.facts()).startswith(f"# GLT Lite V2.3｜{D} 周报".encode()))
if __name__=="__main__":unittest.main()
