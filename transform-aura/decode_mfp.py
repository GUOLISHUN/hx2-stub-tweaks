# -*- coding: utf-8 -*-
"""
PEAK（.mfp）动画帧离线解码器，纯 Python + Pillow。

.mfp 是 Magic.fsp / ani.fsp 等容器里的单条动画帧包。结构（本机实包对齐）：
- 包头 16B：identify@0 = 'PEAK'；data_off@4 u32（数据区起点，帧偏移相对它）；
  pack_type@8；color_depth@9；version@10 u16；reserved@12/@14。
- ANIINFO 12B @0x10：struct_size u16 / use_color u16 / total_size u32 / total_frame u32。
- 调色板 @0x1C：use_color × 2B，WPixel 16 位：blue=c&0x1f, green=(c>>5)&0x3f, red=(c>>11)&0x1f，
  还原 RGB：red<<3 / green<<2 / blue<<3。
- 帧索引 16B×total_frame，紧跟调色板：fo u32 / fs u32 / offx u16 / offy u16 / w u16 / h u16。
- 帧基址 = data_off + fo（fo 相对数据区，不是文件头偏移）。
- 每帧 RLEHEADER 20B：wFlags@0 u16('GF')；totalSize@2 u32；W@6 u32；H@10 u32；
  nUseColor@14；bHaveAlpha@15；dataOff@16 u32；像素块 = 基址 + dataOff(=20)。
- 每行开头固定跳 2B 行头（不是行长截断）；命令流解满 W 像素。

RLE 命令：
  有 alpha：
    <0x40 透明 rep=cl+1；0x40–7F 单色 rep=cl-0x3f 后跟 1B alpha；
    0x80–BF 连续索引不透明 rep=cl-0x7f；≥0xC0 连续索引+alpha rep=(cl&0x3f)+1。
  无 alpha：
    <0x80 透明 rep=cl+1；0x80–BF 单色 rep=cl-0x7f；≥0xC0 连续 rep=(cl&0x3f)+1。

用法：
    python decode_mfp.py <a.mfp> [out_sheet.png]
    （模块形式：parse_mfp / decode_frame / render）
"""
import struct, os, sys
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')


def parse_mfp(data: bytes):
    assert data[:4] == b'PEAK', data[:4]
    data_off = struct.unpack_from('<I', data, 4)[0]
    struct_size, use_color, total_size, total_frame = struct.unpack_from('<HHII', data, 0x10)
    pal_off = 0x1C
    pal = []
    for k in range(use_color):
        c = struct.unpack_from('<H', data, pal_off + k * 2)[0]
        blue = c & 0x1f; green = (c >> 5) & 0x3f; red = (c >> 11) & 0x1f
        pal.append((red << 3, green << 2, blue << 3))
    frame_idx = pal_off + use_color * 2
    frames = []
    for i in range(total_frame):
        fo, fs, ox, oy, w, h = struct.unpack_from('<IIHHHH', data, frame_idx + i * 16)
        frames.append((fo, fs, ox, oy, w, h))
    return data_off, pal, frames


def decode_frame(data, frame, pal, data_off):
    fo, fs, ox, oy, w, h = frame
    base = data_off + fo
    if base + 20 > len(data):
        return 0, 0, bytearray(), bytearray()
    FW = struct.unpack_from('<I', data, base + 6)[0]
    FH = struct.unpack_from('<I', data, base + 10)[0]
    alpha = data[base + 15]
    dataOff = struct.unpack_from('<I', data, base + 16)[0]
    W = FW or w; H = FH or h
    if W > 2000 or H > 2000 or W <= 0 or H <= 0:
        return 0, 0, bytearray(), bytearray()
    pix = bytearray(W * H * 3); al = bytearray(W * H)
    nPos = base + dataOff; have_alpha = alpha != 0
    for y in range(H):
        if nPos + 2 > len(data):
            break
        nPos += 2  # fixed 2-byte row header
        x = 0
        while x < W:
            if nPos >= len(data):
                break
            c = data[nPos]
            if have_alpha:
                if c < 0x40:
                    nPos += 1; rep = c + 1; x += rep
                elif c < 0x80:
                    nPos += 1; av = data[nPos]; nPos += 1; rep = c - 0x3f
                    r, g, b = pal[0] if pal else (0, 0, 0)
                    for _ in range(rep):
                        if x < W:
                            p = (x + y * W) * 3
                            pix[p] = r; pix[p + 1] = g; pix[p + 2] = b; al[x + y * W] = av
                        x += 1
                elif c < 0xC0:
                    nPos += 1; rep = c - 0x7f
                    for _ in range(rep):
                        idx = data[nPos]; nPos += 1
                        if x < W:
                            r, g, b = pal[idx] if idx < len(pal) else (0, 0, 0)
                            p = (x + y * W) * 3
                            pix[p] = r; pix[p + 1] = g; pix[p + 2] = b; al[x + y * W] = 255
                        x += 1
                else:
                    nPos += 1; rep = (c & 0x3f) + 1
                    for _ in range(rep):
                        idx = data[nPos]; av = data[nPos + 1]; nPos += 2
                        if x < W:
                            r, g, b = pal[idx] if idx < len(pal) else (0, 0, 0)
                            p = (x + y * W) * 3
                            pix[p] = r; pix[p + 1] = g; pix[p + 2] = b; al[x + y * W] = av
                        x += 1
            else:
                if c < 0x80:
                    nPos += 1; rep = c + 1; x += rep
                elif c < 0xC0:
                    nPos += 1; idx = data[nPos]; nPos += 1; rep = c - 0x7f
                    r, g, b = pal[idx] if idx < len(pal) else (0, 0, 0)
                    for _ in range(rep):
                        if x < W:
                            p = (x + y * W) * 3
                            pix[p] = r; pix[p + 1] = g; pix[p + 2] = b; al[x + y * W] = 255
                        x += 1
                else:
                    nPos += 1; rep = (c & 0x3f) + 1
                    for _ in range(rep):
                        idx = data[nPos]; nPos += 1
                        if x < W:
                            r, g, b = pal[idx] if idx < len(pal) else (0, 0, 0)
                            p = (x + y * W) * 3
                            pix[p] = r; pix[p + 1] = g; pix[p + 2] = b; al[x + y * W] = 255
                        x += 1
    return W, H, pix, al


def render(path, outdir):
    data = open(path, 'rb').read()
    data_off, pal, frames = parse_mfp(data)
    imgs = []
    for fr in frames:
        W, H, pix, al = decode_frame(data, fr, pal, data_off)
        if W <= 0:
            continue
        im = Image.frombytes('RGB', (W, H), bytes(pix))
        a = Image.frombytes('L', (W, H), bytes(al))
        im.putalpha(a)
        imgs.append(im)
    if not imgs:
        print(path, 'no frames'); return
    cols = len(imgs); cw = max(i.width for i in imgs); ch = max(i.height for i in imgs)
    sheet = Image.new('RGBA', (cw * cols, ch), (40, 40, 40, 255))
    for i, im in enumerate(imgs):
        sheet.paste(im, (i * cw, 0), im)
    name = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(outdir, name + '_sheet.png')
    sheet.save(out)
    print(out, 'frames=%d' % len(imgs), 'first=%dx%d' % (imgs[0].width, imgs[0].height), 'pal=%d' % len(pal))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit()
    outdir = os.path.dirname(os.path.abspath(sys.argv[1]))
    render(sys.argv[1], outdir)
