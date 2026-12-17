#!/usr/bin/env python3
"""Validate this skill package without external dependencies.

Checks:
  1. SKILL.md frontmatter: name, description present; name matches directory
  2. Required files exist
  3. Relative links (markdown) and image sources (img/source) resolve
  4. No TODO placeholders left
  5. Every script under scripts/ compiles

Usage:
    python3 scripts/validate_skill.py [skill_dir]
    python3 scripts/validate_skill.py . --repo     # running at repo root, dir name may differ
Exit code 0 = valid, 1 = invalid.
"""

from __future__ import annotations

import py_compile
import re
import sys
from pathlib import Path

REQUIRED = ["SKILL.md", "README.md", "LICENSE"]
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#][^)]*)\)")
# README images are the most likely thing to rot silently: <img src>, <source srcset>
IMG_RE = re.compile(r"<(?:img|source)\b[^>]*?\b(?:src|srcset)=\"([^\"]+)\"")


def local_targets(text: str) -> list[str]:
    """Every relative path referenced by the document, in markdown or raw HTML."""
    found: list[str] = []
    for target in LINK_RE.findall(text) + IMG_RE.findall(text):
        target = target.split(" ")[0].split(",")[0].strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#", "data:")):
            continue
        found.append(target[2:] if target.startswith("./") else target)
    return found



def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    data: dict[str, str] = {}
    for line in text[3:end].splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition(":")
        data[key.strip()] = value.strip().strip("\"'")
    return data


def main() -> int:
    args = [a for a in sys.argv[1:] if a not in ("--repo",)]
    repo_mode = "--repo" in sys.argv[1:]
    root = Path(args[0] if args else ".").resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 1

    for name in REQUIRED:
        if not (root / name).exists():
            errors.append(f"missing required file: {name}")

    skill_md = root / "SKILL.md"
    meta: dict[str, str] = {}
    if skill_md.exists():
        text = skill_md.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        if not meta:
            errors.append("SKILL.md has no parsable frontmatter")
        name = meta.get("name", "")
        if not name:
            errors.append("frontmatter: name is empty")
        elif not NAME_RE.match(name):
            errors.append(f"frontmatter: name '{name}' must be lowercase-hyphenated")
        if name and name != root.name:
            msg = f"frontmatter name '{name}' != directory '{root.name}'"
            if repo_mode:
                warnings.append(msg + " (ok at repo root; must match once installed)")
            else:
                errors.append(msg + " (rename the directory)")
        desc = meta.get("description", "")
        if len(desc) < 30:
            errors.append("frontmatter: description too short to trigger reliably (<30 chars)")
        if "TODO" in text:
            errors.append("SKILL.md still contains TODO placeholders")

        for target in local_targets(text):
            if not (root / target).exists():
                errors.append(f"SKILL.md links to missing path: {target}")

        # 参考文档不能成为孤岛：references/*.md 必须都在 SKILL.md 里被提到（markdown 链接或反引号路径均可）
        refs_dir = root / "references"
        if refs_dir.is_dir():
            linked = set(local_targets(text))
            for ref in sorted(refs_dir.glob("*.md")):
                rel = ref.relative_to(root).as_posix()
                if rel not in linked and rel not in text:
                    errors.append(f"SKILL.md does not mention reference doc: {rel} (add a link or `{rel}` in the 参考文档 table)")

    readme = root / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        for target in local_targets(text):
            if not (root / target).exists():
                errors.append(f"README.md links to missing path: {target}")

    scripts = sorted((root / "scripts").glob("*.py"))
    if not scripts:
        warnings.append("no scripts/ found")
    for script in scripts:
        try:
            py_compile.compile(str(script), doraise=True, cfile=str(root / ".pyc_check"))
        except py_compile.PyCompileError as exc:
            errors.append(f"{script.name} does not compile: {exc.msg}")
    pyc = root / ".pyc_check"
    if pyc.exists():
        pyc.unlink()

    for path in root.rglob("__pycache__"):
        warnings.append(f"leftover cache directory: {path.relative_to(root)}")

    print(f"skill: {meta.get('name') or root.name}")
    print(f"path : {root}")
    for msg in warnings:
        print(f"  WARN {msg}")
    if errors:
        for msg in errors:
            print(f"  FAIL {msg}")
        print("INVALID")
        return 1
    print("VALID")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
