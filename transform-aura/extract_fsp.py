# -*- coding: utf-8 -*-
"""
从 .fsp 容器抽出指定编号的 .mfp 并渲染成帧网格图。

用法：
    python extract_fsp.py <Magic.fsp> <编号> [out.png]

示例：
    python extract_fsp.py Magic.fsp 556 556_sheet.png
"""
import struct, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode_mfp import parse_mfp, decode_frame
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')


def parse_blocks(path: str) -> dict:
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
        if re.match(r'^[\w\.\-]+$', dec):
            d[dec] = (sz2, datrel)
    f.close()
    return d


def render_one(fsp: str, num: str, out_png: str):
    d = parse_blocks(fsp); k = f"{num}.mfp"
    if k not in d:
        print(k, '缺'); return
    sz, off = d[k]
    f = open(fsp, 'rb'); f.seek(off); data = f.read(sz); f.close()
    data_off, pal, frames = parse_mfp(data)
    imgs = []
    for fr in frames:
        W, H, pix, al = decode_frame(data, fr, pal, data_off)
        if W <= 0:
            continue
        im = Image.frombytes('RGB', (W, H), bytes(pix))
        a = Image.frombytes('L', (W, H), bytes(al)); im.putalpha(a)
        imgs.append(im)
    if not imgs:
        print(num, 'no frame'); return
    cw = max(i.width for i in imgs); ch = max(i.height for i in imgs)
    sheet = Image.new('RGBA', (cw * len(imgs), ch), (30, 30, 30, 255))
    for i, im in enumerate(imgs):
        sheet.paste(im, (i * cw, 0), im)
    sheet.save(out_png)
    print(out_png, 'frames=', len(imgs), 'first=', imgs[0].width, 'x', imgs[0].height)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__); sys.exit()
    fsp, num = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(fsp)), f'{num}_sheet.png')
    render_one(fsp, num, out)
