import struct,sys,tempfile,unittest,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import pkgscan as ps

def fstr(s):
    return struct.pack("<i",len(s.encode())+1)+s.encode()+b"\0"

def package(names,exports_payload,comp=0,ver=684):
    """exports_payload: list of (name_index,bytes).  Layout per pkgscan.parse_package."""
    folder=fstr("None")
    hdr_fixed=4+2+2+4+len(folder)+4+28+(16 if ver>=584 else 0)+16+4+8+4+4  # up to and incl. comp+chunks
    hdr_fixed=4+2+2+4+len(folder)+32+(16 if ver>=584 else 0)+16+4+8+4+4
    nt=b"".join(fstr(n)+b"\0"*8 for n in names)
    noff=hdr_fixed
    eoff=noff+len(nt)
    esize=24+8+8+4+4+0+16+4
    payload_off=eoff+esize*len(exports_payload)
    ex=b"";body=b"";cur=payload_off
    for ni,pl in exports_payload:
        ex+=struct.pack("<6i",0,0,0,ni,0,0)+b"\0"*8+struct.pack("<2i",len(pl),cur)+b"\0"*4+struct.pack("<i",0)+b"\0"*16+b"\0"*4
        body+=pl;cur+=len(pl)
    h=struct.pack("<IHHi",ps.PKG_TAG,ver,2,hdr_fixed+len(nt)+len(ex))+folder
    h+=struct.pack("<I7i",0,len(names),noff,len(exports_payload),eoff,0,0,0)
    if ver>=584: h+=b"\0"*16
    h+=b"\0"*16+struct.pack("<i",0)+b"\0"*8+struct.pack("<I",comp)+struct.pack("<i",0)
    assert len(h)==hdr_fixed,(len(h),hdr_fixed)
    return h+nt+ex+body

def tag(code,payload):
    assert len(payload)<63
    return struct.pack("<H",code<<6|len(payload))+payload

def edit(cid,text):
    return tag(37,struct.pack("<H",cid)+b"\0"+struct.pack(">H",0x8000)+b"var\0"+text.encode()+b"\0")

def movie(tags,sig=b"GFX",compress=False):
    body=b"\0"+struct.pack("<HH",0,1)+tags+struct.pack("<H",0)
    size=8+len(body)
    head=sig+bytes([9])+struct.pack("<I",size)
    if compress:
        return (b"CFX" if sig==b"GFX" else b"CWS")+head[3:]+zlib.compress(body)
    return head+body

def pool(*strings):
    body=struct.pack("<H",len(strings))+b"".join(s.encode()+b"\0" for s in strings)
    return tag(12,b"\x88"+struct.pack("<H",len(body))+body+b"\0")

def abc(*strings):
    ab=struct.pack("<HH",16,46)+bytes([1,1,1,len(strings)+1])
    for s in strings: ab+=bytes([len(s.encode())])+s.encode()
    return tag(82,struct.pack("<I",0)+b"x\0"+ab+bytes([0]))

class PkgTests(unittest.TestCase):
    def test_package_export_attribution(self):
        zh="取消按钮"
        pkg=package(["None","你好名","Obj"],[(2,b"\0\0"+zh.encode("utf-16-le")+b"\0\0")])
        info=ps.parse_package(pkg)
        self.assertEqual(info["names"],["None","你好名","Obj"]); self.assertEqual(info["exports"][0][2],"Obj")
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"A.u"; p.write_bytes(pkg)
            rep,rows=ps.scan_file(p,"A.u",{zh})
            self.assertEqual(rep["status"],"ok")
            by={r["text"]:r for r in rows}
            self.assertEqual(by[zh]["export"],"Obj"); self.assertEqual(by[zh]["state"],"covered"); self.assertEqual(by[zh]["encoding"],"utf-16le")
            self.assertEqual(by["你好名"]["export"],"<name-table>"); self.assertEqual(by["你好名"]["state"],"missing")
    def test_unreadable_cases(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            (d/"c.u").write_bytes(package(["None"],[],comp=2))
            (d/"x.u").write_bytes(b"\x01"*100)
            (d/"e.u").write_bytes(b"")
            for n,word in (("c.u","compressed"),("x.u","no UE3"),("e.u","empty")):
                rep,rows=ps.scan_file(d/n,n,set())
                self.assertEqual(rep["status"],"unreadable"); self.assertIn(word,rep["reason"]); self.assertEqual(rows,[])
    def test_partial_when_tables_bad(self):
        pkg=bytearray(package(["None"],[(0,b"x")]))
        struct.pack_into("<i",pkg,pkg.index(struct.pack("<I",ps.PKG_TAG))+8+4+len(fstr("None"))+8,0)  # name offset ->0
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"b.u"; p.write_bytes(bytes(pkg)+"测试文本".encode())
            rep,rows=ps.scan_file(p,"b.u",set())
            self.assertEqual(rep["status"],"partial"); hit=[r for r in rows if "测试文本" in r["text"]]; self.assertEqual(hit[0]["encoding"],"utf-8")

class GfxTests(unittest.TestCase):
    def test_tags_and_raw(self):
        sprite=tag(39,struct.pack("<HH",5,1)+edit(7,"嵌套")+struct.pack("<H",0))
        m=movie(edit(1,"确定")+pool("取消","Latin")+abc("技能")+sprite+tag(33,b"\0\0")+tag(1,b"\0"*0))
        rows,notes,reason=ps.scan_movie(m)
        got={(r["tag"],r["text"]) for r in rows}
        self.assertIn(("DefineEditText","确定"),got); self.assertIn(("DefineEditText","嵌套"),got)
        self.assertIn(("DoAction/constant","取消"),got); self.assertIn(("DoABC/constant","技能"),got)
        self.assertEqual(notes["undecoded_text_tags"],1); self.assertIsNone(reason)
        self.assertEqual([r["id"] for r in rows if r["text"]=="嵌套"],[7])
    def test_compressed_embedded_and_unreadable(self):
        m=movie(edit(1,"确定"),compress=True)
        self.assertEqual(ps.scan_movie(m)[0][0]["text"],"确定")
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/"a.gfx").write_bytes(m); (d/"bad.gfx").write_bytes(b"GFX\x09"+struct.pack("<I",999)+b"\0"*10)
            rep,rows=ps.scan_file(d/"a.gfx","a.gfx",{"确定"})
            self.assertEqual((rep["status"],rows[0]["state"]),("ok","covered"))
            rep,_=ps.scan_file(d/"bad.gfx","bad.gfx",set()); self.assertEqual(rep["status"],"unreadable")
            (d/"p.upk").write_bytes(package(["None","Mov"],[(1,b"abcd"+movie(edit(3,"开始"))+b"zz")]))
            rep,rows=ps.scan_file(d/"p.upk","p.upk",set())
            emb=[r for r in rows if r.get("tag")=="DefineEditText"]
            self.assertEqual(emb[0]["text"],"开始"); self.assertEqual(emb[0]["export"],"Mov"); self.assertEqual(len(rep["embedded_movies"]),1)
    def test_scan_tree_summary_read_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve(); (root/"CookedPC").mkdir()
            (root/"CookedPC/a.gfx").write_bytes(movie(edit(1,"确定")+edit(2,"取消")))
            before=(root/"CookedPC/a.gfx").read_bytes()
            r=ps.scan_tree(root,["CookedPC/**/*.gfx"],{"确定"})
            self.assertEqual(r["summary"]["totals"]["covered"],1); self.assertEqual(r["summary"]["totals"]["missing"],1)
            self.assertEqual((root/"CookedPC/a.gfx").read_bytes(),before)

if __name__=="__main__": unittest.main()
