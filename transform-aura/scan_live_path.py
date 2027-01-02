# -*- coding: utf-8 -*-
"""
活进程内存扫描：找当前真正被加载/请求的 .mfp 帧编号（只读，32 位宿主 Python 跑）。

用法：python scan_live_path.py <PID>
说明：
- OpenProcess 只读 + 查询信息；遍历私有可读区域，正则匹配 `NNNN.mfp`。
- 只认带路径分隔符前缀的实际请求串，排除资源目录里的连号文件名串噪声。
- 重启游戏后 PID / 模块基址（ASLR）会变，先重新枚举。
"""
import ctypes, sys, re
from ctypes import wintypes
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
k32 = ctypes.WinDLL("kernel32.dll")
k32.OpenProcess.restype = wintypes.HANDLE
k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.LPVOID,
                                  ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, ctypes.c_void_p, ctypes.c_uint32]

PID = int(sys.argv[1])
h = k32.OpenProcess(0x0010 | 0x0400, False, PID)
print("h", hex(h) if h else 0)


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", wintypes.LPCVOID), ("AllocationBase", wintypes.LPCVOID),
                ("AllocationProtect", wintypes.DWORD), ("RegionSize", ctypes.c_uint32),
                ("State", wintypes.DWORD), ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]


addr = 0; cnt = Counter(); ctx = {}
pat = re.compile(rb'(\d{2,4})\.mfp')
while addr < 0x7fffffff:
    m = MBI(); n = k32.VirtualQueryEx(h, wintypes.LPCVOID(addr), ctypes.byref(m), ctypes.sizeof(m))
    if not n:
        break
    size = m.RegionSize or 0x1000
    if m.State == 0x1000 and (m.Protect & 4) and size < 0x2000000 and m.Protect not in (1, 2, 16, 32):
        buf = (ctypes.c_char * size)(); got = ctypes.c_uint32(0)
        ok = k32.ReadProcessMemory(h, wintypes.LPCVOID(m.BaseAddress), buf, size, ctypes.byref(got))
        if ok and got.value:
            data = bytes(buf[:got.value])
            for mm in pat.finditer(data):
                s = max(0, mm.start() - 24); e = min(len(data), mm.end() + 4)
                c = data[s:e]
                if b'\\' in c[:mm.start() - s] or b'/' in c[:mm.start() - s]:
                    num = int(mm.group(1)); cnt[num] += 1; ctx.setdefault(num, c)
    addr = (m.BaseAddress or 0) + size
for num, c in cnt.most_common(40):
    print(f"  {num:4d} x{c}  ctx={ctx[num]!r}")
k32.CloseHandle(h)
