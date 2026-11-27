import sys
import tempfile
import unittest
from pathlib import Path
import codecs
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr
import transactions
import bind_candidates
from formats import ini

class TranslationTests(unittest.TestCase):
    def test_encoding_round_trip(self):
        text="[UI]\r\nTitle=取消\r\n"
        for enc,bom in [("utf-8",b""),("utf-8",codecs.BOM_UTF8),("utf-16-le",codecs.BOM_UTF16_LE),("utf-16-be",codecs.BOM_UTF16_BE),("gb18030",b"")]:
            raw=bom+text.encode(enc)
            decoded,e,b=ini.decode(raw)
            self.assertEqual(decoded,text)
            self.assertEqual(b+decoded.encode(e),raw)
    def test_exact_preservation(self):
        text='; comment\r\n[UI]\r\nTitle = "取消"  \r\nText="你好 %s {0}"\nOther=(Name="取消",Id=1)\n'
        out,n=ini.replace(text,lambda r:{"取消":"Cancel","你好 %s {0}":"Hello %s {0}"} .get(r.source))
        self.assertEqual(n,2)
        self.assertEqual(out,'; comment\r\n[UI]\r\nTitle = "Cancel"  \r\nText="Hello %s {0}"\nOther=(Name="取消",Id=1)\n')
    def test_tokens(self):
        for src,dst in [("你好 %s","Hello"),("你好 {0}","Hello {1}"),("你好\\n","Hello"),("<b>你好</b>","<i>Hello</i>"),(" 你好","Hello"),("你好","Hello\nKey=x"),("你好",'Hello"'),("你好","你好")]:
            self.assertFalse(ini.valid(src,dst),(src,dst))
        self.assertTrue(ini.valid("<b>你好 %s</b>","<b>Hello %s</b>"))
    def test_context_selector(self):
        rows=ini.records("[UI]\nTitle=取消\nTitle=取消\n")
        overrides={("Config/A.ini","UI","Title",2,"取消"):"Back"}
        self.assertEqual([tr.lookup("Config/A.ini",r,{"取消":"Cancel"},overrides) for r in rows],["Cancel","Back"])
    def test_container_refusal(self):
        with self.assertRaises(ValueError): ini.decode(b"\xf4"*4+b"abc")
    def test_inventory_and_stage(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); root=d/"source"; p=root/"Config"/"A.ini"; p.parent.mkdir(parents=True)
            raw="[UI]\nTitle=取消\n".encode(); p.write_bytes(raw)
            (p.parent/"B.ini").write_bytes(b"\xf4"*4+b"test")
            m=tr.scan(root,"v999")
            self.assertEqual(m["files"]["Config/A.ini"]["format"],"plain_ini")
            self.assertEqual(m["files"]["Config/B.ini"]["format"],"f4_container")
            self.assertEqual(tr.check(root,m),[])
            self.assertEqual(tr.stage(root,m,d/"stage"),1)
            self.assertEqual(p.read_bytes(),raw)
            self.assertFalse((d/"stage/Config/B.ini").exists())
            self.assertEqual((d/"stage/Config/A.ini").read_text(),"[UI]\nTitle=Cancel\n")
            with self.assertRaises(ValueError): tr.stage(root,m,root/"out")
            p.write_bytes(raw+b" ")
            self.assertEqual(tr.check(root,m),["Config/A.ini"])
            with self.assertRaises(ValueError): tr.stage(root,m,d/"stage2")
    def test_transaction_restore(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); root=d/"export"; p=root/"Localization"/"A.cht"; p.parent.mkdir(parents=True)
            raw="[UI]\r\nTitle=取消\r\n".encode()
            p.write_bytes(raw)
            m=tr.scan(root,"v999")
            b=d/"backup"
            self.assertEqual(transactions.apply(root,m,b,tr),1)
            self.assertEqual(p.read_bytes(),b"[UI]\r\nTitle=Cancel\r\n")
            self.assertEqual(transactions.restore(root,b,"v999",tr),1)
            self.assertEqual(p.read_bytes(),raw)
            self.assertEqual(transactions.restore(root,b,"v999",tr),0)
            p.write_bytes(b"unexpected")
            with self.assertRaises(ValueError): transactions.restore(root,b,"v999",tr)
            self.assertEqual(p.read_bytes(),b"unexpected")
    def test_no_binary_apply(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); root=d/"export"; p=root/"Config"/"A.ini"; p.parent.mkdir(parents=True)
            raw=b"\xf4"*4+b"test"
            p.write_bytes(raw)
            with self.assertRaises(ValueError): transactions.apply(root,tr.scan(root,"v999"),d/"backup",tr)
            self.assertEqual(p.read_bytes(),raw)
    def test_duplicate_english_occurrence(self):
        rows=ini.records("[UI]\nTitle=English\nTitle=取消\n")
        self.assertEqual(rows[0].occurrence,2)
    def test_ordered_format_tokens(self):
        self.assertFalse(ini.valid("<b>你好</b>","</b>Hello<b>"))
        self.assertFalse(ini.valid("你好 %s %d","Hello %d %s"))
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError): tr.safe_path(Path(td),"../escape.ini")
    def test_named_localization_tokens(self):
        self.assertTrue(ini.valid("NickName邀请您加入TeamName","NickName invites you to join TeamName"))
        self.assertFalse(ini.valid("NickName邀请您加入TeamName","Someone invites you to join TeamName"))
        self.assertFalse(ini.valid("你好\\z","Hello"))
        self.assertFalse(ini.valid("RePlaceName0你好","Hello RePlaceName1"))
    def test_candidate_binding_requires_unique_exact_match(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            rel="Localization/CHT/Test.cht"
            p=root/rel
            p.parent.mkdir(parents=True)
            groups={(rel,"UI","Title","取消"):[{"english":"Cancel","evidence":"synthetic"}]}
            p.write_text("[UI]\nTitle=English\nTitle=取消\n",encoding="utf-8")
            result=bind_candidates.audit(root,tr.scan(root,"v999"),groups)
            self.assertEqual(result["proposed_bindings"][0]["occurrence"],2)
            self.assertFalse(result["unresolved"])
            p.write_text("[UI]\nTitle=取消\nTitle=取消\n",encoding="utf-8")
            result=bind_candidates.audit(root,tr.scan(root,"v999"),groups)
            self.assertFalse(result["proposed_bindings"])
            self.assertEqual(result["unresolved"][0]["reason"],"ambiguous_source")
            p.write_text("[UI]\nTitle=返回\n",encoding="utf-8")
            result=bind_candidates.audit(root,tr.scan(root,"v999"),groups)
            self.assertEqual(result["unresolved"][0]["reason"],"no_match")
            p.write_bytes(bytes([244])*4+b"test")
            result=bind_candidates.audit(root,tr.scan(root,"v999"),groups)
            self.assertEqual(result["unresolved"][0]["reason"],"unsupported_format")
    def test_recovered_history_hashes(self):
        for item in tr.load(tr.ROOT/"reports/supplemental-history.json")["files"]:
            self.assertEqual(tr.filehash(tr.ROOT/item["archive_path"]),item["sha256"])
        self.assertEqual(len(bind_candidates.candidates()),141)
    def test_archive_coverage(self):
        root=tr.ROOT
        d,_=tr.dictionary()
        self.assertGreaterEqual(len(d),21083)
        for f in (root/"archive/v154").glob("English-Translations-v72-part-*.json"):
            for src in json.loads(f.read_text()):
                if ini.HAN.search(src): self.assertIn(src,d)
if __name__=="__main__": unittest.main()
