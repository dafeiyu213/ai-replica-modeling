#!/usr/bin/env python3
"""Audit a reconstruction project against the six-step evidence rules.

Checks that verification evidence is complete and consistent: shot count,
naming, view coverage, resolution uniformity, checklist state. It does NOT
judge visual similarity - that stays with the reviewer.

Usage:
    python audit_verification.py ./my-project
    python audit_verification.py ./my-project --sheet
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import struct
import sys
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
NAME_RE = re.compile(r"^v(\d+)_(\d{2,3})_([a-z0-9_\-]+)\.(png|jpe?g|webp)$", re.I)

VIEW_ALIASES = {
    "front": ["front", "facade", "entry"],
    "back": ["back", "rear", "tail"],
    "side_left": ["left", "seg1", "side_l"],
    "side_right": ["right", "seg2", "side_r"],
    "left": ["left", "side_l"],
    "right": ["right", "side_r"],
    "top": ["top", "plan", "aerial_top"],
    "bottom": ["bottom", "base"],
    "oblique": ["oblique", "aerial", "bird"],
    "corner": ["corner", "bend", "joint"],
    "detail": ["detail", "close", "text", "macro", "zoom"],
    "interior": ["interior", "inside", "indoor"],
    "ceiling": ["ceiling", "soffit"],
    "floor": ["floor", "paving"],
    "corner_a": ["corner_a", "cornera", "corner1"],
    "corner_b": ["corner_b", "cornerb", "corner2"],
    "corner_c": ["corner_c", "cornerc", "corner3"],
    "corner_d": ["corner_d", "cornerd", "corner4"],
    # 人物高模模式（--kind character）
    "three_quarter": ["three_quarter", "threequarter", "3q", "quarter"],
    "face": ["face", "head", "portrait"],
    "hand": ["hand", "finger"],
    "cloth": ["cloth", "garment", "costume", "outfit"],
    "rig": ["rig", "skeleton", "bone"],
    "weight": ["weight", "skin", "heatmap"],
    "wireframe": ["wireframe", "wire", "topology", "topo"],
    "pose_jump": ["jump"],
    "pose_run": ["run", "walk", "stride"],
    "pose_turn": ["turn", "twist", "spin"],
}


def read_webp_dimensions(head: bytes) -> tuple[int, int] | None:
    """Read canvas size from a WebP RIFF header (VP8 / VP8L / VP8X)."""
    if len(head) < 20 or head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        return None
    chunk = head[12:16]
    if chunk == b"VP8X":
        if len(head) < 30:
            return None
        w = int.from_bytes(head[24:27], "little") + 1
        h = int.from_bytes(head[27:30], "little") + 1
        return w, h
    if chunk == b"VP8 ":
        if len(head) < 30 or head[23:26] != b"\x9d\x01\x2a":
            return None
        w = int.from_bytes(head[26:28], "little") & 0x3FFF
        h = int.from_bytes(head[28:30], "little") & 0x3FFF
        return (w, h) if w and h else None
    if chunk == b"VP8L":
        if len(head) < 25 or head[20] != 0x2F:
            return None
        bits = int.from_bytes(head[21:25], "little")
        w = (bits & 0x3FFF) + 1
        h = ((bits >> 14) & 0x3FFF) + 1
        return w, h
    return None


def read_dimensions(path: Path) -> tuple[int, int] | None:
    """Read pixel size from PNG/JPEG/WebP without third-party libs."""
    try:
        with path.open("rb") as fh:
            head = fh.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                w, h = struct.unpack(">II", head[16:24])
                return w, h
            if head[:2] == b"\xff\xd8":
                fh.seek(2)
                while True:
                    marker = fh.read(2)
                    if len(marker) < 2 or marker[0] != 0xFF:
                        return None
                    code = marker[1]
                    if code in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        fh.read(3)
                        h, w = struct.unpack(">HH", fh.read(4))
                        return w, h
                    length = struct.unpack(">H", fh.read(2))[0]
                    fh.seek(length - 2, 1)
            if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
                return read_webp_dimensions(head)
    except Exception:
        return None
    return None


def load_manifest(root: Path) -> dict | None:
    path = root / "manifest.json"
    if not path.exists():
        return None
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"manifest.json is not valid JSON: {exc}", file=sys.stderr)
        return None
    if not isinstance(manifest, dict):
        print("manifest.json must contain a JSON object", file=sys.stderr)
        return None
    return manifest


def parse_nonneg_int(value: object) -> int | None:
    """Parse a non-negative integer, rejecting bools and non-integral floats."""
    if isinstance(value, bool):
        return None
    if isinstance(value, float):
        if not value.is_integer():
            return None
        value = int(value)
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def read_csv_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        raw = list(csv.DictReader(fh))
    rows = []
    for row in raw:
        values = [str(v).strip() for v in row.values() if v is not None]
        if not values or all(v == "" for v in values):
            continue
        if any(v.startswith("#") for v in values):
            continue
        rows.append(row)
    return rows


def view_hit(view: str, filename: str) -> bool:
    name = filename.lower()
    for token in VIEW_ALIASES.get(view, [view]):
        if token in name:
            return True
    return False


def build_ref_grade_index(ref_rows: list[dict]) -> dict[str, str]:
    """Map reference file names and stems to their A/B/C grade."""
    index: dict[str, str] = {}
    for row in ref_rows:
        name = (row.get("file") or "").strip()
        grade = (row.get("grade") or "").strip().upper()
        if not name or not grade:
            continue
        base = Path(name).name.lower()
        index[base] = grade
        index[Path(base).stem] = grade
    return index


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".pdf"}
# Common directory names used in front of an image id (e.g. ``refs/front_01``).
PATH_DIRS = {"refs", "references", "images", "img", "assets", "source", "src"}


def _file_tokens(name: str) -> list[str]:
    token = Path(name).name.lower()
    if not token:
        return []
    out = [token]
    stem = Path(token).stem
    if stem and stem != token:
        out.append(stem)
    return out


def source_ref_tokens(source_ref: str) -> list[str]:
    """Extract image-file tokens from a parts.csv source_ref value.

    Accepted forms: ``front_01``, ``front_01.jpg``, ``refs/front_01.jpg``,
    ``front_01/A`` (image id + anchor id), ``refs/front_01/A``, ``推测``.
    Only the image part counts: the anchor id after a slash (e.g. the ``A``
    in ``front_01/A``) must not be mistaken for a reference file token.
    """
    tokens: list[str] = []
    for piece in re.split(r"[+;,，#]", source_ref):
        raw = piece.strip().replace("\\", "/")
        parts = [p for p in raw.split("/") if p not in ("", ".", "..")]
        if not parts:
            continue
        with_suffix = [p for p in parts if Path(p).suffix.lower() in IMAGE_SUFFIXES]
        if with_suffix:
            candidate = with_suffix[-1]
        elif len(parts) == 1:
            candidate = parts[0]
        else:
            # ``front_01/A`` / ``refs/front_01/A``: trailing part is an anchor id.
            # ``refs/front_01``: leading part is a directory, trailing part is the image id.
            previous = parts[-2]
            candidate = parts[-1] if previous.lower() in PATH_DIRS else previous
        tokens.extend(_file_tokens(candidate))
    return tokens


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit verification evidence")
    ap.add_argument("project")
    ap.add_argument("--sheet", action="store_true", help="also render a contact sheet (needs Pillow)")
    args = ap.parse_args()

    root = Path(args.project).expanduser().resolve()
    if not root.is_dir():
        print(f"no such project: {root}", file=sys.stderr)
        return 2

    manifest = load_manifest(root)
    if manifest is None:
        print("missing or broken manifest.json - run init_project.py first", file=sys.stderr)
        return 2

    version = parse_nonneg_int(manifest.get("version", 0))
    required = parse_nonneg_int(manifest.get("shots_required", 10))
    if version is None or required is None:
        print("manifest.json has an invalid version or shots_required", file=sys.stderr)
        return 2
    required_views = manifest.get("required_views", [])
    if not isinstance(required_views, list) or not all(isinstance(v, str) for v in required_views):
        print("manifest.json required_views must be a list of strings", file=sys.stderr)
        return 2

    files = sorted(
        [p for p in (root / "shots").glob("*") if p.suffix.lower() in IMAGE_EXT]
    )
    rows: list[tuple[str, str, str]] = []
    for path in files:
        m = NAME_RE.match(path.name)
        if not m:
            rows.append((path.name, "FAIL", "命名不符合 v<版本>_<序号>_<视角>"))
            continue
        if int(m.group(1)) != version:
            rows.append((path.name, "WARN", f"版本号 {m.group(1)} 与 manifest.version {version} 不一致"))
        else:
            rows.append((path.name, "PASS", "命名正确"))

    ok_files = [
        p for p in files
        if NAME_RE.match(p.name) and int(NAME_RE.match(p.name).group(1)) == version
    ]

    checks: list[tuple[str, bool, str]] = []
    checks.append((f"截图数量 ≥ {required}", len(ok_files) >= required, f"实际 {len(ok_files)} 张"))

    for view in required_views:
        hit = any(view_hit(view, p.name) for p in ok_files)
        checks.append((f"视角覆盖：{view}", hit, "有" if hit else "缺"))

    dims: dict[tuple[int, int], list[str]] = {}
    for p in ok_files:
        size = read_dimensions(p)
        if size:
            dims.setdefault(size, []).append(p.name)
    if dims:
        dominant = max(dims.items(), key=lambda kv: len(kv[1]))
        consistent = len(dims) == 1
        detail = f"{dominant[0][0]}x{dominant[0][1]}，{len(dims)} 种分辨率"
        checks.append(("截图分辨率一致", consistent, detail))

    shot_rows = read_csv_rows(root / "shots.csv")
    if shot_rows:
        filled = [r for r in shot_rows if (r.get("file") or "").strip()]
        pending = [r for r in shot_rows if not (r.get("file") or "").strip()]
        checks.append(
            ("机位表已回填文件", len(pending) == 0, f"{len(filled)} 已填 / {len(pending)} 待截")
        )

    ref_rows = read_csv_rows(root / "refs" / "manifest.csv")
    grade_a = [r for r in ref_rows if (r.get("grade") or "").strip().upper() == "A"]
    checks.append(("参考图有 A 级可量测图", len(grade_a) > 0, f"A 级 {len(grade_a)} 张 / 共 {len(ref_rows)} 张"))

    part_rows = read_csv_rows(root / "parts.csv")
    checks.append(("部件清单非空", len(part_rows) > 0, f"{len(part_rows)} 行"))

    ref_grade = build_ref_grade_index(ref_rows)
    if ref_grade and part_rows:
        bad_refs: list[str] = []
        for row in part_rows:
            sref = (row.get("source_ref") or "").strip()
            if not sref:
                continue
            for token in source_ref_tokens(sref):
                grade = ref_grade.get(token)
                if grade and grade != "A":
                    bad_refs.append(f"{row.get('id') or '?'}→{token}({grade})")
        bad_refs = sorted(set(bad_refs))
        checks.append((
            "部件尺寸来源未使用 B/C 级参考图",
            not bad_refs,
            "均为 A 级或标注推测" if not bad_refs else "；".join(bad_refs[:5]) + ("…" if len(bad_refs) > 5 else ""),
        ))

    if str(manifest.get("kind") or "") == "character":
        ch = manifest.get("character")
        if not isinstance(ch, dict):
            ch = {}
        checks.append((
            "人物档位已记录（face_budget / rig / cloth）",
            bool(ch.get("face_budget") and ch.get("rig") and ch.get("cloth")),
            f"face_budget={ch.get('face_budget') or '-'} rig={ch.get('rig') or '-'} cloth={ch.get('cloth')}",
        ))
        body_groups = {"HEAD", "TORSO", "ARM", "HAND", "LEG"}
        body_rows = [r for r in part_rows if (r.get("group") or "").strip().upper() in body_groups]
        cloth_rows = [
            r for r in part_rows
            if (r.get("group") or "").strip().upper() in {"CLOTH", "HAIR", "ACC"}
            or (r.get("deform_mode") or "").strip().lower() == "cloth"
        ]
        checks.append(("人物模式：本体分件 ≥8 件（HEAD/TORSO/ARM/HAND/LEG）", len(body_rows) >= 8, f"实际 {len(body_rows)} 行"))
        checks.append(("人物模式：服装/配饰独立行 ≥1（CLOTH/HAIR/ACC 或 deform_mode=cloth）", len(cloth_rows) >= 1, f"实际 {len(cloth_rows)} 行"))

    failed = [c for c in checks if not c[1]]
    status = "PASS" if not failed else "FAIL"

    lines = [f"# 验收审计 · v{version}", "", f"- 项目：{root.name}", f"- 结论：**{status}**", ""]
    lines.append("| 检查项 | 结果 | 说明 |")
    lines.append("|---|---|---|")
    for name, ok, detail in checks:
        lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
    lines.append("")
    if str(manifest.get("kind") or "") == "character":
        lines.append("## 人物模式人工 / 看图必查（脚本不判定，见 references/08 §14 与 05 §8）")
        lines.append("")
        lines.append("- 权重：归一化、零权重、串权重、每顶点影响数（≤4 实时 / ≤8 离线）、极限姿势（抬臂/屈肘/深蹲/转头/握拳）")
        lines.append("- 服装：独立网格、初始净空、固定区 Pin / 自由区 Cloth、无双重驱动、碰撞体覆盖躯干/四肢/关节")
        lines.append("- 动态：跳 / 跑 / 急停 / 转身 的滞后（≥2 帧）、回摆（2s 内衰减）、穿透、吸附、弹飞、抖动")
        lines.append("- 导出：缓存 / 目标引擎同动作复验；LOD、烘焙、影响数上限与平台配置")
        lines.append("")
    lines.append("## 截图清单")
    lines.append("")
    lines.append("| 文件 | 命名 | 说明 |")
    lines.append("|---|---|---|")
    for name, verdict, detail in rows:
        lines.append(f"| {name} | {verdict} | {detail} |")

    warns = [r for r in rows if r[1] != "PASS"]
    if warns:
        lines.append("")
        lines.append("## 需处理")
        lines.append("")
        for name, verdict, detail in warns:
            lines.append(f"- `{name}` — {detail}")

    reports = root / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    sheet_path: Path | None = None
    if args.sheet:
        try:
            from PIL import Image  # noqa: F401

            thumbs = [Image.open(p).convert("RGB") for p in ok_files[:12]]
            if thumbs:
                tw = 320
                scaled = []
                for im in thumbs:
                    ratio = tw / im.width
                    scaled.append(im.resize((tw, max(1, int(im.height * ratio)))))
                cols = 3
                rows_n = (len(scaled) + cols - 1) // cols
                ch = max(im.height for im in scaled)
                sheet = Image.new("RGB", (cols * tw, rows_n * ch), (24, 24, 24))
                for i, im in enumerate(scaled):
                    sheet.paste(im, ((i % cols) * tw, (i // cols) * ch))
                sheet_path = reports / f"contact_v{version}.png"
                sheet.save(sheet_path)
        except ImportError:
            print("Pillow not installed - skipped contact sheet", file=sys.stderr)

    if sheet_path is not None:
        lines.append("")
        lines.append(f"对比图：`{sheet_path.relative_to(root).as_posix()}`")

    out = reports / f"verification_v{version}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[{status}] v{version} → {out}")
    for name, ok, detail in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
