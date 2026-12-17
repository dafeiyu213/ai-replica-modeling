# AI 复刻建模 Skill

[![validate](https://github.com/dafeiyu213/ai-replica-modeling/actions/workflows/validate.yml/badge.svg)](https://github.com/dafeiyu213/ai-replica-modeling/actions/workflows/validate.yml)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![skill](https://img.shields.io/badge/format-Agent%20Skill-blue)](SKILL.md)
[![python](https://img.shields.io/badge/python-3.8%2B-3776ab)](scripts/)
[![deps](https://img.shields.io/badge/dependencies-none-lightgrey)](scripts/)
[![release](https://img.shields.io/github/v/release/dafeiyu213/ai-replica-modeling)](https://github.com/dafeiyu213/ai-replica-modeling/releases)

> 让 AI 照着参考图片复刻真实对象与场景：按真实尺寸建，并且能证明它像。
> **v1.1 新增人物高模模式**：分部位高模人物 → 焊接总装 → Humanoid 骨骼绑定与权重 → 服装独立建模 + 碰撞/布料物理（跳起来会飘、会回摆，不粘身）。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/flow-dark.svg">
    <img src="assets/flow-light.svg" width="100%" alt="六步还原建模流程：① 参考图入库与标定 → ② 部件清单拆分 → ③ 1:1 单件建模 → ④ 局部坐标拼装 → ⑤ 多视角对照验收 → ⑥ 一版一改；每步都带出口关卡">
  </picture>
</p>

## 简介

这是一个给 AI 用的**技能包（Skill）**，把「看图建模」这件靠手感的事，变成一条可检查的流水线。

输入是一组参考图片——手机照片、实景漫游截帧、无人机航拍、视频抽帧、产品图、图纸都行；输出是按**真实尺寸**建立的三维对象或场景，外加一整套验收证据：覆盖矩阵、部件清单、逐件尺寸自检、≥10 张同机位对照截图、可回滚的版本链。

自 **v1.1.0** 起支持两种模式（先定档再动工）：

- **默认模式**（建筑 / 室内 / 园区 / 产品 / 道具 / 场景）：按预算控面，低模或实时优先；服装可并入整体。
- **人物高模模式**：**不再沿用「刻意压低面数」的默认**——按 Quads 预算表控上限，优先轮廓精度、关节变形与布料垂坠；人体本体分 8 件建模后**焊接**为连续流形；服装、鞋履、配饰、头发**强制独立网格**；Humanoid 骨架 + 规范权重；固定区跟骨骼、自由区由布料驱动（双网格方案，禁止双重变形）；验收含**动态测试**（跳 / 跑 / 急停 / 转身：滞后 ≥2 帧、2 秒内回摆衰减、无穿透/吸附/弹飞）与**烘焙导出复验**。细则见 [`references/08`](references/08-character-highpoly-rig-cloth.md)。

它要解决的不是「能不能建出来」，而是三个更常见的问题：

1. **比例全错**——先随便建、最后整体缩放到「看起来对」，结果门像玩具、桌椅像模型；
2. **位置全错**——把坐标点当轴线、只凭一张正立面推断平面形状，整栋楼方向反了；
3. **无法验收**——只有好看的渲染图，没有一张能和参考图对上的证据。

六步流程给每一步都设了关卡：缺证据不许开工，缺出处不许定尺寸，缺机位不许验收，缺记录不许升版。

人物高模模式在六步里另有附加关卡：第 4 步多了**焊接总装 / 骨架 / 权重 / 服装碰撞布料**，第 5 步多了**权重与极限姿势 / 动态布料 / 导出复验**，第 6 步多了**清布料缓存重烘**。

不绑定软件，不绑定平台。Blender、three.js、CAD、游戏引擎都适用；实景漫游、无人机航拍、手机拍照都只是「参考图片」的不同来源。

> An agent skill that reconstructs real objects and scenes from reference images at true scale — six gated steps, from evidence intake to versioned verification.

## 目录

- [六步](#六步)
- [人物高模模式](#人物高模模式v11-新增)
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

## 人物高模模式（v1.1 新增）

解决的不是「能不能建出一个人」，而是四个常见问题：**关节一弯就塌**、**权重串/接缝撕裂**、**衣服粘在身上不飘**、**导出后只剩骨骼没有布料**。

| 关卡 | 要求 | 细则 |
|---|---|---|
| 面数 | **不压制面数**；按 Quads 预算表控上限：标准 58k–99k / 上限 100k；影视 140k–220k / 上限 220k；服装 ≥ 表列下限（标准 15k / 影视 50k，且 ≥ 本体下限 30%；Tris≈2×Quads） | `08` §2 |
| 分件 | 本体 8 件（`HEAD / TORSO / ARM_L/R / HAND_L/R / LEG_L/R`）；服装、鞋、腰带、发饰、头发、配饰全部独立成行 | `08` §3、`02` §8 |
| 拓扑 | 四边面优先；肩/肘/膝/腕/指关节 3–7 圈连续环线；**基础网格绑定**，细分/位移/贴图做高模；绑定后不改拓扑 | `08` §5 |
| 总装 | 本体 8 件**焊接**为单一连续流形；服装不焊接、初始净空 3–8 mm 且 > 碰撞外厚 + 布料距离 + 1 mm | `08` §6、`04` §8 |
| 骨架 | Humanoid：`Root→Hips→Spine→Chest→UpperChest→Neck→Head`、四肢 `.L/.R`、五指 3 节；肘膝微屈留 IK 方向 | `08` §7 |
| 权重 | 归一化、无零权重/串权重；每顶点影响数实时 ≤4 / 离线 ≤8；极限姿势（抬臂过顶/屈肘/深蹲/转头/握拳）通过 | `08` §8 |
| 服装物理 | 固定区 Pin + Armature；自由区只 Cloth；推荐双网格（模拟网格 `Armature(固定区)→Cloth`；渲染网格 `Surface Deform→Subdivision→Solidify`）；**禁止双重驱动**；人体碰撞体随骨架变形 | `08` §9–§11 |
| 动态验收 | 原地跳 / 奔跑 ≥2 步态 / 急停 / 转身 90°–180°：自由区滞后 ≥2 帧、2s 内回摆衰减、无穿透/卡关节/持续吸附/弹飞/抖动 | `08` §12、`05` §8 |
| 导出 | 先沉降 30–60 帧再烘焙；改拓扑/权重/碰撞/动作 → 清缓存重烘；Alembic/USD 点缓存；FBX/glTF 不保留布料，实时引擎重建并同动作复验；LOD0–3 共用骨架权重 | `08` §13、`06` §8 |

快速开始：

```bash
python3 scripts/init_project.py ./my-char --name hero01 --kind character --unit m
# 自动建 rig/ cloth/ anim/ bakes/；manifest 预置 16 张下限、15 个必拍视角 + character 档位；parts.csv 带 budget_quads / rig_group / deform_mode
python3 scripts/audit_verification.py ./my-char     # 检查视角覆盖 + 人物分件/服装行/档位记录
```

人物专属失败模式见 [`07` 的 F17–F26](references/07-failure-modes.md)（压制面数、未焊接、高模直接绑定、衣服合并、满权重/无 Pin、双重驱动、净空/碰撞不足、沉降不足、缓存/导出丢失、权重未清理）。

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

装好后重启会话（技能清单在启动时加载）。建筑/场景说「按参考图还原这个建筑」；人物高模说「按参考图做**高模人物**，要能绑骨骼、权重规范、衣服独立并会飘」即可触发（触发词见 `SKILL.md` 头部）。v1.1 安装后需重启会话让新的参考文档与触发词生效。

> 目录名必须是 `reference-image-reconstruction`，与 `SKILL.md` 的 `name` 一致。直接按仓库名克隆成 `ai-replica-modeling` 会导致名字不匹配，安装脚本已处理这一点。
>
> 在 DeepSeek Harness（DSH）里，技能目录是 `~/.dsh/skills/reference-image-reconstruction`：把本仓库内容同步进该目录（或安装到 `~/.workbuddy/skills` / `~/.claude/skills`），重启会话后生效。v1.1 更新了 `SKILL.md` 触发词与 `references/08`，**需重启会话**才会加载新版本。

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

人物高模（`--kind character`）会预置：`shots_required=16`、15 个必拍视角（`front/back/side_left/side_right/three_quarter/face/hand/cloth/rig/weight/wireframe/pose_jump/pose_run/pose_turn/detail`）、容差（结构 ±0.02 m / 细部 ±0.005 m）、`manifest.character`（`face_budget`、`rig=humanoid`、`cloth=true`、A-Pose、足底原点）与 `rig/ cloth/ anim/ bakes/` 目录。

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
│   ├── 07-failure-modes.md            26 个真实失败模式与识别特征（F17–F26 为人物/绑定/服装）
│   └── 08-character-highpoly-rig-cloth.md  人物高模：Quads 预算、Humanoid 骨架、权重、双网格布料、碰撞、动态测试、烘焙导出、验收清单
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

人物高模项目另含 `rig/`（骨架/权重）、`cloth/`（独立服装/碰撞/布料参数）、`anim/`（动态测试动作）、`bakes/`（布料缓存/烘焙），`reports/` 增加 `cloth_dynamics_v<N>.md` 与 `rig_weights_v<N>.md`。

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
7. **面数政策按模式**：建筑/室内/产品/场景控面优先；人物高模不压制面数，按 Quads 预算表控上限——先保轮廓、关节变形与布料垂坠。
8. **人物先焊接、服装不合并**：本体 8 件焊接为连续流形；服装独立网格、固定区跟骨骼、自由区由布料驱动，禁止双重驱动。
9. **动态要能被证明**：服装「会飘」不是形容词——滞后 ≥2 帧、2s 内衰减、无穿透/吸附/弹飞，且导出后复验。

## 常见问题

**没有图纸，只有手机照片能用吗？**
能。用门洞、层高、栏杆、矿泉水瓶做锚点反算（见 `references/01`）。缺鸟瞰就定不了平面形状，那就把平面形状列为推测项，别硬编。

**必须 ≥10 张截图吗？**
这是下限。建筑 12 张、复杂场景 18 张、单件产品 12 张。数量不是目的，覆盖才是：正立面、两个侧面、背面、俯视、拐角、细部，少一格就有一类错误看不见。

**可以用 SU / Rhino / C4D 吗？**
可以。本方法只约束「真实尺寸 + 自己的基准面 + 局部坐标装配 + 从交付物验收」，不约束工具。

**和「拍照建模」（photogrammetry）冲突吗？**
不冲突。摄影测量解决「生成网格」，本方法解决「尺寸对不对、位置对不对、怎么证明」。两者可以叠加：用摄影测量出底模，再用本方法校尺寸与构件。

**为什么建筑要压低面数，人物却不压？**
因为两者的瓶颈不同：建筑/实时场景受 draw call 与三角面预算约束，控面是硬需求；人物的瓶颈是**关节变形与布料垂坠**——环线不够就塌、下摆太稀就出硬折。所以人物高模改用「档位 + 上限」的 Quads 预算（标准 100k / 影视 220k），优先轮廓、关节与布料，不按「省面」砍变形区。

**人物高模必须用 Blender 吗？**
不绑定软件。方法只约束「1:1、A-Pose、8 件焊接、Humanoid 骨架、权重 ≤4/≤8、服装独立 + 固定区/自由区、动态判定」。`references/08` 的 Blender 4.x 数值（布料质量步数、碰撞距离、摩擦 0–100≈系数×10）是参考实现；换软件按参数域换算，并在 `manifest.json` 记录。

**衣服为什么会「粘在身上」？**
常见三种：① 衣服被并进人体或与人体共顶点；② 自由区满权重跟着骨骼走、没设 Pin、没开 Cloth；③ 渲染网格叠了 Armature + Surface Deform 双重驱动。按 `08` §9 与 `07` F20–F22 逐项查。

**人物模式要有动作参考吗？**
要。至少 1 段跳 + 1 段转身的视频抽帧/动作参考；否则「飘得自然」只能靠主观判断，动态验收不成立（`01` 人物覆盖矩阵）。

## 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。最有价值的贡献是**新的失败模式**：你踩过的坑、它的识别特征、以及修法。

## 许可

[MIT](LICENSE) © 2026 dafeiyu213
