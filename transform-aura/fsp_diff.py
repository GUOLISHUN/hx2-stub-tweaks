# -*- coding: utf-8 -*-
"""
对比两个 .fsp（PACK 容器）内的帧条目：清单差集 + 共有条目的 SHA256 差集。

.fsp 容器布局（本机实包对齐）：
- 全文件扫描块标识 'BLCK'；块头 0x48 字节。
- 条目名 @0x0C，16B，GBK，NUL 截断。
- @0x28 起四个 u32：sz1, sz2, drel, datrel；取 sz2 为条目大小、datrel 为文件内偏移。

用法：
    python fsp_diff.py <A.fsp> <B.fsp>
输出：仅 A 有 / 仅 B 有 / 双方共有但内容不同。
"""
import struct, re, sys, hashlib

sys.stdout.reconfigure(encoding='utf-8')


def parse(path: str) -> dict:
    f = open(path, 'rb'); f.seek(0, 2); fsz = f.tell(); f.seek(0)
    CH = 1 << 22; pre = b""; off = 0; bl = []
    while True:
        buf = f.read(CH)
        if not buf:
            break
        data = pre + buf; base = off - len(pre); i = 0
        while True:
            j = data.find(b'BLCK', i)
            if j < 0:
                break
            bl.append(base + j); i = j + 1
        pre = data[-4:]; off += len(buf)
    d = {}
    for bo in bl:
        f.seek(bo); b = f.read(0x48)
        if len(b) < 0x48:
            continue
        nb = b[12:28].split(b'\0')[0]
        sz1, sz2, drel, datrel = struct.unpack_from('<IIII', b, 0x28)
        if sz2 >= 0x80000000 or sz2 > 50 * 1024 * 1024:
            continue
        try:
            dec = nb.decode('gbk')
        except Exception:
            continue
        if not re.match(r'^[\w\.\-]+$', dec):
            continue
        d[dec] = (sz2, datrel)
    f.close()
    return d


def _hash(p, off, sz):
    f = open(p, 'rb'); f.seek(off)
    return hashlib.sha256(f.read(sz)).hexdigest()[:10]


def num(k):
    m = re.match(r'(\d+)', k)
    return int(m.group(1)) if m else 0


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit()
    FA, FB = sys.argv[1], sys.argv[2]
    A, B = parse(FA), parse(FB)
    only_a = sorted(set(A) - set(B), key=num)
    only_b = sorted(set(B) - set(A), key=num)
    print("仅 A 有 (%d):" % len(only_a), only_a[:60])
    print("仅 B 有 (%d):" % len(only_b), only_b[:60])
    diff = []
    for k in A:
        if k in B and _hash(FA, A[k][1], A[k][0]) != _hash(FB, B[k][1], B[k][0]):
            diff.append(k)
    print("共有但内容不同 (%d):" % len(diff), sorted(diff, key=num))


if __name__ == '__main__':
    main()
