#!/usr/bin/env python3
"""Scaffold a reference-image reconstruction project.

Creates the directory layout, an evidence manifest, and empty checklists so that
steps 1-6 of the six-step workflow have somewhere to land.

Usage:
    python init_project.py ./my-project --name canteen3 --kind building --unit m
    python init_project.py ./my-char --name hero01 --kind character --unit m   # 人物高模模式
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

KIND_PRESETS = {
    "building": {
        "shots_required": 12,
        "envelope": {"x": [0.0, 0.0], "y": [0.0, 0.0], "z": [0.0, 0.0]},
        "tolerance": {"structure": 0.05, "trim": 0.02},
        "required_views": ["front", "side_left", "side_right", "back", "top", "corner", "detail"],
    },
    "interior": {
        "shots_required": 10,
        "envelope": {"x": [0.0, 0.0], "y": [0.0, 0.0], "z": [0.0, 0.0]},
        "tolerance": {"structure": 0.05, "trim": 0.02},
        "required_views": ["corner_a", "corner_b", "corner_c", "corner_d", "ceiling", "floor", "detail"],
    },
    "product": {
        "shots_required": 12,
        "envelope": {"x": [0.0, 0.0], "y": [0.0, 0.0], "z": [0.0, 0.0]},
        "tolerance": {"structure": 0.002, "trim": 0.001},
        "required_views": ["front", "back", "left", "right", "top", "bottom", "detail"],
    },
    "scene": {
        "shots_required": 18,
        "envelope": {"x": [0.0, 0.0], "y": [0.0, 0.0], "z": [0.0, 0.0]},
        "tolerance": {"structure": 0.05, "trim": 0.02},
        "required_views": ["front", "back", "left", "right", "top", "oblique", "corner", "detail"],
    },
    "character": {
        "shots_required": 16,
        "envelope": {"x": [0.0, 0.0], "y": [0.0, 0.0], "z": [0.0, 0.0]},
        "tolerance": {"structure": 0.02, "trim": 0.005},
        "required_views": [
            "front", "back", "side_left", "side_right", "three_quarter",
            "face", "hand", "cloth", "rig", "weight", "wireframe",
            "pose_jump", "pose_run", "pose_turn", "detail",
        ],
        "character": {
            "face_budget": "standard",
            "face_budget_presets": {
                "standard": {"total_quads_min": 58000, "total_quads_max": 100000, "cloth_quads_min": 15000},
                "film": {"total_quads_min": 140000, "total_quads_max": 220000, "cloth_quads_min": 50000},
            },
            "rig": "humanoid",
            "cloth": True,
            "pose": "A-Pose",
            "length_unit": "m",
            "origin": "feet_center",
        },
    },
}

EXTRA_DIRS = {"character": ["rig", "cloth", "anim", "bakes"]}

CHARACTER_TEMPLATES = {
    "rig/README.md": (
        "# rig · 骨架与权重\n\n"
        "- 骨架：标准 Humanoid（`Root → Hips → Spine → Chest → UpperChest → Neck → Head`；四肢 `.L/.R`；五指 3 节）\n"
        "- 绑定：基础网格（拓扑可控）→ 细分/位移做高模；绑定后不改拓扑/顶点索引\n"
        "- 权重：归一化、无零权重/串权重；每顶点影响数 ≤4（实时/移动）或 ≤8（离线）\n"
        "- 交付：骨架文件、权重、约束/控制器说明、影响数上限、极限姿势检查记录\n"
        "- 细则：references/08-character-highpoly-rig-cloth.md §7–§8\n"
    ),
    "cloth/README.md": (
        "# cloth · 服装独立建模、碰撞与布料\n\n"
        "- 每件服装独立 Mesh，禁止与人体合并/共享顶点；初始净空 3–8 mm 且 > 碰撞外厚 + 布料碰撞距离 + 1 mm\n"
        "- 双网格：模拟网格 `Armature(固定区)→Cloth`；渲染网格 `Surface Deform→Subdivision→Solidify`\n"
        "- 固定区（腰带/肩带/领口/袖口）Pin；自由区（下摆/裙摆/宽袖）只由 Cloth 驱动；禁止双重驱动\n"
        "- 碰撞体：随骨架变形、覆盖躯干/四肢/关节、独立 collection 不渲染\n"
        "- 参数表（布料质量步数/碰撞距离/摩擦/自碰撞/弯曲…）与动作测试记录：见 references/08 §11–§12\n"
    ),
    "anim/README.md": (
        "# anim · 动态测试动作\n\n"
        "固定 24/30 FPS；至少：原地跳（预备/起跳/腾空/落地/静止）、奔跑（≥2 步态）、急停、转身 90°/180°。\n"
        "每段动作可复现（相机固定、背景干净、帧范围固定）；测试结果写 reports/cloth_dynamics_<版本>.md。\n"
    ),
    "bakes/README.md": (
        "# bakes · 布料缓存与导出烘焙\n\n"
        "先沉降 30–60 帧再烘焙；改拓扑/权重/碰撞/布料参数/动作 → 清旧缓存重烘。\n"
        "离线优先 Alembic/USD 点缓存；FBX/glTF 不保留布料求解，实时引擎需重建布料与碰撞并同动作复验。\n"
        "细则：references/08 §13；版本与缓存失效清单：references/06 §8。\n"
    ),
}

CHARACTER_STEPS = (
    "\n## 人物高模附加（v1.1）\n\n"
    "- [ ] 1 角色覆盖：正/背/侧/3⁄4 + 面部/手/服装/动作参考；身高、头身比、关节位置锚点 → `refs/anchors.md`\n"
    "- [ ] 2 分件：本体 8 件（HEAD/TORSO/ARM_L/R/HAND_L/R/LEG_L/R）+ 服装/鞋/配饰/头发独立成行；Quads 预算 → `parts.csv`\n"
    "- [ ] 3 建模：1 unit=1m、足底原点、A-Pose、X 对称；四边面 + 关节 3–7 环线；基础网格绑定 + 细分做高模；不压制面数\n"
    "- [ ] 4 总装：本体焊接为连续流形；Humanoid 骨架 + 权重清理（≤4/≤8 影响）+ 极限姿势；服装独立 + 净空 + 碰撞体 + 双网格布料 → `rig/` `cloth/`\n"
    "- [ ] 5 验收：静态 ≥16 张 + 权重/变形 + 动态（跳/跑/急停/转身）+ 烘焙导出复验 → `shots/` `reports/` `anim/` `bakes/`\n"
    "- [ ] 6 版本：改拓扑/权重/碰撞/动作 → 清布料缓存重烘；记录 rig/权重/布料/LOD → `versions/` `CHANGELOG.md`\n"
)

TEMPLATES = {
    "refs/manifest.csv": (
        "file,azimuth_deg,pitch_deg,fov_deg,cam_height_m,distance_m,source,grade,note\n"
        "# grade: A=measurable (front-on, has scale anchor) B=outline only C=mood only\n"
    ),
    "refs/anchors.md": (
        "# 尺度锚点\n\n"
        "每个锚点记：依据图 / 像素尺寸 / 假定真实尺寸 / 反算距离 / 结论。\n"
        "至少两个独立锚点交叉校验，误差 <5% 才采信。\n\n"
        "## 锚点 A\n\n"
        "- 依据图：\n- 像素尺寸：\n- 假定真实尺寸：\n- 反算相机距离：\n- 用途：\n\n"
        "## 结论\n\n"
        "- 关键尺寸：\n- 可信度：\n- 推测项：\n"
    ),
    "parts.csv": (
        "id,name,group,count,dim_m,source_ref,material,build_order,status,budget_tris,budget_quads,rig_group,deform_mode\n"
        "# dim_m: 长x宽x高 or 宽x高, unit follows manifest.unit\n"
        "# source_ref: image id + anchor id, or '推测'\n"
        "# budget_tris: 建筑/实时模式三角面上限；budget_quads: 人物模式绑定前四边面（Tris≈2×Quads）——两列不要混用\n"
        "# rig_group / deform_mode 仅人物模式：主驱动骨骼 or cloth/collider；rig / cloth / rigid\n"
    ),
    "shots.csv": (
        "id,view,ref_image,pose_x,pose_y,pose_z,target_x,target_y,target_z,fov,file,status,note\n"
        "# id: 01, 02, ... ; view: front/top/corner/... ; file filled after capture\n"
    ),
    "CHANGELOG.md": (
        "# Changelog\n\n"
        "One version, one change. Every entry: 依据 / 问题 / 改动 / 预期 / 验收。\n\n"
    ),
    "README.md": (
        "# {{NAME}}\n\n"
        "按《参考图六步还原建模法》重建。\n\n"
        "- 类型：{{KIND}}\n- 单位：{{UNIT}}\n- 当前版本：v{{VERSION}}\n\n"
        "## 坐标与单位换算\n\n"
        "（在此写清 Blender / three.js / CAD / 引擎之间的换算规则，只写一次）\n\n"
        "## 六步进度\n\n"
        "- [ ] 1 参考图入库与标定 → `refs/manifest.csv` `refs/anchors.md`\n"
        "- [ ] 2 部件清单 → `parts.csv`\n"
        "- [ ] 3 1:1 单件 → `parts/`\n"
        "- [ ] 4 局部坐标拼装 → `build/`\n"
        "- [ ] 5 多视角对照 → `shots/` `reports/`\n"
        "- [ ] 6 一版一改 → `versions/` `CHANGELOG.md`\n"
        "{{CHARACTER_STEPS}}"
    ),
    ".gitignore": "versions/\nshots/\nreports/\nbuild/\n*.blend1\n__pycache__/\n",
}


def build_manifest(name: str, kind: str, unit: str, prefix: str, shots: int) -> dict:
    preset = KIND_PRESETS[kind]
    manifest = {
        "project": name,
        "kind": kind,
        "unit": unit,
        "coordinate_note": "write the converter once here, e.g. blender(x,y,z) -> three(x,z,-y)",
        "envelope": preset["envelope"],
        "tolerance": preset["tolerance"],
        "shots_required": shots or preset["shots_required"],
        "required_views": preset["required_views"],
        "naming": {"prefix": prefix, "separator": "_"},
        "version": 0,
        "artifacts": [],
        "versions": [],
        "created": date.today().isoformat(),
    }
    if kind == "character":
        manifest["character"] = dict(preset["character"])
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Scaffold a six-step reconstruction project")
    ap.add_argument("project", help="target project directory")
    ap.add_argument("--name", default=None, help="project name (default: directory name)")
    ap.add_argument("--kind", default="building", choices=sorted(KIND_PRESETS))
    ap.add_argument("--unit", default="m", choices=["m", "cm", "mm"])
    ap.add_argument("--prefix", default="PRJ_", help="part id prefix, e.g. B032_")
    ap.add_argument("--shots", type=int, default=0, help="override minimum shot count")
    ap.add_argument("--force", action="store_true", help="write into a non-empty directory")
    args = ap.parse_args()

    root = Path(args.project).expanduser().resolve()
    name = args.name or root.name

    if root.exists() and not root.is_dir():
        print(f"refuse: {root} exists and is not a directory", file=sys.stderr)
        return 2
    if root.exists() and any(root.iterdir()) and not args.force:
        print(f"refuse: {root} is not empty (use --force)", file=sys.stderr)
        return 2

    for sub in ["refs", "parts", "build", "shots", "versions", "reports"] + EXTRA_DIRS.get(args.kind, []):
        (root / sub).mkdir(parents=True, exist_ok=True)

    for rel, content in TEMPLATES.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            continue
        text = (
            content.replace("{{NAME}}", name)
            .replace("{{KIND}}", args.kind)
            .replace("{{UNIT}}", args.unit)
            .replace("{{VERSION}}", "0")
            .replace("{{CHARACTER_STEPS}}", CHARACTER_STEPS if args.kind == "character" else "")
        )
        target.write_text(text, encoding="utf-8")

    if args.kind == "character":
        for rel, content in CHARACTER_TEMPLATES.items():
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_text(content, encoding="utf-8")

    manifest_path = root / "manifest.json"
    if not manifest_path.exists():
        manifest = build_manifest(name, args.kind, args.unit, args.prefix, args.shots)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"created {root}")
    print(f"  kind={args.kind} unit={args.unit} shots>={args.shots or KIND_PRESETS[args.kind]['shots_required']}")
    if args.kind == "character":
        print("  character: A-Pose / feet-center origin / humanoid rig / independent cloth; dirs rig/ cloth/ anim/ bakes/")
    print("next: fill refs/manifest.csv, then refs/anchors.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
