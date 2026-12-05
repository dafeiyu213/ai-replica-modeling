#!/usr/bin/env python3
"""Scaffold a reference-image reconstruction project.

Creates the directory layout, an evidence manifest, and empty checklists so that
steps 1-6 of the six-step workflow have somewhere to land.

Usage:
    python init_project.py ./my-project --name canteen3 --kind building --unit m
"""

from __future__ import annotations

import argparse
import json
import shutil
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
}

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
        "id,name,group,count,dim_m,source_ref,material,build_order,status,budget_tris\n"
        "# dim_m: 长x宽x高 or 宽x高, unit follows manifest.unit\n"
        "# source_ref: image id + anchor id, or '推测'\n"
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

    if root.exists() and any(root.iterdir()) and not args.force:
        print(f"refuse: {root} is not empty (use --force)", file=sys.stderr)
        return 2

    for sub in ["refs", "parts", "build", "shots", "versions", "reports"]:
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
        )
        target.write_text(text, encoding="utf-8")

    manifest_path = root / "manifest.json"
    if not manifest_path.exists():
        manifest = build_manifest(name, args.kind, args.unit, args.prefix, args.shots)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # drop the generator's demo files if they were copied along
    for junk in ["scripts/example.py", "references/api_reference.md", "assets/example_asset.txt"]:
        p = root / junk
        if p.exists():
            p.unlink()

    print(f"created {root}")
    print(f"  kind={args.kind} unit={args.unit} shots>={args.shots or KIND_PRESETS[args.kind]['shots_required']}")
    print("next: fill refs/manifest.csv, then refs/anchors.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
