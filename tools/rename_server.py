# -*- coding: utf-8 -*-
"""华夏2 单机桩 · 区名 / 世界名 设置小工具

只改两份 config.ini 里的 REGION（区名）和 WORLD（世界名），GBK 编码写回，
保留其余行、空行和窗口坐标不变；每次保存前自动备份到 tools\rename_backups\。

注意：
- 改完需要重启客户端才会在游戏左上角生效。
- 本工具只管 config.ini 的区名/世界名；GM 工具、启动器窗口标题是另外写死在
  服务端 py 文件里的，不在本工具范围。
"""
import datetime
import pathlib
import re
import shutil
import sys
import tkinter as tk
from tkinter import ttk, messagebox

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIGS = [
    ROOT / "Client" / "config.ini",
    ROOT / "Server" / "local-coop" / "instances" / "client-1" / "config.ini",
]
BACKUP_DIR = ROOT / "tools" / "rename_backups"
ENC = "gbk"

REGION_RE = re.compile(r"^(\s*REGION\s*=\s*).*$", re.M)
WORLD_RE = re.compile(r"^(\s*WORLD\s*=\s*).*$", re.M)


def read_config(path: pathlib.Path):
    """返回 (文本, 区名, 世界名)。文件缺失返回空串。"""
    if not path.exists():
        return "", "", ""
    text = path.read_text(encoding=ENC)
    region = world = ""
    for line in text.splitlines():
        m = REGION_RE.match(line)
        if m:
            region = line.split("=", 1)[1].strip()
        m = WORLD_RE.match(line)
        if m:
            world = line.split("=", 1)[1].strip()
    return text, region, world


def set_value(text: str, pat: re.Pattern, value: str) -> str:
    new, n = pat.subn(lambda m: m.group(1) + value, text)
    if n == 0:
        new = text.rstrip("\r\n") + "\r\n" + pat.pattern.split("\s")[0].strip("^\s*") + "=" + value + "\r\n"
    return new


def backup_one(path: pathlib.Path, stamp: str) -> pathlib.Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"{path.stem}.{stamp}{path.suffix}"
    shutil.copy2(path, dst)
    return dst


def main():
    root = tk.Tk()
    root.title("华夏2 · 区名 / 世界名设置")
    root.resizable(False, False)

    # 读当前值（以实例那份为准展示；两份应一致）
    _, cur_region, cur_world = read_config(CONFIGS[1])
    if not cur_region:
        _, cur_region, cur_world = read_config(CONFIGS[0])

    frm = ttk.Frame(root, padding=16)
    frm.grid(sticky="nsew")

    ttk.Label(frm, text="区名（REGION）：").grid(row=0, column=0, sticky="w", pady=6)
    region_var = tk.StringVar(value=cur_region)
    region_entry = ttk.Entry(frm, textvariable=region_var, width=28)
    region_entry.grid(row=0, column=1, sticky="w", pady=6)

    ttk.Label(frm, text="世界名（WORLD）：").grid(row=1, column=0, sticky="w", pady=6)
    world_var = tk.StringVar(value=cur_world)
    world_entry = ttk.Entry(frm, textvariable=world_var, width=28)
    world_entry.grid(row=1, column=1, sticky="w", pady=6)

    paths = "\n".join(str(p) for p in CONFIGS)
    ttk.Label(frm, text="将写回以下文件：", foreground="#555").grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 2))
    ttk.Label(frm, text=paths, foreground="#555", justify="left").grid(row=3, column=0, columnspan=2, sticky="w")

    status = tk.StringVar(value="")
    ttk.Label(frm, textvariable=status, foreground="#0a0", wraplength=360).grid(row=5, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def on_save():
        region = region_var.get().strip()
        world = world_var.get().strip()
        if not region or not world:
            messagebox.showwarning("提示", "区名和世界名都不能为空。")
            return
        if "\n" in region or "\r" in region or "\n" in world or "\r" in world:
            messagebox.showwarning("提示", "名称里不能含换行。")
            return
        try:
            region.encode(ENC)
            world.encode(ENC)
        except UnicodeEncodeError:
            messagebox.showwarning("提示", "含有本机 GBK 编码不支持的字符，请换一个写法。")
            return

        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        backups = []
        try:
            for path in CONFIGS:
                if not path.exists():
                    continue
                text, _, _ = read_config(path)
                text = set_value(text, REGION_RE, region)
                text = set_value(text, WORLD_RE, world)
                backups.append(backup_one(path, stamp))
                # newline="" 保留原有 CRLF，不做二次转换
                with open(path, "w", encoding=ENC, newline="") as f:
                    f.write(text)
        except OSError as e:
            messagebox.showerror("保存失败", f"写入文件出错：\n{e}")
            return

        status.set(f"已保存并备份（{stamp}）。重启客户端后生效。")
        messagebox.showinfo("完成", "区名 / 世界名已保存。\n重启客户端后，游戏左上角才会显示新名称。")

    ttk.Button(frm, text="保存并备份", command=on_save).grid(row=4, column=0, columnspan=2, pady=(14, 0))

    root.mainloop()


if __name__ == "__main__":
    main()
