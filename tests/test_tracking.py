import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr
import tracking


def log(base,stamp,rel,installed):
    d=base/stamp; d.mkdir(parents=True)
    (d/"install-log.json").write_text(json.dumps({"files":{rel:{"installed_sha256":installed}}}))


class StatusTests(unittest.TestCase):
    def test_all_states_and_read_only(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); root=d/"game"
            (root/"Config").mkdir(parents=True); (root/"CookedPC").mkdir()
            files={"Config/A.ini":"[UI]\nT=取消\n","Config/B.ini":"[UI]\nT=确定\n","Config/C.ini":"[UI]\nT=好\n","Config/D.ini":"[UI]\nT=是\n"}
            for k,v in files.items(): (root/k).write_text(v,encoding="utf-8")
            (root/"CookedPC/X.u").write_bytes(b"code")
            m=tr.scan(root,"v999")
            self.assertNotIn("CookedPC/X.u",m["files"])
            m["files"]["CookedPC/X.u"]={"sha256":tr.digest(b"code"),"size":4,"format":"binary_ui"}
            ours=b"[UI]\nT=Cancel\n"
            (root/"Config/A.ini").write_bytes(ours)
            (root/"Config/B.ini").write_text("[UI]\nT=patched\n",encoding="utf-8")
            (root/"Config/D.ini").unlink()
            (root/"Config/N.ini").write_text("[UI]\nT=新\n",encoding="utf-8")
            (root/"CookedPC/Y.upk").write_bytes(b"new")
            logs=d/"backups"; log(logs,"20260101T000000Z","Config/A.ini",tr.digest(ours))
            before={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
            r=tracking.status(root,m,logs,tr)
            self.assertEqual(r["files"],{"Config/A.ini":"ours-installed","Config/B.ini":"changed-by-game",
                "Config/C.ini":"unchanged","Config/D.ini":"missing","Config/N.ini":"new",
                "CookedPC/X.u":"unchanged","CookedPC/Y.upk":"new"})
            self.assertEqual(before,{p:p.read_bytes() for p in root.rglob("*") if p.is_file()})
            r2=tracking.status(root,m,None,tr)
            self.assertEqual(r2["files"]["Config/A.ini"],"changed-by-game")


class SourceDiffTests(unittest.TestCase):
    def test_diff(self):
        old={"rows":[{"file":"a","section":"s","key":"k","occurrence":1,"source":"一"},
                     {"file":"a","section":"s","key":"j","occurrence":1,"source":"二"},
                     {"file":"a","section":"s","key":"z","occurrence":1,"source":"三"}]}
        new={"rows":[{"file":"a","section":"s","key":"k","occurrence":1,"source":"一"},
                     {"file":"a","section":"s","key":"j","occurrence":1,"source":"二改"},
                     {"file":"a","section":"s","key":"n","occurrence":1,"source":"四"}]}
        r=tracking.source_diff(old,new)
        self.assertEqual(r["counts"],{"added":1,"removed":1,"changed":1,"review_queue":2})
        self.assertEqual(r["review_queue"],sorted(["二改","四"]))
        cat=tracking.source_diff({"entries":[{"id":"a","source":"x"}]},{"entries":[{"id":"a","source":"x"},{"id":"b","source":"y"}]})
        self.assertEqual(cat["counts"]["added"],1)
        with self.assertRaises(ValueError): tracking.source_diff({"entries":[{"id":"a","source":"x"},{"id":"a","source":"y"}]},new)


if __name__=="__main__": unittest.main()
