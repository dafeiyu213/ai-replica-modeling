# Changelog

All notable changes to this skill. One version, one change.

## 未发布

### 修复

- `scripts/audit_verification.py`：修复 `--sheet` 生成的对比图路径未写入 `verification_<版本>.md`；补齐 WebP 图像尺寸读取（含短 VP8L 头）；新增「`parts.csv` 尺寸来源不得引用 B/C 级参考图」检查；修复 `source_ref` 把 `front_01/A` 这类「图号/锚点」的锚点字母当成参考图文件名（B 级 `a.png` 会误判所有 A 锚点行）的问题，并支持 `refs/front_01/A` 等带目录写法；`manifest.json` 畸形（非对象、非法版本/张数、非 UTF-8）返回退出码 2 并给出错误信息，不再抛栈；CSV 读取兼容 UTF-8 BOM。
- `scripts/bump_version.py`：升版后保留 `manifest.artifacts` 的源路径（不再改写成快照 basename，避免下一次升版找不到文件）；首次升版不再打印指向不存在的 `versions/v0` 的回滚命令；畸形 `manifest.json` 返回退出码 2（JSON 不是对象、`version` 非整数/布尔/负数、非 UTF-8 同样返回 2，不再抛栈）。
- `scripts/init_project.py`：移除对目标目录中示例文件的删除逻辑（符合「不删除用户文件」约束）；目标路径不是目录时明确拒绝。
- `install.ps1`：技能自检失败时中止安装并返回非零退出码。
- `install.sh`：移除克隆重试前的 `rm -rf`，只让 git 清理自己的半成品；`install.sh` / `install.ps1` 在更新 `git pull` 失败或技能自检失败时保留现有副本并以非零退出码结束，不再打印 `installed` 误报成功；`install.sh --help` 不再把 `set -euo pipefail` 打进帮助文本。
- `.github/workflows/validate.yml`：修复人物模式冒烟测试覆盖 `refs/manifest.csv` 表头导致 A 级参考图检查必然失败的问题；补充升版快照路径复用与 B 级参考图不得作为尺寸来源两条回归用例；再补锚点字母与参考图文件名撞名、畸形 `manifest.json` 返回码 2 两条回归用例。
- 文档：统一「双锚点交叉」过关条件、服装预算下限口径（表列下限 ≥15k/≥50k 且 ≥ 本体下限 30%）与脚本实际审计项；修正人物 16 张下限 / 15 个必拍视角的表述；修正 `01` 锚点示例仍写「单点锚定，未做多锚交叉」与 `05` §7 审计项清单与脚本不一致之处。

## v1.1.0 — 2026-12-17

**人物高模模式**：从「偏低模建筑/场景的按图还原」扩展为**同时支持高模高精度人物**——分部位建模、焊接总装、Humanoid 骨骼绑定与权重、服装独立建模 + 碰撞/布料物理、动态验收。

### 新增

