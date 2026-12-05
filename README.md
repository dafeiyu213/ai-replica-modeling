# AI 复刻建模 Skill

[![validate](https://github.com/dafeiyu213/ai-replica-modeling/actions/workflows/validate.yml/badge.svg)](https://github.com/dafeiyu213/ai-replica-modeling/actions/workflows/validate.yml)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![skill](https://img.shields.io/badge/format-Agent%20Skill-blue)](SKILL.md)
[![python](https://img.shields.io/badge/python-3.8%2B-3776ab)](scripts/)
[![deps](https://img.shields.io/badge/dependencies-none-lightgrey)](scripts/)
[![release](https://img.shields.io/github/v/release/dafeiyu213/ai-replica-modeling)](https://github.com/dafeiyu213/ai-replica-modeling/releases)

> 让 AI 照着参考图片复刻真实对象与场景：按真实尺寸建，并且能证明它像。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/flow-dark.svg">
    <img src="assets/flow-light.svg" width="100%" alt="六步还原建模流程：① 参考图入库与标定 → ② 部件清单拆分 → ③ 1:1 单件建模 → ④ 局部坐标拼装 → ⑤ 多视角对照验收 → ⑥ 一版一改；每步都带出口关卡">
  </picture>
</p>

## 简介

这是一个给 AI 用的**技能包（Skill）**，把「看图建模」这件靠手感的事，变成一条可检查的流水线。

输入是一组参考图片——手机照片、实景漫游截帧、无人机航拍、视频抽帧、产品图、图纸都行；输出是按**真实尺寸**建立的三维对象或场景，外加一整套验收证据：覆盖矩阵、部件清单、逐件尺寸自检、≥10 张同机位对照截图、可回滚的版本链。

它要解决的不是「能不能建出来」，而是三个更常见的问题：

1. **比例全错**——先随便建、最后整体缩放到「看起来对」，结果门像玩具、桌椅像模型；
2. **位置全错**——把坐标点当轴线、只凭一张正立面推断平面形状，整栋楼方向反了；
3. **无法验收**——只有好看的渲染图，没有一张能和参考图对上的证据。

六步流程给每一步都设了关卡：缺证据不许开工，缺出处不许定尺寸，缺机位不许验收，缺记录不许升版。

不绑定软件，不绑定平台。Blender、three.js、CAD、游戏引擎都适用；实景漫游、无人机航拍、手机拍照都只是「参考图片」的不同来源。

> An agent skill that reconstructs real objects and scenes from reference images at true scale — six gated steps, from evidence intake to versioned verification.

## 目录

- [六步](#六步)
- [安装](#安装)
- [快速开始](#快速开始)
- [仓库结构](#仓库结构)
- [产出物](#产出物)
- [设计原则](#设计原则)
- [常见问题](#常见问题)
- [贡献](#贡献)
- [许可](#许可)

## 六步

| # | 步骤 | 一句话 | 关卡 |
|---|---|---|---|
| 1 | 参考图入库与标定 | 把一堆图变成带机位、带尺度、带覆盖检查的证据集 | 覆盖矩阵无空格 + 至少两个锚点交叉 |
| 2 | 部件清单拆分 | 拆成可单独建、可单独验收的件 | 每件都有尺寸出处 |
| 3 | 1:1 单件建模 | 按真实尺寸造，原点在自己的基准面 | 单件尺寸误差在容差内 |
| 4 | 局部坐标拼装 | 只做变换，不改几何 | 冲突清单为空或已记录偏差 |
| 5 | 多视角对照验收 | 同机位截图，逐张判，≥10 张 | 必须从交付物本体截图 |
| 6 | 一版一改 | 一版只改一处，旧版可回滚 | 缓存键已更新 |

展开见 [SKILL.md](SKILL.md)；每一步的公式、判据与反例见 [`references/`](references/)。

## 安装

一条命令装到本机技能目录（WorkBuddy 默认；`--claude` 装到 Claude Code 的 `~/.claude/skills`）：

```bash
curl -fsSL https://raw.githubusercontent.com/dafeiyu213/ai-replica-modeling/main/install.sh | bash
```

或先看再加执行，更稳妥：

```bash
git clone https://github.com/dafeiyu213/ai-replica-modeling.git /tmp/ai-replica-modeling
bash /tmp/ai-replica-modeling/install.sh          # Windows 用 install.ps1
```

安装脚本做四件事：克隆到 `~/.workbuddy/skills/reference-image-reconstruction`、校验 frontmatter 与目录名一致、跑 `validate_skill.py`、提示重启。已安装过则 `--update` 原地 `git pull`，**不会删除任何文件**。

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

装好后重启会话（技能清单在启动时加载），说「按参考图还原这个建筑」即可触发。

> 目录名必须是 `reference-image-reconstruction`，与 `SKILL.md` 的 `name` 一致。直接按仓库名克隆成 `ai-replica-modeling` 会导致名字不匹配，安装脚本已处理这一点。

## 快速开始

```bash
# 1. 建项目骨架（refs/ parts/ build/ shots/ versions/ reports/ + 清单模板）
python3 scripts/init_project.py ./my-project --name canteen3 --kind building --unit m

# 2. 填三张表：参考图覆盖矩阵、尺度锚点、部件清单
#    refs/manifest.csv · refs/anchors.md · parts.csv
#    然后按第 3、4 步建模与装配

# 3. 出图后审计证据是否齐全（张数 / 命名 / 视角覆盖 / 分辨率 / 清单回填）
python3 scripts/audit_verification.py ./my-project

# 4. 一版一改：快照 + 变更日志 + 缓存键
python3 scripts/bump_version.py ./my-project --note "修正大门朝向"
```

Windows 上把 `python3` 换成 `python`。
`init_project.py` 按对象类型预置覆盖要求：`building` 12 张 / `interior` 10 张 / `product` 12 张 / `scene` 18 张。
`audit_verification.py` 退出码：`0` 通过、`1` 有缺口、`2` 用法或环境错误，可直接接 CI。

## 仓库结构

```
.
├── SKILL.md                     # 技能入口：何时用、六步、硬规则
├── README.md                    # 本文件
├── LICENSE                      # MIT
├── CONTRIBUTING.md
├── CHANGELOG.md
├── install.sh / install.ps1     # 一键安装 / 更新到技能目录
├── .github/workflows/validate.yml   # CI：校验 + 冒烟测试
├── references/                  # 方法细则，按需加载
│   ├── 01-intake-and-calibration.md   覆盖矩阵、机位登记、锚点反算、A/B/C 分级
│   ├── 02-part-decomposition.md       拆分粒度、命名、预算、实例化
│   ├── 03-true-scale-build.md         基准面、参数化、材质语义、尺寸自检
│   ├── 04-local-assembly.md           墙面/地面/里程坐标系、接头、冲突核对
│   ├── 05-verification.md             机位复现、成对比较、缺陷分类
│   ├── 06-versioning.md               版本链、缓存键、回滚、日志写法
│   └── 07-failure-modes.md            16 个真实失败模式与识别特征
├── scripts/                     # 纯标准库，Python 3.8+
│   ├── init_project.py                项目骨架
│   ├── audit_verification.py          验收证据审计
│   ├── bump_version.py                升版快照
│   ├── validate_skill.py              技能包自检（CI 也用它）
│   └── make_diagram.py                生成上面的流程图（浅色 + 深色两份）
├── assets/
│   ├── flow-light.svg / flow-dark.svg 六步流程图，由 make_diagram.py 生成
│   └── templates/              # 可直接复制的表格模板
│       ├── verification-table.md
│       └── change-log-entry.md
└── examples/
    └── canteen-case.md          # 完整案例：一次坐标误读如何演变成整栋反向
```

## 产出物

一个按本方法做完的项目：

```
my-project/
├── refs/          # 参考图 + 覆盖矩阵 + 锚点推算
├── parts/         # 单件
├── build/         # 拼装结果
├── shots/         # v<版本>_<序号>_<视角>.png
├── versions/      # 每版快照，旧版不删
├── reports/       # verification_v<N>.md、compare_v<N>.png
├── manifest.json  # 单位、包络、容差、覆盖要求
├── parts.csv      # 部件清单
└── CHANGELOG.md
```

验收表长这样，判据是数值而不是「像 / 不像」：

| # | 视角 | 缺陷类别 | 判定 | 数值偏差 | 进第 6 步 |
|---|---|---|---|---|---|
| 01 | 正立面 | 材质色 | 可接受 | 幕墙偏青 6% | 否 |
| 07 | 俯视 | 轮廓 | 不通过 | 尾端短 12 m | 是 |

## 设计原则

1. **参考图是唯一事实来源**，不是灵感来源。
2. **每个数字都要有出处**：哪张图、哪个锚点、怎么算的。
3. **1:1 不缩放**：整体缩放是掩盖比例错误，不是修正它。
4. **验收来自交付物**，不是建模视口。
5. **一版一改**：能归因，才能复用。
6. **推测要标注**：看不见的部分允许推测，不允许假装看见。

## 常见问题

**没有图纸，只有手机照片能用吗？**
能。用门洞、层高、栏杆、矿泉水瓶做锚点反算（见 `references/01`）。缺鸟瞰就定不了平面形状，那就把平面形状列为推测项，别硬编。

**必须 ≥10 张截图吗？**
这是下限。建筑 12 张、复杂场景 18 张、单件产品 12 张。数量不是目的，覆盖才是：正立面、两个侧面、背面、俯视、拐角、细部，少一格就有一类错误看不见。

**可以用 SU / Rhino / C4D 吗？**
可以。本方法只约束「真实尺寸 + 自己的基准面 + 局部坐标装配 + 从交付物验收」，不约束工具。

**和「拍照建模」（photogrammetry）冲突吗？**
不冲突。摄影测量解决「生成网格」，本方法解决「尺寸对不对、位置对不对、怎么证明」。两者可以叠加：用摄影测量出底模，再用本方法校尺寸与构件。

## 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。最有价值的贡献是**新的失败模式**：你踩过的坑、它的识别特征、以及修法。

## 许可

[MIT](LICENSE) © 2026 dafeiyu213
