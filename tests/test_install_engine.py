import io,json,sys,tempfile,unittest
from contextlib import redirect_stdout
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr


def part(base,game,pkg,rel,orig,new):
    (game/rel).parent.mkdir(parents=True,exist_ok=True); (game/rel).write_bytes(orig)
    (pkg/rel).parent.mkdir(parents=True,exist_ok=True); (pkg/rel).write_bytes(new)
    (pkg/"private-f4-manifest.json").write_text(json.dumps({"version":"v999","files":{rel:{
        "original_f4_sha256":tr.digest(orig),"private_f4_sha256":tr.digest(new)}}}))
    return {"version":"v999","files":{rel:{"sha256":tr.digest(orig),"size":len(orig),"format":"f4_container"}}}


class EngineInstallTests(unittest.TestCase):
    def run_cli(self,*argv):
        old=sys.argv; sys.argv=["nzqq_tr.py",*argv]
        try:
            with redirect_stdout(io.StringIO()) as out: rc=tr.main()
        finally: sys.argv=old
        return rc,out.getvalue()

    def test_two_part_install_and_uninstall(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); client=d/"client"; tg=client/"TGame"; en=client/"Engine"; pkg=d/"pkg"; bk=d/"bk"
            mt=part(d,tg,pkg/"TGame","Localization/CHT/TGame.cht",b"\xf4tg-orig",b"\xf4tg-new")
            me=part(d,en,pkg/"Engine","Localization/CHT/Engine.cht",b"\xf4en-orig",b"\xf4en-new")
            root=d/"repo"; (root/"versions/v999").mkdir(parents=True)
            (root/"versions/v999/manifest.json").write_text(json.dumps(mt))
            (root/"versions/v999/engine-f4-source-manifest.json").write_text(json.dumps(me))
            old=tr.ROOT; tr.ROOT=root
            try:
                rc,out=self.run_cli("install","--game-dir",str(tg),"--version","v999","--package",str(pkg),"--backup-root",str(bk))
                self.assertIn("DRY RUN",out); self.assertFalse(bk.exists())
                rc,out=self.run_cli("install","--game-dir",str(tg),"--version","v999","--package",str(pkg),"--backup-root",str(bk),"--apply")
                self.assertIn("APPLIED",out)
                self.assertEqual((tg/"Localization/CHT/TGame.cht").read_bytes(),b"\xf4tg-new")
                self.assertEqual((en/"Localization/CHT/Engine.cht").read_bytes(),b"\xf4en-new")
                self.assertTrue((bk/"TGame").is_dir() and (bk/"Engine").is_dir())
                rc,out=self.run_cli("uninstall","--game-dir",str(tg),"--backup-root",str(bk),"--apply")
                self.assertEqual(rc,0)
                self.assertEqual((tg/"Localization/CHT/TGame.cht").read_bytes(),b"\xf4tg-orig")
                self.assertEqual((en/"Localization/CHT/Engine.cht").read_bytes(),b"\xf4en-orig")
            finally:
                tr.ROOT=old

    def test_engine_failure_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); client=d/"client"; tg=client/"TGame"; en=client/"Engine"; pkg=d/"pkg"; bk=d/"bk"
            mt=part(d,tg,pkg/"TGame","Localization/CHT/TGame.cht",b"\xf4tg-orig",b"\xf4tg-new")
            me=part(d,en,pkg/"Engine","Localization/CHT/Engine.cht",b"\xf4en-orig",b"\xf4en-new")
            (en/"Localization/CHT/Engine.cht").write_bytes(b"\xf4patched-by-game")
            root=d/"repo"; (root/"versions/v999").mkdir(parents=True)
            (root/"versions/v999/manifest.json").write_text(json.dumps(mt))
            (root/"versions/v999/engine-f4-source-manifest.json").write_text(json.dumps(me))
            old=tr.ROOT; tr.ROOT=root
            try:
                with self.assertRaises(ValueError):
                    self.run_cli("install","--game-dir",str(tg),"--version","v999","--package",str(pkg),"--backup-root",str(bk),"--apply")
                self.assertEqual((tg/"Localization/CHT/TGame.cht").read_bytes(),b"\xf4tg-orig")
            finally:
                tr.ROOT=old


if __name__=="__main__":
    unittest.main()
