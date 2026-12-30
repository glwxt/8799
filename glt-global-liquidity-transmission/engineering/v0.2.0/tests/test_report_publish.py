import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from report_publish import publish,RemoteFile,blob_sha,path_for
DAY="2026-12-30"
BODY="# GLT Lite V2.3｜2026-12-30 每日简报\n\n## 一、今日结论\n\n无法判断：测试故障通报，不是真实报告。\n".encode()
PATH=path_for(DAY,"daily","v2.3")
OLD=path_for(DAY,"daily","v2.2")
class PublishTests(unittest.TestCase):
    def setUp(self): self.files={};self.writes=0
    def read(self,path): return self.files.get(path)
    def create(self,path,body):
        self.writes+=1
        if path in self.files: raise FileExistsError
        self.files[path]=RemoteFile(body,blob_sha(body))
    def site(self,path): return self.files[path].body
    def test_create_verify_repeat_idempotent(self):
        a=publish(DAY,"daily",BODY,self.read,self.create,self.site)
        b=publish(DAY,"daily",BODY,self.read,self.create,self.site)
        self.assertEqual((a["state"],b["state"],self.writes),("SOURCE_VERIFIED","SOURCE_VERIFIED",1))
        self.assertFalse(b["visitor_render_verified"])
    def test_write_timeout_after_commit(self):
        def create(path,body):
            self.create(path,body)
            raise TimeoutError
        a=publish(DAY,"daily",BODY,self.read,create,self.site)
        self.assertEqual((a["state"],self.writes),("SOURCE_VERIFIED",1))
    def test_missing_can_retry_once(self):
        def create(path,body): self.writes+=1;raise TimeoutError
        a=publish(DAY,"daily",BODY,self.read,create)
        self.assertEqual((a["state"],self.writes),("WRITE_FAILED",2))
    def test_read_fault_does_not_create(self):
        def read(path):raise PermissionError
        a=publish(DAY,"daily",BODY,read,self.create)
        self.assertEqual((a["state"],self.writes),("READ_FAILED",0))
    def test_existing_different_does_not_overwrite(self):
        self.create(PATH,b"old")
        a=publish(DAY,"daily",BODY,self.read,self.create)
        self.assertEqual((a["state"],self.writes),("CONFLICT",1))
    def test_legacy_path_prevents_duplicate(self):
        self.create(OLD,b"old")
        a=publish(DAY,"daily",BODY,self.read,self.create)
        self.assertEqual((a["state"],self.writes),("CONFLICT",1))
    def test_site_failure_not_success(self):
        a=publish(DAY,"daily",BODY,self.read,self.create,lambda path:b"yesterday")
        self.assertTrue(a["archive_verified"])
        self.assertFalse(a["site_source_verified"])
        self.assertEqual(a["state"],"ARCHIVED_SITE_UNVERIFIED")
    def test_invalid_body_not_uploaded(self):
        with self.assertRaises(ValueError): publish(DAY,"daily",b"not report",self.read,self.create)
        self.assertEqual(self.writes,0)
if __name__=="__main__": unittest.main()
