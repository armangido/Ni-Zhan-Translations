"""Windows consoles pause the running program when somebody clicks inside the window (QuickEdit), until Enter is
pressed. That looks like a hang, so it is switched off while our tools run."""
import atexit
import os


def no_click_freeze():
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32")
        k.GetStdHandle.restype = wintypes.HANDLE
        k.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        h, mode = k.GetStdHandle(-10 & 0xFFFFFFFF), wintypes.DWORD()
        if k.GetConsoleMode(h, ctypes.byref(mode)) and mode.value & 0x40:
            k.SetConsoleMode(h, (mode.value & ~0x40) | 0x80)      # - ENABLE_QUICK_EDIT_MODE, + ENABLE_EXTENDED_FLAGS
            atexit.register(k.SetConsoleMode, h, mode.value | 0x80)
    except Exception:  # noqa: BLE001 - only a comfort
        pass
