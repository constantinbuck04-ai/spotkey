#!/usr/bin/env python3
"""
SpotKey - Spotify per Alt + Mausrad-Klick steuern (Play/Pause), ohne Spotify zu oeffnen.
Nur Windows, keine externen Pakete noetig.
"""

import ctypes
import sys
from ctypes import wintypes

if sys.platform != "win32":
    sys.exit("SpotKey laeuft nur unter Windows.")

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WH_MOUSE_LL = 14
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
VK_MENU = 0x12  # Alt
VK_MEDIA_PLAY_PAUSE = 0xB3
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
LLMHF_INJECTED = 0x01

LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

_swallow_next_up = False
_hook = None


def alt_pressed():
    return bool(user32.GetAsyncKeyState(VK_MENU) & 0x8000)


def send_play_pause():
    user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, KEYEVENTF_EXTENDEDKEY, 0)
    user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)


def cancel_alt_menu():
    # verhindert, dass Alt-Loslassen die Menueleiste des aktiven Fensters aktiviert
    user32.keybd_event(0xFF, 0, 0, 0)
    user32.keybd_event(0xFF, 0, KEYEVENTF_KEYUP, 0)


@HOOKPROC
def mouse_proc(n_code, w_param, l_param):
    global _swallow_next_up
    if n_code >= 0:
        info = ctypes.cast(l_param, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
        if not (info.flags & LLMHF_INJECTED):
            if w_param == WM_MBUTTONDOWN and alt_pressed():
                _swallow_next_up = True
                send_play_pause()
                cancel_alt_menu()
                return 1  # Klick verschlucken
            if w_param == WM_MBUTTONUP and _swallow_next_up:
                _swallow_next_up = False
                return 1
    return user32.CallNextHookEx(_hook, n_code, w_param, l_param)


def main():
    global _hook
    _hook = user32.SetWindowsHookExW(WH_MOUSE_LL, mouse_proc, kernel32.GetModuleHandleW(None), 0)
    if not _hook:
        raise ctypes.WinError(ctypes.get_last_error())
    print("SpotKey laeuft. Alt + Mausrad-Klick = Play/Pause. Beenden mit Strg+C.")
    msg = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    except KeyboardInterrupt:
        pass
    finally:
        user32.UnhookWindowsHookEx(_hook)


if __name__ == "__main__":
    main()
