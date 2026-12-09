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


def _encrypt_aes_windows(data: bytes) -> bytes:
    """AES-128-ECB, no padding, via the built-in Windows bcrypt.dll (same key as the decoder)."""
    import ctypes as ct
    from ctypes import wintypes as wt
    bcrypt=ct.WinDLL("bcrypt.dll")
    H=wt.HANDLE; U=wt.ULONG; P=ct.c_void_p
    def api(name,args):
        fn=getattr(bcrypt,name); fn.argtypes=args; fn.restype=ct.c_long; return fn
    open_provider=api("BCryptOpenAlgorithmProvider",[ct.POINTER(H),wt.LPCWSTR,wt.LPCWSTR,U])
    set_property=api("BCryptSetProperty",[H,wt.LPCWSTR,P,U,U])
    get_property=api("BCryptGetProperty",[H,wt.LPCWSTR,P,U,ct.POINTER(U),U])
    generate_key=api("BCryptGenerateSymmetricKey",[H,ct.POINTER(H),P,U,P,U,U])
    encrypt=api("BCryptEncrypt",[H,P,U,P,P,U,P,U,ct.POINTER(U),U])
    destroy_key=api("BCryptDestroyKey",[H])
    close_provider=api("BCryptCloseAlgorithmProvider",[H,U])
    def check(status,what):
        if status!=0:
            raise RuntimeError("Windows CNG %s failed (NTSTATUS=0x%08X)"%(what,status&0xffffffff))
    alg=H(); key=H()
    check(open_provider(ct.byref(alg),"AES",None,0),"open AES")
    try:
        mode=ct.create_unicode_buffer("ChainingModeECB")
        check(set_property(alg,"ChainingMode",ct.cast(mode,P),ct.sizeof(mode),0),"set ECB")
        olen=U(); ret=U()
        check(get_property(alg,"ObjectLength",ct.byref(olen),ct.sizeof(olen),ct.byref(ret),0),"get object size")
        kobj=ct.create_string_buffer(olen.value)
        kmat=ct.create_string_buffer(original.KEY)
        check(generate_key(alg,ct.byref(key),kobj,olen.value,kmat,len(original.KEY),0),"generate key")
        inb=ct.create_string_buffer(data); outb=ct.create_string_buffer(len(data)); written=U()
        check(encrypt(key,inb,len(data),None,None,0,outb,len(data),ct.byref(written),0),"AES encrypt")
        return outb.raw[:written.value]
    finally:
        if key.value: destroy_key(key)
        close_provider(alg,0)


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
        encrypted=_encrypt_aes_windows(payload)
        if len(encrypted)!=len(payload):
            raise ValueError("AES encryption output length mismatch")
        return original.MAGIC+encrypted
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
