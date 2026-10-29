#!/usr/bin/env python3
"""v131: RankData rebirth labels ONLY (levels 101-200), read-only / offline staging.

Never edits the installed game. Source guard requires the SHA-pinned, installed
v127 RankData.ini. This tool provides --scan, --self-test, --stage-output;
there is deliberately no --apply, --install, or --restore mode.
The game's current v130 UI package, prior version backups, ranks 1-100,
XP thresholds, nodes, skills, icons and item rewards remain untouched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import zlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

if not __debug__:
    raise RuntimeError("Python -O removes assertions; refusing execution")

SOURCE_SIZE=3108
SOURCE_SHA="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
KEY=b"TGAMEINIFILESKEY"
MAGIC=b"\xf4"*4
RECORD=re.compile(
    rb'(?m)^[ \t]*RankDatas[ \t]*=[ \t]*\([ \t]*Level[ \t]*=[ \t]*(\d+)[ \t]*,[ \t]*RankName[ \t]*=[ \t]*"([^"]*)"'
)
# Each Chinese title occurs exactly 10 times in records 101..200.
# ASCII labels intentionally compact to fit existing 180px-ish medal nameplates.
TITLES=(
    ("\u9ed1\u94c1\u5927\u5143\u5e05","Black Iron Marshal"),
    ("\u94a2\u94c1\u5927\u5143\u5e05","Steel Marshal"),
    ("\u9752\u94dc\u5927\u5143\u5e05","Bronze Marshal"),
    ("\u767d\u94f6\u5927\u5143\u5e05","Silver Marshal"),
    ("\u9ec4\u91d1\u5927\u5143\u5e05","Gold Marshal"),
    ("\u767d\u91d1\u5927\u5143\u5e05","Platinum Marshal"),
    ("\u94bb\u77f3\u5927\u5143\u5e05","Diamond Marshal"),
    ("\u81f3\u5c0a\u5927\u5143\u5e05","Supreme Marshal"),
    ("\u5dc5\u5cf0\u5927\u5143\u5e05","Pinnacle Marshal"),
    ("\u4e09\u519b\u5927\u7edf\u5e05","Commander-in-Chief"),
)
assert len(TITLES)==len({zh for zh,_ in TITLES})==10
assert len({en for _,en in TITLES})==10
assert all(en.isascii() and len(en)<=19 and not any(x in en for x in ('"','\r','\n')) for _,en in TITLES)

def digest(data:bytes)->str:
    return hashlib.sha256(data).hexdigest()

def unpack_f4(blob:bytes)->bytes:
    assert blob[:4]==MAGIC and (len(blob)-4)%16==0
    dec=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
    payload=dec.update(blob[4:])+dec.finalize()
    needed=struct.unpack_from("<I",payload)[0]
    assert 0<needed<2_000_000
    z=zlib.decompressobj()
    plaintext=z.decompress(payload[4:],needed+1)+z.flush()
    assert z.eof and len(plaintext)==needed
    return plaintext

def pack_f4(plain:bytes)->bytes:
    raw=struct.pack("<I",len(plain))+zlib.compress(plain)
    raw+=b"\x00"*((-len(raw))%16)
    enc=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
    result=MAGIC+enc.update(raw)+enc.finalize()
    assert unpack_f4(result)==plain
    return result

def rows(data:bytes):
    matches=list(RECORD.finditer(data))
    assert len(matches)==201,(len(matches),"RankDatas count changed")
    assert [int(m.group(1)) for m in matches]==list(range(201))
    return matches

def expected_pairs():
    out={}
    for g,(old,new) in enumerate(TITLES):
        assert old.encode("gbk").decode("gbk")==old
        for level in range(101+g*10,111+g*10):
            assert level not in out
            out[level]=(old.encode("gbk"),new.encode("ascii"))
    assert set(out)==set(range(101,201))
    return out

def patch(original:bytes):
    assert len(original)==SOURCE_SIZE and digest(original)==SOURCE_SHA,"Installed v127 RankData mismatch"
    plain=unpack_f4(original)
    matches=rows(plain)
    mapping=expected_pairs()
    assert all(re.fullmatch(rb"[ -~]*",m.group(2)) for m in matches[1:101]),"First 100 ranks not ASCII"
    for m in matches:
        level=int(m.group(1))
        if level in mapping:
            assert m.group(2)==mapping[level][0],f"Rebirth source mismatch at rank {level}"
    buf=bytearray()
    pos=0
    replacements=[]
    for m in matches:
        level=int(m.group(1))
        if level not in mapping:
            continue
        start,stop=m.span(2)
        assert start>=pos
        buf.extend(plain[pos:start])
        buf.extend(mapping[level][1])
        pos=stop
        replacements.append(level)
    buf.extend(plain[pos:])
    result=bytes(buf)
    assert replacements==list(range(101,201))
    after=rows(result)
    assert [(m.group(1),m.group(2)) for m in matches[:101]]==[
        (m.group(1),m.group(2)) for m in after[:101]
    ],"The 0-100 RankName range changed"
    # Reverse changed names and prove not one byte of metadata or other text changed.
    reverse=bytearray();pos=0
    for m in after:
        level=int(m.group(1))
        if level not in mapping:
            continue
        assert m.group(2)==mapping[level][1],(level,"English field mismatch")
        start,stop=m.span(2)
        reverse.extend(result[pos:start])
        reverse.extend(mapping[level][0])
        pos=stop
    reverse.extend(result[pos:])
    assert bytes(reverse)==plain,"Unexpected change outside targeted 100 RankName values"
    encoded=pack_f4(result)
    assert unpack_f4(encoded)==result
    summary={
        "source_sha256":SOURCE_SHA,
        "source_size":SOURCE_SIZE,
        "output_sha256":digest(encoded),
        "output_bytes":len(encoded),
        "unpacked_source_bytes":len(plain),
        "unpacked_output_bytes":len(result),
        "modified_levels":replacements,
        "unique_rebirth_names":len(TITLES),
        "english_labels":[en for _,en in TITLES],
        "preserved_0_to_100":True,
        "other_fields_byte_exact":True,
        "game_files_modified":False,
    }
    return encoded,summary

def source_path():
    game=Path("D:/WeGame")
    roots=[p/"TGame" for p in game.iterdir() if p.is_dir() and p.name.endswith("(30)")
           and (p/"TGame/Config/DefaultRankData.ini").is_file()]
    assert len(roots)==1, f"Ambiguous TGame root: {len(roots)}"
    return roots[0]/"Config/DefaultRankData.ini"

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--scan",action="store_true")
    modes.add_argument("--self-test",action="store_true")
    modes.add_argument("--stage-output",type=Path)
    args=ap.parse_args()
    current=source_path()
    src=current.read_bytes()
    content,meta=patch(src)
    print("READ_ONLY_SOURCE",current)
    print("SOURCE_SHA",meta["source_sha256"])
    print("CANDIDATE_SHA",meta["output_sha256"])
    print("CHANGED_LEVELS",len(meta["modified_levels"]),meta["modified_levels"][0],meta["modified_levels"][-1])
    print("FIRST_100_AND_OTHER_FIELDS_BYTE_EXACT")
    print("OUTPUT_SIZE",meta["output_bytes"],"ORIGINAL_SIZE",meta["source_size"])
    if args.self_test:
        assert patch(src)[0]==content
        broken=bytearray(src);broken[100]^=1
        try:
            patch(bytes(broken))
        except AssertionError:
            print("NEGATIVE_SOURCE_GUARD_PASS")
        else:
            raise RuntimeError("Mutated source passed its guard")
        for group in range(10):
            assert len([i for i in meta["modified_levels"] if (i-101)//10==group])==10
        print("SELF_TEST_PASS")
    elif args.scan:
        print("SCAN_PASS_NO_WRITES")
    else:
        dest=args.stage_output.resolve()
        assert dest.parent.is_dir(),"Offline destination folder must already exist"
        assert not dest.is_relative_to(current.parent.parent),"Game-tree output forbidden"
        assert dest!=current
        assert shutil.disk_usage(dest.parent).free>len(content)+10_000_000
        if dest.exists():
            assert dest.read_bytes()==content,"Refusing overwrite of different stage file"
            print("STAGE_EXISTS_VERIFIED",dest)
        else:
            tmp=dest.with_name(dest.name+".v131-incomplete")
            assert not tmp.exists(),"Stale temp; investigate first"
            try:
                with tmp.open("xb") as f:
                    f.write(content);f.flush();os.fsync(f.fileno())
                assert tmp.read_bytes()==content
                os.replace(tmp,dest)
            finally:
                if tmp.exists():tmp.unlink()
            print("OFFLINE_STAGE_WRITTEN_VERIFIED",dest)
        print("NO_INSTALLED_GAME_CHANGES")

if __name__=="__main__":
    main()
