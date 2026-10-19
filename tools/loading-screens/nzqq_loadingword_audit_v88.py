#!/usr/bin/env python3
"""NZQQ v88 loading-word asset audit; read-only for all input packages.

Python 3.12. No game modification, no repacking, no asset redistribution.
UE3 Tencent package layouts are only parsed when their tables validate.
References: assault_fire_convert_v8.bms and NZQQ_CHARACTER_CONVERT.py.
For wrapper AES header failures, the BMS uncompressed manual fallback is
implemented read-only. Its LZO compressed fallback is not yet implemented.
Encrypted headers need an available 'cryptography' module; LZO chunks need
an available lzokay module or OS liblzo2. No dependencies are installed.
"""
import argparse
import ctypes
import ctypes.util
import hashlib
import json
import struct
from pathlib import Path

MAGIC = 0x9E2A83C1
WRAPPERS = {
    0x3E27A8FF: bytes.fromhex("5447414D451FE92C9A971A0CD1F610FB"),
    0x3E27A900: bytes.fromhex("5447414D4555E92C9A971A0CD1F610FB"),
}
MAX_FILE = 512 * 1024 * 1024
MAX_EXPANDED = 512 * 1024 * 1024
TARGETS = ("LoadingWord_Maya_3", "LoadingBG_Maya_3")
SUPPORTED = {(758, 2), (763, 2), (829, 2), (849, 2)}


def u(data, offset, fmt):
    length = struct.calcsize(fmt)
    if offset < 0 or offset + length > len(data):
        raise ValueError("truncated package structure at 0x%x" % offset)
    values = struct.unpack_from(fmt, data, offset)
    return values[0] if len(values) == 1 else values


def fstring(data, offset, name_flags=False):
    count = u(data, offset, "<i")
    if not -65536 <= count <= 65536:
        raise ValueError("invalid FString character count")
    nbytes = count if count >= 0 else -count * 2
    start, end = offset + 4, offset + 4 + nbytes
    if end > len(data):
        raise ValueError("FString exceeds package")
    raw = data[start:end]
    if count > 0 and not raw.endswith(b"\0"):
        raise ValueError("ASCII FString missing terminator")
    if count < 0 and not raw.endswith(b"\0\0"):
        raise ValueError("UTF16 FString missing terminator")
    name = (raw[:-1].decode("latin1") if count > 0 else
            raw[:-2].decode("utf-16le") if count < 0 else "")
    end += 8 if name_flags else 0
    if end > len(data):
        raise ValueError("FName flags truncated")
    return name, end


def unwrap(raw):
    tag = u(raw, 0, "<I")
    if tag == MAGIC:
        return raw, {"kind": "plain"}
    if tag not in WRAPPERS:
        raise ValueError("unknown Tencent/UE3 package magic 0x%08x" % tag)
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    except ImportError as error:
        raise RuntimeError("protected package: cryptography is unavailable") from error
    start = u(raw, 4, "<I")
    length = start - 13
    if length <= 0 or length % 16 or 8 + length > len(raw):
        raise ValueError("invalid protected-header extent")
    decryptor = Cipher(algorithms.AES(WRAPPERS[tag]), modes.ECB()).decryptor()
    plain = decryptor.update(raw[8:8 + length]) + decryptor.finalize()
    decoded = struct.pack("<I", MAGIC) + plain + raw[8 + length:]
    decoded = decoded[:start - 4] + bytes(4) + decoded[start - 4:]
    if len(decoded) != len(raw) or u(decoded, 0, "<I") != MAGIC:
        raise ValueError("protected wrapper decode was inconsistent")
    # On this verified 849/2 zero-chunk header, Tencent's trailing marker
    # sometimes occupies the high byte of the empty directory count.
    if (start == 125 and u(decoded, 4, "<HH") == (849, 2)
            and decoded[12:21] == b"\x05\0\0\0None\0"
            and decoded[113:116] == bytes(3)
            and decoded[116] in (0xc1, 0x96)
            and decoded[121:125] == bytes(4)):
        decoded = decoded[:116] + bytes(1) + decoded[117:]
    return decoded, {"kind": "tencent_protected", "wrapper_tag": hex(tag)}


