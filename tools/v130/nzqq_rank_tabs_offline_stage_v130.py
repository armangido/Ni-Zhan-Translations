#!/usr/bin/env python3
"""v130 Rank Chart: guarded scan and LOCAL-OFFLINE UPK staging ONLY.

Does not implement game installation, recovery, rollback, or a live test.
Never writes any file under the game's installation tree. Do not distribute
a staged UPK, which contains proprietary game assets.
"""
from __future__ import annotations
import argparse
import hashlib
import os
from pathlib import Path
import struct

UPK_LEN = 203473453
UPK_SHA = "d595c4e43cb4737bf380d861ea397813c638f4e1c348616f2439fd5ce618f347"
GFX_AT = 1691492
GFX_LEN = 111058
GFX_SHA = "8b246ea41e82793e116b05a8dc83c33db844ebf70ddaf7cf547b58134980ab40"
PATCHED_GFX_SHA = "b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
ACTION_AT = 34786
ACTION_LEN = 5487
LABELS = ("1-20", "21-40", "41-60", "61-80", "81-100", "Rebirth")
if not __debug__:
    raise RuntimeError("Python -O disables safety assertions; refusing execution")

ORIGINAL_CLASSES_HEX = (
    "e696b0e585b5", "e5a3abe5ae98", "e5b089e5ae98",
    "e6a0a1e5ae98", "e5b086e5ae98", "e9ab98e998b6e58583e5b885",
)

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def fix_resource(gfx: bytes) -> tuple[bytes, list[tuple[str, int]]]:
    assert len(gfx) == GFX_LEN and digest(gfx) == GFX_SHA, "GFX version mismatch"
    assert gfx[:4] == b"GFX\x09" and struct.unpack_from("<I", gfx, 4)[0] == GFX_LEN
    original = gfx[ACTION_AT:ACTION_AT + ACTION_LEN]
    assert original[:5] == bytes.fromhex("88e9058400"), "Wrong root ActionConstantPool"
    constant_length = struct.unpack_from("<H", original, 1)[0]
    constant_count = struct.unpack_from("<H", original, 3)[0]
    assert (constant_length, constant_count) == (1513, 132)
    fields = original[5:3 + constant_length].split(b"\0")
    assert len(fields) == 133 and fields[-1] == b""
    assert [fields[i].hex() for i in range(22, 28)] == list(ORIGINAL_CLASSES_HEX)
    assert fields[9] == b"label" and fields[10] == b"RankClass"
    assert fields[8] == b"PageBtnOne"
    assert [fields[i] for i in (11, 12, 13, 14, 15)] == [
        b"PageBtnTwo", b"PageBtnThree", b"PageBtnFour",
        b"PageBtnFive", b"PageBtnSix",
    ]
    replacement_fields = fields[:-1]
    for i, label in enumerate(LABELS):
        replacement_fields[22 + i] = label.encode("ascii")
    replacement_fields.append(b"UNUSED123")  # 9 bytes + NUL = 10 reclaimed bytes
    new_constant_data = b"\0".join(replacement_fields) + b"\0"
    assert len(new_constant_data) == len(original[5:3 + constant_length])
    assert len(replacement_fields) == constant_count + 1
    edited = bytearray(original)
    struct.pack_into("<H", edited, 3, constant_count + 1)
    edited[5:3 + constant_length] = new_constant_data
    changed_setters = []
    for i, btn_id in enumerate((8, 11, 12, 13, 14, 15)):
        prefix = bytes.fromhex("96020008") + bytes([btn_id]) + bytes.fromhex(
            "1c9604000809080a1c"
        )
        indexed_push = (
            bytes.fromhex("96090006") + b"\0" * 8
            if i == 0 else
            bytes.fromhex("96050007") + struct.pack("<I", i)
        )
        expected = prefix + indexed_push + b"\x4e\x4f"
        found = [at for at in range(1518, 1900) if original.startswith(expected, at)]
        assert len(found) == 1, ("Setter mismatch", i, found)
        at = found[0]
        assert original[at + 12:at + 14] == b"\x0a\x1c"
        assert original[at + 14:at + 14 + len(indexed_push)] == indexed_push
        edited[at + 12] = 22 + i       # Read the English constant
        edited[at + 13] = 0x4B         # ToString (stack-neutral on a string)
        edited[at + 14:at + 14 + len(indexed_push)] = (
            b"\x4b" * len(indexed_push)
        )
        edited[at + 14 + len(indexed_push)] = 0x4B
        assert edited[at + 15 + len(indexed_push)] == 0x4F  # SetMember
        changed_setters.append((LABELS[i], at))
    assert len(edited) == ACTION_LEN
    result = bytearray(gfx)
    result[ACTION_AT:ACTION_AT + ACTION_LEN] = edited
    result = bytes(result)
    assert len(result) == GFX_LEN and result[:8] == gfx[:8]
    assert result[:ACTION_AT] == gfx[:ACTION_AT]
    assert result[ACTION_AT + ACTION_LEN:] == gfx[ACTION_AT + ACTION_LEN:]
    assert digest(result) == PATCHED_GFX_SHA, "Unexpected output (abort)"
    return result, changed_setters

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-upk", required=True, type=Path)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--scan", action="store_true", help="No file writes")
    command.add_argument("--stage-output", type=Path, help="Write local-only copy, never installed")
    args = parser.parse_args()
    source = args.source_upk.resolve(strict=True)
    assert source.name.lower() == "tgui_movies_newui.upk", "Unexpected package path"
    if args.stage_output is not None:
        dest = args.stage_output.resolve()
        assert source != dest and not dest.is_relative_to(source.parent.parent.parent), (
            "Refusing destination in the game installation tree"
        )
        assert dest.parent.is_dir(), "Destination directory must already exist"
    binary = source.read_bytes()
    assert len(binary) == UPK_LEN and digest(binary) == UPK_SHA, "UPK guard failed"
    original_gfx = binary[GFX_AT:GFX_AT + GFX_LEN]
    patched_gfx, setters = fix_resource(original_gfx)
    candidate = bytearray(binary)
    candidate[GFX_AT:GFX_AT + GFX_LEN] = patched_gfx
    candidate = bytes(candidate)
    assert len(candidate) == UPK_LEN
    assert candidate[:GFX_AT] == binary[:GFX_AT]
    assert candidate[GFX_AT + GFX_LEN:] == binary[GFX_AT + GFX_LEN:]
    assert candidate[GFX_AT:GFX_AT + GFX_LEN] == patched_gfx
    assert digest(binary) == UPK_SHA  # Last check before any stage write.
    print("VERIFIED SOURCE:", UPK_SHA)
    print("VERIFIED LOCAL RESOURCE:", GFX_SHA)
    print("CANDIDATE RESOURCE:", PATCHED_GFX_SHA)
    print("CANDIDATE PACKAGE:", digest(candidate))
    print("LENGTH DELTA: 0 bytes; unchanged other UPK bytes")
    print("CAPTION PATCH OFFSETS:", setters)
    if args.scan:
        print("SCAN PASS. No files written.")
        return
    if dest.exists():
        assert dest.read_bytes() == candidate, "Existing target differs; refusing overwrite"
        print("STAGE EXISTS AND MATCHES:", dest)
        return
    temp = dest.with_name(dest.name + ".v130-incomplete")
    assert not temp.exists(), "Stale temporary file; refusing overwrite"
    try:
        with temp.open("xb") as f:
            f.write(candidate)
            f.flush()
            os.fsync(f.fileno())
        assert temp.stat().st_size == UPK_LEN
        assert digest(temp.read_bytes()) == digest(candidate)
        os.replace(temp, dest)
    finally:
        if temp.exists():
            temp.unlink()
    print("STAGED LOCAL-ONLY UPK:", dest)
    print("NO INSTALLED GAME FILES CHANGED. NOT APPROVED FOR LIVE INSTALL.")

if __name__ == "__main__":
    main()
