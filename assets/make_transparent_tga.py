# -*- coding: utf-8 -*-
"""把指定 TGA 素材改写为「全透明」并保留原尺寸 / RGBA 32bpp。

用途：去掉头像上方的蓝钻＋皇冠徽标（SuperBlue.tga）这类由客户端默认渲染、
服务端没有开关字段的小图标。改写前自动把原件备份为同名 `.bak-branding`。

用法：
    python make_transparent_tga.py <tga 路径>

示例（在包根目录下）：
    python make_transparent_tga.py Client/data/Pic/ActorInfo/SuperBlue.tga

说明：
- 仅改 alpha 通道为 0；画布尺寸、颜色通道与位深保持原样，避免错位。
- 若需要还原，把 `.bak-branding` 复制回原文件名即可。
- 未改动同目录灰色未激活态素材（SuperBlueOut.tga）；若画面上仍显示灰色图标，
  再对该文件执行同一脚本。
"""
import pathlib
import shutil
import sys

from PIL import Image


def make_transparent(src: pathlib.Path) -> None:
    if not src.exists():
        raise FileNotFoundError(src)

    bak = src.with_name(src.name + ".bak-branding")
    if not bak.exists():
        shutil.copy2(src, bak)

    im = Image.open(src).convert("RGBA")
    w, h = im.size
    transparent = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    transparent.save(src, format="TGA")

    # 校验：重新读回，确认 alpha 通道最大值为 0（全透明）
    check = Image.open(src).convert("RGBA")
    a_min, a_max = check.getchannel("A").getextrema()
    if a_max != 0:
        raise RuntimeError(f"透明化校验失败：{src} 仍有非零 alpha")
    print(f"已透明化 {src}（{w}×{h}），原件备份于 {bak.name}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    make_transparent(pathlib.Path(sys.argv[1]))
