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
}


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
                return None  # keep it simple, webp is rare in evidence sets
    except Exception:
        return None
    return None


def load_manifest(root: Path) -> dict | None:
    path = root / "manifest.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"manifest.json is not valid JSON: {exc}", file=sys.stderr)
        return None


def read_csv_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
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

    version = int(manifest.get("version", 0))
    required = int(manifest.get("shots_required", 10))
    required_views = manifest.get("required_views", [])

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

    failed = [c for c in checks if not c[1]]
    status = "PASS" if not failed else "FAIL"

    lines = [f"# 验收审计 · v{version}", "", f"- 项目：{root.name}", f"- 结论：**{status}**", ""]
    lines.append("| 检查项 | 结果 | 说明 |")
    lines.append("|---|---|---|")
    for name, ok, detail in checks:
        lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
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
    reports.mkdir(exist_ok=True)
    out = reports / f"verification_v{version}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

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
                lines.append(f"\n对比图：`{sheet_path}`\n")
        except ImportError:
            print("Pillow not installed - skipped contact sheet", file=sys.stderr)

    print(f"[{status}] v{version} → {out}")
    for name, ok, detail in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {name}: {detail}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
