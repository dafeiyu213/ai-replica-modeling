# Changelog

All notable changes to this skill. One version, one change.

## Unreleased

- README 顶部加六步流程图：`assets/flow-light.svg` / `flow-dark.svg`，用 `<picture>` 跟随 GitHub 主题切换。
- `scripts/make_diagram.py`：一张版式定义生成两份 SVG，杜绝浅色/深色漂移；CI 校验图与生成器一致。
- `validate_skill.py` 增加图片源检查：README 里 `<img src>` / `<source srcset>` 指向不存在的文件会直接判 INVALID（此前只查 markdown 链接）。

## v1.0.0 — 2026-12-05

首个可用版本。

- 六步流程定稿：参考图入库与标定 → 部件清单拆分 → 1:1 单件建模 → 局部坐标拼装 → 多视角对照验收 → 一版一改。
- 泛化：以「参考图片」为唯一事实来源，不绑定实景漫游平台、不绑定建模软件。
- `references/` 七篇：取证标定、部件拆分、真尺度建模、局部装配、验收、版本、失败模式。
- `scripts/` 四个纯标准库工具：项目骨架、验收审计、升版快照、技能自检。
- 一键安装：`install.sh` / `install.ps1`，自动装到正确的技能目录并校验目录名与 `name` 一致。
- CI：`validate.yml` 跑技能校验、脚本编译、shell 语法，以及「空证据必须失败 / 补齐证据必须通过」的冒烟测试。
- `examples/canteen-case.md`：真实返工案例（坐标点误读 → 整栋反向 → 折线重建）。