def uncompress_lzo(source, expected):
    if not 0 < expected <= 16 * 1024 * 1024:
        raise ValueError("invalid LZO block length")
    try:
        import lzokay
    except ImportError:
        name = ctypes.util.find_library("lzo2")
        if not name:
            raise RuntimeError("LZO-1X dependency missing: need lzokay or OS liblzo2")
        dll = ctypes.CDLL(name)
        fn = dll.lzo1x_decompress_safe
        fn.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                       ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p)
        fn.restype = ctypes.c_int
        output = ctypes.create_string_buffer(expected)
        length = ctypes.c_size_t(expected)
        status = fn(source, len(source), output, ctypes.byref(length), None)
        if status != 0 or length.value != expected:
            raise ValueError("LZO-1X returned invalid block")
        return output.raw
    result = lzokay.decompress(source, expected)
    if len(result) != expected:
        raise ValueError("LZO-1X output mismatch")
    return result


def parse(data):
    ver = u(data, 4, "<HH")
    if ver not in SUPPORTED:
        raise ValueError("unsupported UE3 version/licensee %s; no layout guessing" % (ver,))
    folder, pos = fstring(data, 12)
    (flags, nc, no, ec, eo, ic, io, depends, header) = u(data, pos, "<9I")
    if not (0 < nc < 1000000 and 0 <= ic < 1000000 and 0 < ec < 1000000):
        raise ValueError("implausible import/export/name table counts")
    cursor = pos + 36 + 12 + 16
    generations = u(data, cursor, "<I")
    if generations > 1024:
        raise ValueError("invalid generation count")
    cursor += 4 + 12 * generations
    engine, cooked, compression, chunks = u(data, cursor, "<4I")
    cursor += 16
    directory_end = cursor + 16 * chunks
    if chunks > 4096 or directory_end > len(data):
        raise ValueError("invalid compressed chunk directory")
    if chunks:
        if compression != 2 or not flags & 0x02000000:
            raise ValueError("unsupported compression format/flags")
        directory = [u(data, cursor + i * 16, "<4I") for i in range(chunks)]
        total = max(row[0] + row[1] for row in directory)
        if total > MAX_EXPANDED:
            raise ValueError("expanded package exceeds limit")
        if directory[0][2] < directory_end:
            raise ValueError("compressed data overlaps header")
        decoded = bytearray(total)
        expected_offset = no
        for un_offset, un_size, co, declared_size in directory:
            if un_offset != expected_offset or un_size <= 0:
                raise ValueError("invalid logical chunk sequence")
            magic, block_size, compressed, actual = u(data, co, "<4I")
            if magic != MAGIC or actual != un_size or not 0 < block_size <= 16 * 1024 * 1024:
                raise ValueError("unrecognized compressed block header")
            count = (un_size + block_size - 1) // block_size
            entries = [u(data, co + 16 + 8 * i, "<2I") for i in range(count)]
            source = co + 16 + count * 8
            dest = un_offset
            for packed, expanded in entries:
                if packed <= 0 or expanded != min(block_size, un_offset + un_size - dest):
                    raise ValueError("invalid LZO size directory")
                if source + packed > len(data):
                    raise ValueError("compressed block exceeds file")
                block = uncompress_lzo(bytes(data[source:source + packed]), expanded)
                decoded[dest:dest + expanded] = block
                source += packed
                dest += expanded
            if dest != un_offset + un_size or sum(p for p, _ in entries) != compressed:
                raise ValueError("compressed block sums mismatch")
            expected_offset = dest
        prefix = bytearray(data[:cursor - 4])
        prefix += struct.pack("<I", 0) + data[directory_end:directory[0][2]]
        if len(prefix) != no:
            raise ValueError("compressed summary prefix does not align with name table")
        struct.pack_into("<I", prefix, pos, flags & ~0x02000000)
        struct.pack_into("<I", prefix, cursor - 8, 0)
        data = prefix + decoded[no:]
    elif flags & 0x02000000:
        raise ValueError("package claims compressed storage but has no chunks")
    if not (0 < no < io <= eo < depends <= header <= len(data)):
        raise ValueError("invalid table offsets")
    if io + ic * 28 != eo:
        raise ValueError("unexpected import table length")
    names, off = [], no
    for _ in range(nc):
        name, off = fstring(data, off, name_flags=True)
        names.append(name)
    if off != io:
        raise ValueError("name table boundary mismatch")

    def fname(index, instance=0):
        if not (0 <= index < len(names) and instance >= 0):
            raise ValueError("invalid FName reference")
        return names[index] + (("_%d" % (instance - 1)) if instance else "")

    imports = []
    for i in range(ic):
        cp, cpn, cn, cnn, outer, name, instance = u(data, io + 28 * i, "<7i")
        imports.append({"name": fname(name, instance), "outer": outer,
                        "class_name": fname(cn, cnn)})
    exports = []
    off = eo
    for i in range(ec):
        cls, parent, outer, name, number, arch, flags64, size, offset = u(data, off, "<6iQ2i")
        generations = u(data, off + 44, "<I")
        if generations > 1024 or size < 0 or offset < 0 or offset + size > len(data):
            raise ValueError("invalid export layout")
        exports.append({"name": fname(name, number), "class_index": cls,
                        "outer": outer, "index": i + 1, "size": size,
                        "offset": offset})
        off += 68 + 4 * generations
    if off != depends:
        raise ValueError("export table boundary mismatch")

    def ref(index):
        if index == 0:
            return None
        if index < 0 and -index <= len(imports):
            return imports[-index - 1]
        if index > 0 and index <= len(exports):
            return exports[index - 1]
        raise ValueError("unresolved object table index")

    def path_for(index):
        seen, bits = set(), []
        while index:
            if index in seen:
                raise ValueError("cyclic object outer chain")
            seen.add(index)
            item = ref(index)
            bits.append(item["name"])
            index = item["outer"]
        return ".".join(reversed(bits))

    matches = []
    for exp in exports:
        if any(x.lower() in exp["name"].lower() for x in ("loadingword", "loadingbg")):
            cls = ref(exp["class_index"])
            matches.append({
                "name": exp["name"],
                "object_path": path_for(exp["index"]),
                "class_name": cls["name"] if cls else None,
                "serialized_bytes": exp["size"],
                "serialized_offset": exp["offset"],
                "export_index": exp["index"],
                "is_requested": exp["name"].lower() in {s.lower() for s in TARGETS},
            })
    summary = {
        "version": ver[0], "licensee": ver[1], "package_folder": folder,
        "engine_version": engine, "cooked_content_version": cooked,
        "compressed_chunks": chunks,
        "table_counts": {"names": nc, "imports": ic, "exports": ec},
        "loading_texture_exports": matches,
        "exact_target_found": sum(x["name"] == "LoadingWord_Maya_3" and
                                  x["class_name"] == "Texture2D" for x in matches) == 1,
        "safe_to_patch": False,
        "reason": "Texture2D pixel format, mip storage and alpha layout are not validated",
    }
    exact = [row for row in matches if row["is_requested"] and row["class_name"] == "Texture2D"
             and row["name"] == "LoadingWord_Maya_3"]
    payload = None
    if len(exact) == 1 and 0 < exact[0]["serialized_bytes"] <= 64 * 1024 * 1024:
        row = exact[0]
        payload = bytes(data[row["serialized_offset"]:row["serialized_offset"] + row["serialized_bytes"]])
    return summary, payload


