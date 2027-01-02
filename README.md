# 华夏2 单机桩服 · 本地外观与文案小改动整理

本仓库收录本机自用单机桩服（Python 桩 + 配套客户端）上做过的几项安全可逆改动/排查的
**方法、代码与备份**，便于换机复现和回滚。

> 边界：这里只包含自写桩代码片段、配置改法、素材处理脚本与备份记录；**不含**游戏
> 客户端/服务端二进制（exe、DLL）、数据库备份、他人受保护的资源素材。改动均在本机
> 离线自用环境完成，未连接他人在线私服或官方服。

## 目录结构

```
hx2-stub-tweaks/
├── README.md                          # 本说明
├── tools/
│   ├── rename_server.py               # 改动一：区名/世界名 GUI 小工具
│   └── run_rename.vbs                 # 改动一：隐藏窗口拉起 GUI 的启动器
├── guardian/
│   ├── guardian_local.py              # 改动二：已关闭守护神后的桩代码
│   ├── guardian_local.py.orig.bak     # 改动二：关闭前的原始桩代码（回滚用）
│   ├── backup_hx2_local_guardian.csv   # 改动二：清空前的守护神等级/默契存档
│   └── backup_hx2_local_guardian_services.csv  # 守护神技能研究存档（未删，留存）
├── assets/
│   ├── make_transparent_tga.py        # 改动三：把 TGA 图标改成全透明的脚本
│   └── frame_swap.md                  # 改动三：头像框龙纹圈→普通双圈替换说明
└── transform-aura/                    # 改动四：神魔变身光环/云雾 排查与对齐方法
    ├── README.md                       # 链路定位、编号表、找帧文件方法、写回纪律、死路
    ├── res_xor.py                      # 4B XOR 配置加解密 / roundtrip 校验
    ├── decode_mfp.py                   # PEAK mfp 动画帧离线解码
    ├── fsp_diff.py                     # 两个 fsp 条目清单 + SHA256 差集
    ├── extract_fsp.py                 # 从 fsp 抽编号帧渲染网格图
    ├── gm_req.py                       # 本地 GM socket 探针
    ├── enum_pid.py                     # 按 PID 枚举窗口
    ├── pw_grab.py                      # PrintWindow 直抓受保护窗口
    └── scan_live_path.py               # 32 位宿主扫活进程内存找已加载帧
```

---

## 改动一：区名 / 世界名

### 现象 / 目的
游戏左上角自面板顶部显示「区名 世界名」。需要不改代码、由用户在桌面 GUI 里自行修改。

### 存放在哪里
区名/世界名只存在于两份 `config.ini`（GBK、无 BOM、CRLF）：

- `Client/config.ini`
- `Server/local-coop/instances/client-1/config.ini`

键：
- `REGION=` 区名
- `WORLD=` 世界名

服务端 Python 桩代码不读这两个值；客户端启动时读取，**改完需重启客户端才生效**。

### 做法
`tools/rename_server.py`（tkinter）：
1. 读取当前 `REGION` / `WORLD`，两个输入框显示；
2. 保存前把两份 config.ini 备份到 `tools/rename_backups/YYYYMMDD-HHMMSS/`；
3. 仅替换 `REGION` / `WORLD` 两行，保留其余行、空行和窗口坐标；
4. GBK 编码校验；空值、换行、非 GBK 字符一律拦截。

`tools/run_rename.vbs`：按脚本自身位置推导包根，用隐藏窗口（style 0）调
`Runtime/python/python.exe rename_server.py`。
> 注意：该便携包里的 `pythonw.exe` 无法被 CreateProcess 拉起（实测损坏），所以不要
> 用 pythonw，走 `python.exe` + VBS 隐藏窗口。桌面快捷方式指到 `wscript.exe` + 该 vbs，
> 工作目录设为包根。

### 回滚
到 `tools/rename_backups/` 对应时间目录，把两份 config.ini 复制回原位置即可。

### 备注
GM 工具、启动器、注册页的窗口标题是另外写死在服务端 py 文件里的，**不在本工具范围**。

---

## 改动二：关闭守护神（去掉身旁红色角兽）

### 现象 / 定位
角色身旁跟随一只红橙色双角/长尾火焰小兽。经群友线索 + 本地实测，先后排除战魂、
坐骑、元神、神魔、变身、血系召唤；归属为**守护神（Eudemon）外观**。

- 排查证据：在线号 `pets=[]`、坐骑未激活、变身未激活、神魔 0 级；数据库全表扫描，
  伴随类特征里只有 `hx2_local_guardian` 有 level1 记录。
- 服务端桩本身不发世界实体，只推 `0x436`（等级）/ `0x437`（默契）属性帧；
  模型由客户端原生渲染。

### 改动内容（方案：模型 + 防御一起关，连自动开启一起禁用）
文件：`Server/client_stub/hx2server/guardian_local.py`

