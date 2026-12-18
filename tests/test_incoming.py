import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr
import incoming

GAME={"Config/A.ini":"[UI]\nTitle=取消\nOther=新词\nRec=(Name=\"名字\",Id=1)\nRec=(Name=\"名字\",Id=2)\n",
      "Config/B.ini":"[UI]\nTitle=确定\n"}

def make(d):
    root=d/"game"; (root/"Config").mkdir(parents=True)
    for k,v in GAME.items(): (root/k).write_text(v,encoding="utf-8")
    return root,tr.scan(root,"v999")

def tree(p):
    return {x.relative_to(p).as_posix():x.read_bytes() for x in p.rglob("*") if x.is_file()}

def doc(entries): return {"schema":1,"version":"v999","batch":"t","entries":entries}

class IncomingTests(unittest.TestCase):
    def test_equivalence_with_reviewed_all(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); root,m=make(d); (d/"in").mkdir()
            tr.stage(root,m,d/"old",all_reviewed=True)
            ent=incoming.load_all(tr,"v999",d/"in")
            self.assertEqual(ent,[])
            tr.stage(root,m,d/"new",all_reviewed=True,incoming=ent)
            self.assertEqual(tree(d/"old"),tree(d/"new"))
            # an incoming entry equal to an existing translation changes nothing
            (d/"in/a.json").write_text(json.dumps(doc([{"file":"Config/A.ini","section":"UI","key":"Title","source":"取消","english":"Cancel"}])))
            tr.stage(root,m,d/"same",all_reviewed=True,incoming=incoming.load_all(tr,"v999",d/"in"))
            a,b=tree(d/"old"),tree(d/"same")
            self.assertEqual(a.pop("staged-manifest.json") and None,b.pop("staged-manifest.json") and None)
            self.assertEqual(a,b)
            ma,mb=tr.load(d/"old/staged-manifest.json"),tr.load(d/"same/staged-manifest.json")
            self.assertEqual(mb.pop("incoming")["count"],1)
            self.assertEqual(ma,mb)
    def test_new_entries_applied(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); root,m=make(d); (d/"in").mkdir()
            (d/"in/a.json").write_text(json.dumps(doc([
              {"file":"Config/A.ini","section":"UI","key":"Other","source":"新词","english":"New word"},
              {"file":"Config/A.ini","section":"UI","key":"Rec","occurrence":2,"field":"Name","source":"名字","english":"Name2","note":"x"}])))
            tr.stage(root,m,d/"o",all_reviewed=True,incoming=incoming.load_all(tr,"v999",d/"in"))
            out=(d/"o/Config/A.ini").read_text(encoding="utf-8")
            self.assertIn("Other=New word",out); self.assertIn('Name="名字",Id=1',out); self.assertIn('Name="Name2",Id=2',out)
            self.assertEqual(tr.load(d/"o/staged-manifest.json")["files"]["Config/A.ini"]["changes"],3)
            self.assertEqual((root/"Config/A.ini").read_text(encoding="utf-8"),GAME["Config/A.ini"])
    def test_prefixed_array_keys(self):
        text=('[UTGame.TGOnlineLogic]\r\n'
              '+TGMapMappings = (MapIndex = 1,MapName = "樱之都", MapId = 387)\r\n'
              'TGMapMappings=(MapName="樱之都")\r\n'
              '+TGMapMappings = (MapIndex = 2,MapName = "樱之谷", MapId = 388)\r\n')
        e=lambda key,occ,src,eng: dict(file="Config/E.ini",section="UTGame.TGOnlineLogic",key=key,occurrence=occ,field="MapName",source=src,english=eng)
        out,n=incoming.apply_fields("Config/E.ini",text,[e("+TGMapMappings",2,"樱之谷","Sakura Valley"),e("+TGMapMappings",1,"樱之都","Sakura Capital")])
        self.assertEqual(n,2)
        self.assertIn('MapName = "Sakura Capital", MapId = 387',out)
        self.assertIn('MapName = "Sakura Valley", MapId = 388',out)
        self.assertIn('TGMapMappings=(MapName="樱之都")',out)  # unprefixed key is counted separately
    def test_validation(self):
        base={"file":"f","section":"s","key":"k","source":"取消 %d","english":"Cancel %d"}
        incoming.validate(doc([base]),"v999")
        for bad in ({"english":"Cancel"},{"english":"取消 %d"},{"english":""},{"source":"plain","english":"plain"},{"extra":1},{"occurrence":0}):
            with self.assertRaises(ValueError): incoming.validate(doc([dict(base,**bad)]),"v999")
        with self.assertRaises(ValueError): incoming.validate({"schema":1,"version":"v1","entries":[]},"v999")
    def test_conflict_and_duplicate(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); e={"file":"f","section":"s","key":"k","source":"取消","english":"Cancel"}
            (d/"a.json").write_text(json.dumps(doc([e,e])))
            with self.assertRaises(ValueError): incoming.load_all(tr,"v999",d)
            with self.assertRaises(ValueError):
                incoming.merge_bindings({("f","s","k",1,"取消"):"Back"},[dict(e,occurrence=1,field=None)])

if __name__=="__main__": unittest.main()
