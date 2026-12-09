import hashlib,json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
TOOLS=Path(__file__).resolve().parents[1]/"tools"
sys.path.insert(0,str(TOOLS))
import nzqq_f4_codec as codec
import nzqq_tr as tr
import pack_private_f4 as packer

REL="Localization/CHT/Sample.cht"
TEXT="[UI]\r\nOther=新词\r\n".encode()
ENTRY={"file":REL,"section":"UI","key":"Other","source":"新词","english":"New word"}

def sha(b): return hashlib.sha256(b).hexdigest()

class IncomingPackTests(unittest.TestCase):
    def setUp(self):
        if os.name=="nt" or not shutil.which("openssl"): self.skipTest("needs OpenSSL")
        self.td=tempfile.TemporaryDirectory(); self.d=Path(self.td.name)
        d=self.d
        for n in ("source","export"): (d/n/"Localization/CHT").mkdir(parents=True)
        self.f4=codec.encode(TEXT)
        (d/"source"/REL).write_bytes(self.f4); (d/"export"/REL).write_bytes(TEXT)
        self.ref=d/"source-manifest.json"
        tr.save(self.ref,{"schema":1,"version":"v999","files":{REL:{"size":len(self.f4),"sha256":sha(self.f4),"format":"f4_container"}}})
        tr.save(d/"export/f4-export-audit.json",{"files":[{"path":REL,"source_sha256":sha(self.f4),"export_sha256":sha(TEXT)}],"failures":[]})
        self.manifest=d/"scan.json"; tr.save(self.manifest,tr.scan(d/"export","v999"))
        (d/"in").mkdir()
    def tearDown(self): self.td.cleanup()
    def write_incoming(self):
        (self.d/"in/a.json").write_text(json.dumps({"schema":1,"version":"v999","batch":"t","entries":[ENTRY]}),encoding="utf-8")
    def cli_stage(self,out,*extra):
        r=subprocess.run([sys.executable,str(TOOLS/"nzqq_tr.py"),"stage","--game-dir",str(self.d/"export"),"--version","v999",
            "--manifest",str(self.manifest),"--output",str(out),"--all","--incoming-dir",str(self.d/"in"),*extra],
            capture_output=True,text=True,cwd=str(self.d))
        self.assertEqual(r.returncode,0,r.stderr+r.stdout); return r
    def pack(self,stage,out="out"):
        return packer.pack(self.d/"source",self.d/"export",stage,self.ref,self.d/out,incoming_dir=self.d/"in")

    def test_stage_all_with_incoming_then_pack(self):
        self.write_incoming(); stage=self.d/"stage"; self.cli_stage(stage)
        sm=tr.load(stage/"staged-manifest.json"); self.assertEqual(sm["incoming"]["count"],1)
        res=self.pack(stage); self.assertEqual(res[REL]["reviewed_replacements"],1)
        self.assertEqual(codec.decode((self.d/"out"/REL).read_bytes()),"[UI]\r\nOther=New word\r\n".encode())
    def test_tampered_staged_file_rejected(self):
        self.write_incoming(); stage=self.d/"stage"; self.cli_stage(stage)
        bad="[UI]\r\nOther=Evil word\r\n".encode()
        (stage/REL).write_bytes(bad)
        sm=tr.load(stage/"staged-manifest.json"); sm["files"][REL]["staged_sha256"]=sha(bad); tr.save(stage/"staged-manifest.json",sm)
        with self.assertRaises(ValueError): self.pack(stage)
    def test_incoming_changed_after_staging_rejected(self):
        self.write_incoming(); stage=self.d/"stage"; self.cli_stage(stage)
        (self.d/"in/a.json").write_text(json.dumps({"schema":1,"version":"v999","batch":"t","entries":[dict(ENTRY,english="Other word")]}),encoding="utf-8")
        with self.assertRaises(ValueError): self.pack(stage)
    def test_manifest_incoming_stripped_rejected(self):
        self.write_incoming(); stage=self.d/"stage"; self.cli_stage(stage)
        sm=tr.load(stage/"staged-manifest.json"); del sm["incoming"]; tr.save(stage/"staged-manifest.json",sm)
        with self.assertRaises(ValueError): self.pack(stage)
    def test_no_incoming_unchanged(self):
        from unittest.mock import patch
        g,b=tr.dictionary(); b=dict(b); b[(REL,"UI","Other",1,"新词")]="Old override"
        with patch.object(tr,"dictionary",return_value=(g,b)):
            stage=self.d/"stage"
            tr.stage(self.d/"export",tr.load(self.manifest),stage,all_reviewed=True)
            self.assertNotIn("incoming",tr.load(stage/"staged-manifest.json"))
            res=self.pack(stage)
        self.assertEqual(codec.decode((self.d/"out"/REL).read_bytes()),"[UI]\r\nOther=Old override\r\n".encode())
        self.assertEqual(res[REL]["reviewed_replacements"],1)

if __name__=="__main__": unittest.main()