| 函数 | 原始行为 | 关闭后 |
|---|---|---|
| `defense()` | 按等级返回基础防御 | 固定返回 `0` |
| `push()` | 下发等级/默契属性帧 | 空实现，不再下发 |
| `enable()` | 自动开启、写存档 | 空操作 |
| `world_ready()` | 开局自动开启/推送 | 空操作 |
| `on_kill()` | 击杀累计默契、推帧 | 空操作 |
| `upgrade()` | 消耗材料升级 | 抛错「守护神功能已关闭」 |
| `menu()` | 显示修炼/升级入口 | 提示功能已关闭 |

原始代码完整保留在 `guardian_local.py.orig.bak`。

### 数据库处理
清空前先导出存档：
- `backup_hx2_local_guardian.csv`：5 条等级/默契记录（character_id, level, rapport）
- `backup_hx2_local_guardian_services.csv`：守护神技能研究记录（**未删除**，留存）

清的是 `hx2_local_guardian` 表的等级/默契记录；`hx2_local_guardian_services` 留存未动。

### 验证
- `stop_game.py` 干净关停整套 → `start_game.py` 重拉；
- GM `guardian` 返回 `level=0, rapport=0, defense=0`；
- 截图比对：角色旁红色角兽簇消失，只剩角色自身红发；会话日志无 Traceback/Exception，
  守护神步骤耗时降到 0.4–0.6ms（空操作）。

### 回滚
1. 把 `guardian_local.py.orig.bak` 复制回 `guardian_local.py`；
2. 从 `backup_hx2_local_guardian.csv` 恢复 5 条等级/默契记录；
3. 重启整套服务端与客户端。

### 信心与未证实项
- 归属守护神：7/10；客户端据等级帧自行渲染模型的机制**未反编译证实**，6/10（低把握部分）。

---

## 改动三：头像框与头像徽标素材

这部分是纯客户端 TGA 素材调整，方法见 `assets/`。

### 3.1 头像框：龙纹圈 → 普通双圈
见 `assets/frame_swap.md`。要点：
- 备份 `NormalWnd2.tga` 为 `.bak-branding`，用同尺寸 `NormalWnd.tga` 普通双圈像素覆盖；
- 只能在我方 **178×87** 画布内换风格；参考端 187×79 整帧直接搬入会错位（已实证回退）。

### 3.2 头像上方徽标：蓝钻＋皇冠 → 全透明
见 `assets/make_transparent_tga.py`。要点：
- 目标素材 `Client/data/Pic/ActorInfo/SuperBlue.tga`（16×16，RGBA）；
- 脚本备份原件为 `.bak-branding`，再把该 TGA 写成全透明（尺寸/位深不变，校验 alpha 全 0）；
- 灰色未激活态 `SuperBlueOut.tga` 未改动；若画面仍显示灰色图标，再对它执行同一脚本。

> 其他框体（银刺 `SuperWnd.tga`、金饰 `SuperWnd2.tga`、迷你 `StatusWnd.tga`）未改动。

### 素材侧不可改的部分（已核实）
自面板在屏幕上的锚点坐标、头像/名字/血条/角标的内部偏移，编译在 `WndMgr.dll` /
`hxgame.exe` 和加密资源（`window.res`、`StatusClient.res` 等）里，**没有松盘 ini/XML**
可改。要精确挪动只能反编译改二进制，属高风险、不易回滚，本机自用不建议硬来。

---

## 改动四：神魔变身光环/云雾 排查与对齐

完整方法、编号表、配置链路、找帧文件方法、写回纪律与已排除死路，见
`transform-aura/README.md`。配套可复用脚本在同目录。

要点：
- 链路：skill.res 变身技能 → StatusClient 状态（PicID/LightEffect）→ Skill_View 外观
  （magicid/run/particle）→ magic.res 锚点循环 → Magic.fsp 内 .mfp 帧。
- 特效帧多封在 `data\Res\Magic.fsp`（PACK 容器，BLCK 块），散盘只在 `data\Pic\RES\MAGIC\`；
  现成查看器 PackViewer 在英雄岛工具集目录，命令行抽取用 `extract_fsp.py`。
- 配置是 4B 轮转 XOR，改前备份、只动数值、改完重启重载；本地 parse 过 ≠ 客户端接受。
- 已排除：我方不缺魔法帧（双方哈希一致）；SV 加密配置离线不可解；公开渠道无现成解码器/源码。

---

## 通用原则
- 任何文件改动前先备份（同目录 `.bak-branding` / `.bak-guardian-off` 或时间目录）。
- 涉及服务端代码改完：`save_all` 存档 → 干净关停 → 重拉 → GM 探针 + 截图复核。
- 涉及客户端素材：改完重启客户端生效；素材尺寸/位深必须保持原样，跨尺寸整图替换会错位。
- 未把握的推断在各节「信心」处单独标注，不与实测结论混写。
