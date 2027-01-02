# -*- coding: utf-8 -*-
"""
PrintWindow 直抓受保护窗口画面（绕过桌面合成遮挡）。

适用：32 位受保护客户端，桌面 ImageGrab 会被遮挡 / UIPI 拒；PrintWindow 用 GDI 直接
从窗口 DC 取位图，多数情况下可行。用法：
    python pw_grab.py <hwnd> <out.png>
"""
import ctypes, sys
from ctypes import wintypes, Structure, byref
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
u = ctypes.windll.user32; g = ctypes.windll.gdi32


class BMIH(Structure):
    _fields_ = [('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG), ('biHeight', wintypes.LONG),
                 ('biPlanes', wintypes.WORD), ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                 ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG), ('biYPelsPerMeter', wintypes.LONG),
                 ('biClrUsed', wintypes.DWORD), ('biClrImportant', wintypes.DWORD)]


class BMI(Structure):
    _fields_ = [('bmiHeader', BMIH), ('bmiColors', wintypes.DWORD * 3)]


HWND = wintypes.HWND(int(sys.argv[1])); out = sys.argv[2]
r = wintypes.RECT(); u.GetWindowRect(HWND, ctypes.byref(r))
W = r.right - r.left; H = r.bottom - r.top
hdc = u.GetWindowDC(HWND); mem = g.CreateCompatibleDC(hdc)
bmp = g.CreateCompatibleBitmap(hdc, W, H); g.SelectObject(mem, bmp)
ok = u.PrintWindow(HWND, mem, 3)
print("PrintWindow ok=", ok, "size", W, H)
bi = BMI(); bi.bmiHeader.biSize = ctypes.sizeof(BMIH); bi.bmiHeader.biWidth = W
bi.bmiHeader.biHeight = -H; bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 32; bi.bmiHeader.biCompression = 0
buf = ctypes.create_string_buffer(W * H * 4)
g.GetDIBits(mem, bmp, 0, H, buf, byref(bi), 0)
img = Image.frombuffer('RGBA', (W, H), buf, 'raw', 'BGRA', 0, 1)
img.save(out); print("saved", out, img.size)
g.DeleteObject(bmp); g.DeleteDC(mem); u.ReleaseDC(HWND, hdc)
