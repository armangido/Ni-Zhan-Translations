#!/usr/bin/env python3
"""Read-only exporter for Ni Zhan / NZQQ F4-protected *.ini configuration files.

Windows: uses Windows' built-in bcrypt.dll for AES (no pip dependencies).
Linux/macOS: uses the system OpenSSL command; no Python packages needed.

By default, decrypted files are saved next to this script.
For folders, they go into a plaintext_ini subfolder next to the script.
This utility NEVER writes back into its input files.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

MAGIC = b"\xf4" * 4
KEY = b"TGAMEINIFILESKEY"  # 16-byte AES-128 key from NZQQ config loader


def _decrypt_aes_windows(data: bytes) -> bytes:
    import ctypes as ct
    from ctypes import wintypes as wt

    bcrypt = ct.WinDLL("bcrypt.dll")
    HANDLE = wt.HANDLE
    ULONG = wt.ULONG
    PVOID = ct.c_void_p

    def api(name: str, args: list[type]):
        fn = getattr(bcrypt, name)
        fn.argtypes = args
        fn.restype = ct.c_long
        return fn

    open_provider = api("BCryptOpenAlgorithmProvider", [ct.POINTER(HANDLE), wt.LPCWSTR, wt.LPCWSTR, ULONG])
    set_property = api("BCryptSetProperty", [HANDLE, wt.LPCWSTR, PVOID, ULONG, ULONG])
    get_property = api("BCryptGetProperty", [HANDLE, wt.LPCWSTR, PVOID, ULONG, ct.POINTER(ULONG), ULONG])
    generate_key = api("BCryptGenerateSymmetricKey", [HANDLE, ct.POINTER(HANDLE), PVOID, ULONG, PVOID, ULONG, ULONG])
    decrypt = api("BCryptDecrypt", [HANDLE, PVOID, ULONG, PVOID, PVOID, ULONG, PVOID, ULONG, ct.POINTER(ULONG), ULONG])
    destroy_key = api("BCryptDestroyKey", [HANDLE])
    close_provider = api("BCryptCloseAlgorithmProvider", [HANDLE, ULONG])

    def check(status: int, operation: str):
        if status != 0:
            raise RuntimeError(f"Windows CNG {operation} failed (NTSTATUS=0x{status & 0xffffffff:08X})")

    algorithm = HANDLE()
    key_handle = HANDLE()
    check(open_provider(ct.byref(algorithm), "AES", None, 0), "open AES")
    try:
        mode = ct.create_unicode_buffer("ChainingModeECB")
        check(set_property(algorithm, "ChainingMode", ct.cast(mode, PVOID), ct.sizeof(mode), 0), "set ECB")

        object_length = ULONG()
        returned = ULONG()
        check(get_property(algorithm, "ObjectLength", ct.byref(object_length), ct.sizeof(object_length), ct.byref(returned), 0), "get object size")
        key_object = ct.create_string_buffer(object_length.value)
        key_material = ct.create_string_buffer(KEY)
        check(generate_key(algorithm, ct.byref(key_handle), key_object, object_length.value, key_material, len(KEY), 0), "generate key")
        input_buffer = ct.create_string_buffer(data)
        output_buffer = ct.create_string_buffer(len(data))
        written = ULONG()
        check(decrypt(key_handle, input_buffer, len(data), None, None, 0, output_buffer, len(data), ct.byref(written), 0), "AES decrypt")
        return output_buffer.raw[:written.value]
    finally:
        if key_handle.value:
            destroy_key(key_handle)
        close_provider(algorithm, 0)


def decrypt_aes_ecb(data: bytes) -> bytes:
    if not data or len(data) % 16:
        raise ValueError(f"AES ciphertext length must be a nonzero multiple of 16 (got {len(data)})")
    if os.name == "nt":
        return _decrypt_aes_windows(data)
    openssl = shutil.which("openssl")
    if openssl is None:
        raise RuntimeError("OpenSSL executable not available (required outside Windows)")
    process = subprocess.run([openssl, "enc", "-aes-128-ecb", "-d", "-nopad", "-K", KEY.hex()],
                             input=data, capture_output=True, check=False)
    if process.returncode:
        raise RuntimeError(f"OpenSSL AES decrypt failed: {process.stderr.decode(errors='replace').strip()}")
    return process.stdout


def decode_f4(data: bytes) -> bytes:
    if not data.startswith(MAGIC):
        raise ValueError("Not an F4-protected INI (missing F4 F4 F4 F4 header)")
    decrypted = decrypt_aes_ecb(data[4:])
    if len(decrypted) < 6:
        raise ValueError("Decrypted payload is too short")
    expected = struct.unpack_from("<I", decrypted, 0)[0]
    if not (0 < expected <= 512 * 1024 * 1024):
        raise ValueError(f"Invalid uncompressed-size prefix: {expected}")
    decompressor = zlib.decompressobj()
    plain = decompressor.decompress(decrypted[4:], expected + 1)
    if len(plain) != expected or not decompressor.eof:
        raise ValueError(f"Decompressed length mismatch: expected {expected}, obtained {len(plain)}")
    return plain


def encode_readable_utf8(data: bytes) -> bytes:
    """Convert common NZQQ config text encodings to UTF-8 for Notepad/VS Code."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16").encode("utf-8-sig")
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return data.decode(encoding).encode("utf-8-sig")
        except UnicodeDecodeError:
            pass
    # If the config is not text, preserve original bytes instead of losing data.
    return data


def main() -> int:
    p = argparse.ArgumentParser(description="Export NZQQ F4-protected .ini files as plaintext (originals unchanged)")
    p.add_argument("source", type=Path, help="One .ini file, or folder to scan recursively")
    p.add_argument("--output", type=Path, help="Optional override: output file for one input, or directory for folder input. Default is beside this script.")
    p.add_argument("--raw", action="store_true", help="Preserve decrypted byte encoding instead of converting to UTF-8")
    a = p.parse_args()
    src = a.source.resolve()
    script_dir = Path(__file__).resolve().parent
    if not src.exists():
        p.error(f"Source does not exist: {src}")

    if src.is_file():
        files = [src]
        dest_root = None
        dest_file = a.output.resolve() if a.output else (script_dir / (src.stem + ".plaintext.ini"))
        if dest_file == src:
            p.error("Output cannot overwrite the input file")
    else:
        files = sorted(src.rglob("*.ini"))
        dest_root = (a.output or script_dir / "plaintext_ini").resolve()
        dest_file = None
        if dest_root == src:
            p.error("Output folder cannot be the input folder")
        if dest_root.is_relative_to(src):
            files = [f for f in files if not f.resolve().is_relative_to(dest_root)]

    ok = skipped = failed = 0
    for path in files:
        try:
            blob = path.read_bytes()
            if not blob.startswith(MAGIC):
                skipped += 1
                continue
            plain = decode_f4(blob)
            if not a.raw:
                plain = encode_readable_utf8(plain)
            dest = dest_file if dest_file else (dest_root / path.relative_to(src))
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(plain)
            print(f"[OK] {path} -> {dest} ({len(plain)} bytes)")
            ok += 1
        except Exception as exc:
            print(f"[ERROR] {path}: {exc}", file=sys.stderr)
            failed += 1
    print(f"\nExported {ok}, skipped {skipped} non-F4 files, errors {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
