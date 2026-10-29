"""v132 local-only six Prep tab captions inside native UTGame.u serialised array.

CRITICAL: NOT AN INSTALLER. Exact SHA guards and size-preserving FString
conversion. No changes to game, previous backups, v130 UI or v127/v122.
FArchive string decoding is checked; actual game UI rendering not yet verified.
"""
from pathlib import Path
from hashlib import sha256
import struct
if not __debug__:raise RuntimeError("Do not disable assertions (-O)")
ROOT=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
SRC=ROOT/"CookedPC/UTGame.u"
OUT=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")/"UTGame_v132_SIX_PREP_TABS_OFFLINE_CANDIDATE.u"
SRC_LEN=103963014
SRC_SHA="424caea554fee4683241da9229addea9ab93b796df065f29e4dddee5be601c9e"
FIRST_TEXT_OFFSET=14862905
SIX_STRINGS=[
("猎场","Hunt"),
("塔防","Tower"),
("钢铁战士","Steel"),
("技能","Skill"),
("变异","Mut."),
("宠物觉醒","Pet Awk."),
]
sha=lambda b:sha256(b).hexdigest()
orig=SRC.read_bytes()
assert len(orig)==SRC_LEN and sha(orig)==SRC_SHA
start=FIRST_TEXT_OFFSET-8
assert struct.unpack_from("<i",orig,start)[0]==len(SIX_STRINGS)==6
assert struct.unpack_from("<Q",orig,start-8)[0]==72
cursor=start+4
mut=bytearray(orig)
regions=[]
for old_name,english in SIX_STRINGS:
    size=struct.unpack_from("<i",orig,cursor)[0]
    original_bytes=old_name.encode("utf-16le")+b"\0\0"
    assert size==-(len(old_name)+1) and len(original_bytes)==-size*2
    assert orig[cursor+4:cursor+4+len(original_bytes)]==original_bytes
    payload_length=len(original_bytes)
    # Preserve byte count and serialised-array length exactly:
    # FString negative count = UTF16 code units; positive = ANSI bytes.
    encoded=english.encode("ascii").ljust(payload_length-1,b" ")+b"\0"
    assert len(encoded)==payload_length
    mut[cursor:cursor+4]=struct.pack("<i",payload_length)
    mut[cursor+4:cursor+4+payload_length]=encoded
    regions.append((cursor,cursor+4+payload_length,old_name,english))
    print("STRING",old_name.encode("unicode_escape").decode(),"=>",repr(encoded),"SERIAL_OFFSET",cursor,"COUNT",size,"=>",payload_length)
    cursor+=4+payload_length
assert cursor-start==72 and cursor==FIRST_TEXT_OFFSET-8+72
patched=bytes(mut)
assert len(patched)==SRC_LEN
assert patched[:start]==orig[:start]
assert patched[cursor:]==orig[cursor:]
assert patched[start-8:start]==orig[start-8:start]
assert struct.unpack_from("<i",patched,start)[0]==6
assert struct.unpack_from("<Q",patched,start-8)[0]==72
c=start+4
for name,english in SIX_STRINGS:
    n=struct.unpack_from("<i",patched,c)[0]
    value=patched[c+4:c+4+n]
    assert n>0 and value[-1]==0 and value[:-1].decode("ascii").strip()==english
    c+=4+n
assert c==cursor
diff=[i for i,(a,b) in enumerate(zip(orig,patched)) if a!=b]
assert all(start<=i<cursor for i in diff)
assert len(diff)<120
if OUT.exists():
    assert OUT.read_bytes()==patched,"Will not overwrite changed local candidate"
else:
    OUT.write_bytes(patched)
print("SOURCE_SHA",sha(orig),"PATCHED_SHA",sha(patched))
print("BINARY_SIZE",len(patched),"DIFF_BYTES",len(diff),"ARRAY_SIZE",cursor-start)
print("SOURCE_V130_UPK_AND_INSTALLED_UTGAME_UNMODIFIED")
print("OFFLINE_PROTOTYPE_ONLY_RUNTIME_UNTESTED")
