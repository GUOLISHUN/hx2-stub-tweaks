# -*- coding: utf-8 -*-
"""按 PID 枚举该进程下的可见窗口（hwnd / 坐标 / 标题）。用法：python enum_pid.py <PID>"""
import ctypes, sys
from ctypes import wintypes

sys.stdout.reconfigure(encoding='utf-8')
target = int(sys.argv[1])
u = ctypes.windll.user32
W = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)


def cb(hwnd, l):
    p = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
    if p.value == target:
        r = wintypes.RECT(); u.GetWindowRect(hwnd, ctypes.byref(r))
        vis = u.IsWindowVisible(hwnd)
        buf = ctypes.create_unicode_buffer(256); u.GetWindowTextW(hwnd, buf, 256)
        print(f"hwnd={hwnd} vis={vis} ({r.left},{r.top},{r.right},{r.bottom}) {buf.value!r}")
    return True


u.EnumWindows(W(cb), 0)
