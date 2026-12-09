import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr
import transactions as tx


def build(d):
    game=d/"game"; (game/"Config").mkdir(parents=True)
    pkg=d/"pkg"; (pkg/"Config").mkdir(parents=True)
    orig={"Config/A.ini":b"\xf4\xf4\xf4\xf4orig-a","Config/B.ini":b"\xf4\xf4\xf4\xf4orig-b"}
    new={"Config/A.ini":b"\xf4\xf4\xf4\xf4new-a","Config/B.ini":b"\xf4\xf4\xf4\xf4new-b"}
    files={}; pf={}
    for k in orig:
        (game/k).write_bytes(orig[k]); (pkg/k).write_bytes(new[k])
        files[k]={"sha256":tr.digest(orig[k]),"size":len(orig[k]),"format":"f4_container"}
        pf[k]={"original_f4_sha256":tr.digest(orig[k]),"private_f4_sha256":tr.digest(new[k])}
    (pkg/"private-f4-manifest.json").write_text(json.dumps({"version":"v999","files":pf}))
    return game,pkg,{"version":"v999","files":files},orig,new


class InstallTests(unittest.TestCase):
    def test_dry_run_install_uninstall(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); game,pkg,m,orig,new=build(d); b=d/"bk"
            r=tx.install(game,m,pkg,b,tr)
            self.assertFalse(r["applied"]); self.assertFalse(b.exists())
            r=tx.install(game,m,pkg,b,tr,apply=True)
            self.assertTrue(r["applied"])
            for k in orig: self.assertEqual((game/k).read_bytes(),new[k])
            log=json.loads((b/r["stamp"]/"install-log.json").read_text())
            self.assertEqual(log["state"],"installed")
            self.assertEqual((b/r["stamp"]/"original/Config/A.ini").read_bytes(),orig["Config/A.ini"])
            self.assertEqual(tx.history(b,tr,game)[0]["current"],{"installed":2})
            # idempotent re-install
            self.assertFalse(tx.install(game,m,pkg,b,tr,apply=True)["applied"])
            # game patches one file
            (game/"Config/B.ini").write_bytes(b"patched")
            r=tx.uninstall(game,b,tr,apply=True)
            self.assertEqual([x["rel"] for x in r["refused"]],["Config/B.ini"])
            self.assertEqual((game/"Config/A.ini").read_bytes(),orig["Config/A.ini"])
            self.assertEqual((game/"Config/B.ini").read_bytes(),b"patched")
            self.assertEqual(tx.history(b,tr)[0]["state"],"partial-uninstall")

    def test_refuses_foreign_target_and_inside_backup(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); game,pkg,m,orig,new=build(d)
            with self.assertRaises(ValueError): tx.install(game,m,pkg,game/"bk",tr,apply=True)
            (game/"Config/A.ini").write_bytes(b"changed")
            with self.assertRaises(ValueError): tx.install(game,m,pkg,d/"bk",tr,apply=True)
            self.assertEqual((game/"Config/A.ini").read_bytes(),b"changed")

    def test_rollback_on_failure(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); game,pkg,m,orig,new=build(d); b=d/"bk"
            real=tx.atomic_replace; calls=[]
            def flaky(path,data):
                calls.append(path.name)
                if len(calls)==2: raise OSError("boom")
                real(path,data)
            tx.atomic_replace=flaky
            try:
                with self.assertRaises(OSError): tx.install(game,m,pkg,b,tr,apply=True)
            finally: tx.atomic_replace=real
            for k in orig: self.assertEqual((game/k).read_bytes(),orig[k])
            self.assertEqual(tx.history(b,tr)[0]["state"],"rolled-back")

    def test_full_uninstall(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); game,pkg,m,orig,new=build(d); b=d/"bk"
            tx.install(game,m,pkg,b,tr,apply=True)
            self.assertFalse(tx.uninstall(game,b,tr)["applied"])
            self.assertTrue(tx.uninstall(game,b,tr,apply=True)["applied"])
            for k in orig: self.assertEqual((game/k).read_bytes(),orig[k])
            self.assertEqual(tx.history(b,tr)[0]["state"],"uninstalled")
            with self.assertRaises(ValueError): tx.uninstall(game,b,tr)

if __name__=="__main__": unittest.main()
