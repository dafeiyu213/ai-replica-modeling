#!/usr/bin/env python3
"""Start a new version: snapshot, changelog stub, cache key.

Enforces one-change-per-version by refusing to bump without a note that names
the single issue being fixed.

Usage:
    python bump_version.py ./my-project --note "fix gate orientation"
    python bump_version.py ./my-project --note "..." --artifact build/model.glb
    python bump_version.py ./my-project --note "..." --no-copy
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path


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


def main() -> int:
    ap = argparse.ArgumentParser(description="Bump project version")
    ap.add_argument("project")
    ap.add_argument("--note", required=True, help="the single issue this version fixes")
    ap.add_argument("--artifact", action="append", default=[], help="file to snapshot (repeatable)")
    ap.add_argument("--no-copy", action="store_true", help="record the version without copying files")
    args = ap.parse_args()

    root = Path(args.project).expanduser().resolve()
    manifest_path = root / "manifest.json"
    if not manifest_path.exists():
        print("missing manifest.json", file=sys.stderr)
        return 2

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"manifest.json is not valid JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(manifest, dict):
        print("manifest.json must contain a JSON object", file=sys.stderr)
        return 2
    old = parse_nonneg_int(manifest.get("version", 0))
    if old is None:
        print(f"manifest.json has an invalid version: {manifest.get('version')!r}", file=sys.stderr)
        return 2
    new = old + 1
    today = date.today().isoformat()

    vdir = root / "versions" / f"v{new}"
    vdir.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []
    copied_sources: list[str] = []
    if not args.no_copy:
        candidates = [Path(a) for a in args.artifact]
        if not candidates:
            artifacts = manifest.get("artifacts", [])
            if not isinstance(artifacts, list):
                artifacts = []
            candidates = [root / a for a in artifacts if isinstance(a, str)]
        for src in candidates:
            if not src.is_absolute():
                src = (root / src).resolve()
            if not src.exists():
                print(f"skip missing artifact: {src}", file=sys.stderr)
                continue
            dst = vdir / src.name
            shutil.copy2(src, dst)
            copied.append(dst.name)
            try:
                copied_sources.append(src.relative_to(root).as_posix())
            except ValueError:
                copied_sources.append(str(src))

    if old > 0:
        rollback = [
            "## 回滚",
            "",
            "```bash",
            f"cp versions/v{old}/* ./   # 或把资源引用改回 ?v=r{old}a",
            "```",
            "",
        ]
    else:
        rollback = [
            "## 回滚",
            "",
            "v0 为初始状态，没有更早的快照可回滚；请从初始文件重新初始化或恢复备份。",
            "",
        ]
    change = [
        f"# v{new} — {today}",
        "",
        f"- 单一改动：{args.note}",
        "- 依据（参考图 + 锚点）：",
        "- 问题（验收表哪一条不通过）：",
        "- 预期结果：",
        "- 验收结论：待填",
        "",
        *rollback,
    ]
    if copied:
        change.insert(5, f"- 快照文件：{', '.join(copied)}")

    (vdir / "change.md").write_text("\n".join(change) + "\n", encoding="utf-8")

    changelog = root / "CHANGELOG.md"
    existing = changelog.read_text(encoding="utf-8") if changelog.exists() else "# Changelog\n\n"
    entry = (
        f"## v{new} — {today}\n"
        f"- 依据：\n"
        f"- 问题：{args.note}\n"
        f"- 改动：\n"
        f"- 预期：\n"
        f"- 验收：待填\n\n"
    )
    if changelog.exists():
        marker = "## v"
        idx = existing.find(marker)
        if idx == -1:
            body = existing.rstrip() + "\n\n" + entry
        else:
            body = existing[:idx] + entry + existing[idx:]
    else:
        body = existing + entry
    changelog.write_text(body, encoding="utf-8")

    versions = manifest.get("versions", [])
    if not isinstance(versions, list):
        versions = []
    if f"v{new}" not in versions:
        versions.append(f"v{new}")
    manifest["version"] = new
    manifest["versions"] = versions
    if copied and args.artifact:
        # Keep source paths (not snapshot basenames) so the next bump can find them.
        manifest["artifacts"] = copied_sources
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"v{old} -> v{new}  ({args.note})")
    if copied:
        print(f"snapshot: versions/v{new}/ ({', '.join(copied)})")
    print(f"cache key: ?v=r{new}a")
    print("fill 依据 / 问题 / 改动 / 预期 in CHANGELOG.md, then verify and write the verdict")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
