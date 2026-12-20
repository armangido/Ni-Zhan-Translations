"""Oodle block decoder for the few scoreboard textures the game stores Oodle-compressed (bulk flag 0x100).

The game ships its own Oodle library, Binaries/Win64/oo2core_9_win64.dll beside the TGame folder; on Windows it is
loaded from there with ctypes. NZ_OODLE_LIB may name another library that exports
nzqq_oodle_decompress(src, src_len, dst, dst_len) -> bytes written (used to check the textures on Linux).
Nothing is downloaded or installed: without a usable library the Oodle textures are skipped and the rest installs."""
import ctypes
import os
from pathlib import Path

GAME_DLL = Path("Binaries") / "Win64" / "oo2core_9_win64.dll"


def _checked(raw):
    def decode(src, length):
        dst = ctypes.create_string_buffer(length)
        got = raw(src, len(src), dst, length)
        if got != length:
            raise ValueError("Oodle block: %d of %d bytes" % (got, length))
        return dst.raw
    return decode


def from_library(path):
    fn = ctypes.CDLL(str(path)).nzqq_oodle_decompress
    fn.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    fn.restype = ctypes.c_int
    return _checked(fn)


def from_game_dll(path):
    fn = ctypes.CDLL(str(path)).OodleLZ_Decompress
    s, p = ctypes.c_ssize_t, ctypes.c_void_p
    # OodleLZ_Decompress(comp, compLen, raw, rawLen, fuzzSafe, checkCRC, verbosity, decBufBase, decBufSize,
    #                    callback, callbackData, decoderMemory, decoderMemorySize, threadPhase)
    fn.argtypes = [ctypes.c_char_p, s, p, s, ctypes.c_int, ctypes.c_int, ctypes.c_int, p, s, p, p, p, s, ctypes.c_int]
    fn.restype = s

    def call(src, n, dst, length):
        return fn(src, n, dst, length, 1, 0, 0, None, 0, None, None, None, 0, 3)
    return _checked(call)


def load(game=None):
    """A decode(block, raw_length) -> bytes callable, or None when no Oodle library can be used here."""
    try:
        if os.environ.get("NZ_OODLE_LIB"):
            return from_library(os.environ["NZ_OODLE_LIB"])
        if os.name == "nt" and game:
            dll = Path(game).resolve().parent / GAME_DLL
            if dll.is_file():
                return from_game_dll(dll)
    except (OSError, AttributeError):  # a 32-bit Python cannot load the 64-bit DLL
        return None
    return None
