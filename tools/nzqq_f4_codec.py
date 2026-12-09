#!/usr/bin/env python3
"""Deterministic NZQQ F4 codec for *private, isolated* translation staging.

The original decoder is preserved unchanged in nzqq_decrypt_f4_ini.py.
Do not install or overwrite game files without separate explicit approval.
"""
import os
import shutil
import struct
import subprocess
import zlib

import nzqq_decrypt_f4_ini as original


def decode(data: bytes) -> bytes:
    return original.decode_f4(data)


def encode(plaintext: bytes) -> bytes:
    if not isinstance(plaintext,bytes) or not (0 < len(plaintext) <= 512 * 1024 * 1024):
        raise ValueError("F4 input must be 1-512 MiB of bytes")
    # Verified against original v155 F4 payloads. Retain the original
    # little-endian raw length, standard zlib level 6, and zero AES padding.
    payload=struct.pack("<I",len(plaintext))+zlib.compress(plaintext,6)
    payload+=b"\0"*((-len(payload)) % 16)
    if os.name=="nt":
        raise RuntimeError("Private F4 encoding requires Linux/macOS with OpenSSL")
    openssl=shutil.which("openssl")
    if openssl is None:
        raise RuntimeError("OpenSSL executable required")
    result=subprocess.run([openssl,"enc","-aes-128-ecb","-e","-nopad",
                           "-K",original.KEY.hex()],
                          input=payload,capture_output=True,check=False)
    if result.returncode:
        raise RuntimeError("OpenSSL AES-128 encrypt failed: "+result.stderr.decode(errors="replace"))
    if len(result.stdout)!=len(payload):
        raise ValueError("AES encryption output length mismatch")
    return original.MAGIC+result.stdout