def parse_bms_manual_fallback(raw):
    """Validate the exact *uncompressed* fallback in assault_fire_convert_v8.bms.

    Unlike the ordinary UE3 header, this format stores the name/import/export
    directory after a small Tencent wrapper, without a decryptable UE3 summary.
    The BMS converter reconstructs a synthetic 829/2 summary, but we need only
    the genuine tables and original serial offsets. Input bytes are unchanged.

    This is distinct from the BMS LZO-compressed fallback, which is deliberately
    not guessed from an invalid source header.
    """
    if u(raw, 0, "<I") not in WRAPPERS:
        raise ValueError("manual fallback requires Tencent wrapper")
    names_off = u(raw, 4, "<I")
    if not 121 <= names_off <= 0x81 or names_off >= len(raw):
        raise ValueError("not a BMS manual/uncompressed candidate; original +4 = %#x" % names_off)

    names = []
    cursor = names_off
    for _ in range(100000):
        if cursor + 8 > len(raw):
            raise ValueError("manual name table terminator missing")
        if u(raw, cursor + 4, "<I") == 0:
            import_off = cursor
            break
        value, following = fstring(raw, cursor, name_flags=True)
        if not value or following <= cursor or len(value) > 4096:
            raise ValueError("invalid manual name entry")
        names.append(value)
        cursor = following
    else:
        raise ValueError("manual name table too large")
    if not names:
        raise ValueError("manual name table empty")

    def fname(index, number=0):
        if not (0 <= index < len(names)) or number < 0:
            raise ValueError("invalid BMS manual FName reference: %d/%d" % (index, number))
        return names[index] + (("_%d" % (number - 1)) if number else "")

    imports = []
    cursor = import_off
    for _ in range(100000):
        if cursor + 4 > len(raw):
            raise ValueError("manual import directory not terminated")
        if u(raw, cursor, "<i") < 0:
            export_off = cursor
            break
        if cursor + 28 > len(raw):
            raise ValueError("incomplete manual import")
        cp, cpn, cn, cnn, outer, obj, instance = u(raw, cursor, "<7i")
        imports.append({"name": fname(obj, instance), "outer": outer,
                        "class_name": fname(cn, cnn)})
        cursor += 28
    else:
        raise ValueError("manual import directory too large")

    exports = []
    cursor = export_off
    for i in range(100000):
        if cursor + 4 > len(raw):
            raise ValueError("manual export directory not terminated")
        if u(raw, cursor, "<i") >= 0:
            break
        if cursor + 48 > len(raw):
            raise ValueError("incomplete manual export")
        cls, parent, outer, name, number, arch, flags64, size, offset = u(raw, cursor, "<6iQ2i")
        generations = u(raw, cursor + 44, "<I")
        if generations > 1024:
            raise ValueError("unreasonable manual export generation count")
        next_off = cursor + 68 + 4 * generations
        if next_off > len(raw) or size < 0 or offset < 0 or (size and offset + size > len(raw)):
            raise ValueError("manual export payload/table would exceed source file")
        exports.append({"name": fname(name, number), "class_index": cls,
                        "outer": outer, "index": i + 1, "size": size,
                        "offset": offset})
        cursor = next_off
    else:
        raise ValueError("manual export directory too large")
    if not exports:
        raise ValueError("manual export directory empty")

    def ref(index):
        if index == 0:
            return None
        if index < 0 and -index <= len(imports):
            return imports[-index - 1]
        if index > 0 and index <= len(exports):
            return exports[index - 1]
        raise ValueError("invalid manual outer/class index %d" % index)

    def qualified(index):
        seen, parts = set(), []
        while index:
            if index in seen:
                raise ValueError("cyclic manual object outer hierarchy")
            seen.add(index)
            obj = ref(index)
            parts.append(obj["name"])
            index = obj["outer"]
        return ".".join(reversed(parts))

    matches = []
    for exp in exports:
        ref(exp["class_index"])
        ref(exp["outer"])
        if "loadingword" in exp["name"].lower() or "loadingbg" in exp["name"].lower():
            cls = ref(exp["class_index"])
            matches.append({
                "name": exp["name"], "object_path": qualified(exp["index"]),
                "class_name": cls["name"] if cls else None,
                "serialized_bytes": exp["size"], "serialized_offset": exp["offset"],
                "export_index": exp["index"],
                "is_requested": exp["name"].lower() in {x.lower() for x in TARGETS},
            })
    exact = [row for row in matches if row["name"] == "LoadingWord_Maya_3"
             and row["class_name"] == "Texture2D"]
    payload = None
    if len(exact) == 1 and 0 < exact[0]["serialized_bytes"] <= 64 * 1024 * 1024:
        row = exact[0]
        payload = raw[row["serialized_offset"]:row["serialized_offset"] + row["serialized_bytes"]]
    return {
        "parser": "assault_fire_convert_v8.bms manual uncompressed fallback",
        "version": "synthetic BMS converter would set 829/2; original header absent",
        "table_counts": {"names": len(names), "imports": len(imports), "exports": len(exports)},
        "table_offsets": {"name": names_off, "import": import_off, "export": export_off},
        "loading_texture_exports": matches,
        "exact_target_found": len(exact) == 1,
        "safe_to_patch": False,
        "reason": "Actual Texture2D pixel format, mip layout, alpha and runtime loading remain unvalidated",
    }, payload


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--game-dir", type=Path, required=True)
    cli.add_argument("--package", type=Path,
                     help="override auto-selected HUD_Map_Maya_3.upk")
    cli.add_argument("--output", type=Path, default=Path("NZQQ_LoadingWord_v88_Audit.json"))
    cli.add_argument("--extract-target", action="store_true",
                     help="write target export bytes alongside JSON, never modify package")
    args = cli.parse_args()
    game = args.game_dir.expanduser()
    candidates = ([args.package] if args.package else [
        game / "CookedPC/UI/Maps/HUD_Map_Maya_3.upk",
        game / "CookedPC/UI/HUD_Map_Maya_3.upk",
        game / "CookedPC/HUD_Map_Maya_3.upk",
    ])
    path = next((p for p in candidates if p and p.is_file()), None)
    if path is None and not args.package:
        cooked = game / "CookedPC"
        if cooked.is_dir():
            path = next(cooked.rglob("HUD_Map_Maya_3.upk"), None)
    report = {"schema_version": 1, "tool": "nzqq_loadingword_audit_v88",
              "expected_asset": "HUD_Map_Maya_3.LoadingWord_Maya_3",
              "target_map_id": 47, "source_file_modified": False}
    if path is None:
        report.update({"status": "package_not_found",
                       "checked_paths": [str(p) for p in candidates]})
    elif path.stat().st_size > MAX_FILE:
        report.update({"status": "unsupported", "error": "input exceeds 512 MiB scan limit"})
    else:
        raw = path.read_bytes()
        report.update({"filename": path.name, "bytes": len(raw),
                       "sha256": hashlib.sha256(raw).hexdigest()})
        try:
            decoded, wrapper = unwrap(raw)
            report["protection"] = wrapper
            try:
                report["scan"], export_bytes = parse(decoded)
                report["protection"]["conversion_method"] = "AES header decode"
            except ValueError as aes_error:
                # The source QuickBMS script explicitly falls back when its
                # header AES key is incompatible. Never guess on arbitrary
                # parse errors where an apparently valid version is present.
                if not str(aes_error).startswith("unsupported UE3 version/licensee"):
                    raise
                report["protection"]["aes_header_parse_error"] = str(aes_error)
                second = u(raw, 4, "<I")
                report["protection"]["bms_fallback_header_field"] = second
                if second <= 0x81:
                    report["scan"], export_bytes = parse_bms_manual_fallback(raw)
                    report["protection"]["conversion_method"] = "BMS uncompressed manual fallback"
                else:
                    raise ValueError(
                        "AES header invalid; BMS LZO/alternate fallback selected by source +4=%#x; "
                        "this tool does not implement or guess compressed conversion; "
                        "use the existing assault_fire_convert_v8.bms converter" % second
                    )
            report["status"] = "target_export_found" if report["scan"]["exact_target_found"] else "target_not_confirmed"
            if args.extract_target and export_bytes is not None:
                extract_path = args.output.parent / "NZQQ_LoadingWord_Maya_3_v88.export.bin"
                extract_path.parent.mkdir(parents=True, exist_ok=True)
                extract_path.write_bytes(export_bytes)
                report["export_dump"] = {"filename": extract_path.name,
                                         "bytes": len(export_bytes),
                                         "sha256": hashlib.sha256(export_bytes).hexdigest()}
        except (ValueError, RuntimeError, UnicodeError, struct.error) as error:
            report.update({"status": "unsupported", "error": str(error)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("V88 READ-ONLY AUDIT:", report["status"])
    print("REPORT:", args.output.resolve())
    print("No game files modified.")
    return 0 if report["status"] == "target_export_found" else 2


if __name__ == "__main__":
    raise SystemExit(main())