- `references/08-character-highpoly-rig-cloth.md`：人物高模完整细则——Quads 面数预算（标准 58k–99k / 上限 100k；影视 140k–220k / 上限 220k；服装下限按表：标准 ≥15k / 影视 ≥50k，且 ≥ 本体预算下限 30%；Tris≈2×Quads）、本体 8 件（`HEAD/TORSO/ARM_L/R/HAND_L/R/LEG_L/R`）+ 独立服装/鞋/配饰/头发、A-Pose 与足底原点、四边面/关节 3–7 环线/基础网格绑定 + 细分做高模、焊接总装与初始净空 3–8 mm、Humanoid 骨架命名与关节定位、权重清理（≤4 实时 / ≤8 离线、阈值 0.001、归一化）、服装双网格驱动（模拟 `Armature(固定区)→Cloth`；渲染 `Surface Deform→Subdivision→Solidify`）、碰撞体、Blender 4.x 布料参数表（含摩擦 0–100≈系数×10 换算）、动态测试与判定（滞后 ≥2 帧、2s 内衰减、无穿透/吸附/弹飞）、烘焙导出/LOD 与缓存失效、15 项验收清单。
- `SKILL.md`：v1.1.0；frontmatter 描述/触发词加入人物高模（高模人物、角色建模、人物分部位、骨骼绑定、蒙皮权重、独立服装、布料碰撞、衣服飘动等）；新增「模式选择（先定档再动工）」与「人物高模附加关卡」；第 1–6 步与硬规则加入人物要求（面数政策按模式、8 件焊接、服装独立不共顶点、固定区/自由区、禁止双重驱动、影响数 ≤4/≤8、碰撞/净空/动态验收、清缓存重烘）。
- `references/01`–`07` 人物补充：角色覆盖矩阵与身高/头身比锚点（01）、人物分件与服装独立行/预算列（02）、A-Pose/环线/细分/材质语义（03）、焊接/净空/绑定/布料总装（04）、权重/变形/动态/导出验收（05）、布料缓存失效与版本快照（06）、人物失败模式 F17–F26 与分诊（07）。
- `scripts/init_project.py`：`--kind character` —— 建 `rig/ cloth/ anim/ bakes/`，预置 16 张下限与 15 个必拍人物视角（`front/back/side_left/side_right/three_quarter/face/hand/cloth/rig/weight/wireframe/pose_jump/pose_run/pose_turn/detail`）、`manifest.character`（`face_budget` 标准/影视档、`rig=humanoid`、`cloth=true`、A-Pose、足底原点）与 `parts.csv` 扩展列（`budget_quads,rig_group,deform_mode`）。
- `scripts/audit_verification.py`：人物视角别名（three_quarter / face / hand / cloth / rig / weight / wireframe / pose_jump / pose_run / pose_turn）；`kind=character` 时额外校验档位记录、本体分件 ≥8、服装/配饰独立行 ≥1，并在验收报告附「人物模式人工/看图必查」清单。
- `scripts/validate_skill.py`：新增「`references/*.md` 必须都能从 `SKILL.md` 链到」检查，防止参考文档成为孤岛。
- `.github/workflows/validate.yml`：新增人物模式冒烟测试（character 骨架 → 16 张合成证据 → A 级参考图 + 8 件本体 + 1 件服装 → 审计必须 PASS，且报告含人物必查清单）。
- `README.md`：新增「人物高模模式」章节、人物快速开始、人物 FAQ（为什么建筑压面而人物不压 / 是否必须 Blender / 衣服为什么粘身 / 动作参考）；默认建筑低模模式保留。

### 说明

- **面数政策分模式**：默认模式继续按预算控面（低模/实时优先，`02` §4）；人物高模模式不压制面数，按 Quads 预算表控上限。原「刻意压低面数」只适用于默认模式，不再套用到人物。
- 旧项目/建筑项目不受影响：`parts.csv` 新增列可留空；`init_project --kind building/interior/product/scene` 行为不变；六步流程图与 `make_diagram.py` 未改（流程仍六步，人物是附加关卡）。

### 修复

- `validate_skill.py` 保留并延续图片源检查：README 里 `<img src>` / `<source srcset>` 指向不存在的文件会判 INVALID。
- `make_diagram.py` 保持「一份版式生成浅/深两份 SVG」，CI 仍校验图与生成器一致。

## v1.0.0 — 2026-12-05

首个可用版本。

- 六步流程定稿：参考图入库与标定 → 部件清单拆分 → 1:1 单件建模 → 局部坐标拼装 → 多视角对照验收 → 一版一改。
- 泛化：以「参考图片」为唯一事实来源，不绑定实景漫游平台、不绑定建模软件。
- `references/` 七篇：取证标定、部件拆分、真尺度建模、局部装配、验收、版本、失败模式。
- `scripts/` 四个纯标准库工具：项目骨架、验收审计、升版快照、技能自检。
- 一键安装：`install.sh` / `install.ps1`，自动装到正确的技能目录并校验目录名与 `name` 一致。
- CI：`validate.yml` 跑技能校验、脚本编译、shell 语法，以及「空证据必须失败 / 补齐证据必须通过」的冒烟测试。
- `examples/canteen-case.md`：真实返工案例（坐标点误读 → 整栋反向 → 折线重建）。
