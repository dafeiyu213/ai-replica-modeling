#!/usr/bin/env python3
"""Generate the six-step flow diagram (light + dark SVG) for the README.

One layout spec, two themes, so the two files can never drift apart.

Usage:
    python3 scripts/make_diagram.py            # writes assets/flow-light.svg + assets/flow-dark.svg
    python3 scripts/make_diagram.py --out DIR  # write somewhere else
Exit code 0 = written, 1 = bad arguments.

Only uses the standard library on purpose: the diagram must be reproducible
on a clean machine with no pip install.
"""

from __future__ import annotations

import sys
from pathlib import Path

W, H = 1240, 372
X0 = 42                      # left margin of the card row
GAP = 20                     # gap between cards
CARD_W = 176
CARD_H = 144
CARD_Y = 94

STEPS = [
    ("参考图入库与标定", "INTAKE", "覆盖矩阵无空格", "双锚点交叉互校"),
    ("部件清单拆分", "DECOMPOSE", "每件都有尺寸出处", "缺出处不许定尺寸"),
    ("1:1 单件建模", "BUILD", "单件误差在容差内", "原点在自己基准面"),
    ("局部坐标拼装", "ASSEMBLE", "冲突清单为空", "或偏差已记录"),
    ("多视角对照验收", "VERIFY", "≥10 张、机位对齐", "必须出自交付物本体"),
    ("一版一改", "ITERATE", "一版只改一处", "缓存键已更新"),
]

RULES = [
    "参考图是唯一事实来源",
    "每个数字追得到出处",
    "1:1 不整体缩放",
    "验收出自交付物本体",
]

THEMES = {
    "light": {
        "bg": "#ffffff",
        "border": "#e5e7eb",
        "title": "#111827",
        "muted": "#6b7280",
        "soft": "#9ca3af",
        "accent": "#2563eb",
        "badge_text": "#ffffff",
        "card_bg": "#ffffff",
        "band": "#f9fafb",
        "band_border": "#eceef2",
    },
    "dark": {
        "bg": "#0d1117",
        "border": "#30363d",
        "title": "#e6edf3",
        "muted": "#8b949e",
        "soft": "#6e7681",
        "accent": "#4c8dff",
        "badge_text": "#0d1117",
        "card_bg": "#161b22",
        "band": "#161b22",
        "band_border": "#2a313a",
    },
}

FONT = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans SC', "
    "'PingFang SC', 'Microsoft YaHei', 'Helvetica Neue', Arial, sans-serif"
)


def card_x(i: int) -> int:
    return X0 + i * (CARD_W + GAP)


def render(theme: dict[str, str]) -> str:
    t = theme
    parts: list[str] = []

    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" '
        'aria-label="六步还原建模流程：参考图入库与标定、部件清单拆分、1:1 单件建模、局部坐标拼装、多视角对照验收、一版一改">'
    )
    parts.append(
        f'<rect x="0" y="0" width="{W}" height="{H}" rx="16" '
        f'fill="{t["bg"]}" stroke="{t["border"]}"/>'
    )

    # ---- heading ----
    parts.append(
        f'<text x="42" y="50" font-family="{FONT}" font-size="21" font-weight="700" '
        f'fill="{t["title"]}">六步还原建模流程</text>'
    )
    parts.append(
        f'<text x="42" y="72" font-family="{FONT}" font-size="12.5" '
        f'fill="{t["muted"]}">先取证，再拆件，再按真实尺寸逐件造，再装配，再多视角挑错，最后只改一处</text>'
    )
    parts.append(
        f'<text x="{W - 42}" y="50" text-anchor="end" font-family="{FONT}" '
        f'font-size="11.5" fill="{t["soft"]}">输入：参考图片　·　输出：1:1 模型 + 验收证据</text>'
    )

    # ---- cards ----
    for i, (zh, en, g1, g2) in enumerate(STEPS):
        x = card_x(i)
        parts.append(
            f'<rect x="{x}" y="{CARD_Y}" width="{CARD_W}" height="{CARD_H}" rx="12" '
            f'fill="{t["card_bg"]}" stroke="{t["border"]}"/>'
        )
        # number badge
        parts.append(
            f'<circle cx="{x + 30}" cy="{CARD_Y + 32}" r="14" fill="{t["accent"]}"/>'
        )
        parts.append(
            f'<text x="{x + 30}" y="{CARD_Y + 32}" text-anchor="middle" '
            f'dominant-baseline="central" font-family="{FONT}" font-size="13" '
            f'font-weight="700" fill="{t["badge_text"]}">{i + 1}</text>'
        )
        # title + english tag
        parts.append(
            f'<text x="{x + 54}" y="{CARD_Y + 37}" font-family="{FONT}" font-size="12.5" '
            f'font-weight="600" fill="{t["title"]}">{zh}</text>'
        )
        parts.append(
            f'<text x="{x + 54}" y="{CARD_Y + 56}" font-family="{FONT}" font-size="8.5" '
            f'letter-spacing="1.2" fill="{t["soft"]}">{en}</text>'
        )
        # divider
        parts.append(
            f'<line x1="{x + 16}" y1="{CARD_Y + 72}" x2="{x + CARD_W - 16}" '
            f'y2="{CARD_Y + 72}" stroke="{t["border"]}"/>'
        )
        # gate
        parts.append(
            f'<text x="{x + 16}" y="{CARD_Y + 94}" font-family="{FONT}" font-size="8.5" '
            f'letter-spacing="1.2" fill="{t["accent"]}">关卡</text>'
        )
        parts.append(
            f'<text x="{x + 16}" y="{CARD_Y + 112}" font-family="{FONT}" font-size="10.5" '
            f'fill="{t["muted"]}">{g1}</text>'
        )
        parts.append(
            f'<text x="{x + 16}" y="{CARD_Y + 128}" font-family="{FONT}" font-size="10.5" '
            f'fill="{t["muted"]}">{g2}</text>'
        )

    # ---- arrows ----
    cy = CARD_Y + 72
    for i in range(len(STEPS) - 1):
        ax = card_x(i) + CARD_W + 6
        parts.append(
            f'<path d="M {ax} {cy - 6} L {ax + 8} {cy} L {ax} {cy + 6}" fill="none" '
            f'stroke="{t["accent"]}" stroke-opacity="0.5" stroke-width="1.6" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )

    # ---- rules band ----
    by = 270
    parts.append(
        f'<rect x="{X0}" y="{by}" width="{W - 2 * X0}" height="56" rx="12" '
        f'fill="{t["band"]}" stroke="{t["band_border"]}"/>'
    )
    parts.append(
        f'<text x="{X0 + 24}" y="{by + 33}" font-family="{FONT}" font-size="10.5" '
        f'letter-spacing="1.2" fill="{t["accent"]}">硬规则</text>'
    )
    cursor = X0 + 88
    for rule in RULES:
        parts.append(
            f'<circle cx="{cursor}" cy="{by + 29}" r="2.2" fill="{t["accent"]}" '
            'fill-opacity="0.55"/>'
        )
        parts.append(
            f'<text x="{cursor + 10}" y="{by + 33}" font-family="{FONT}" font-size="11.5" '
            f'fill="{t["muted"]}">{rule}</text>'
        )
        # advance: CJK chars count ~1em, ASCII ~0.55em, plus bullet + pad
        cursor += 10 + _text_w(rule, 11.5) + 34

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _text_w(s: str, size: float) -> float:
    """Rough advance width: CJK = 1em, ASCII = 0.55em."""
    total = 0.0
    for ch in s:
        total += size * (0.55 if ord(ch) < 128 else 1.0)
    return total


def main() -> int:
    args = sys.argv[1:]
    out = Path("assets")
    if args:
        if args[0] != "--out" or len(args) < 2:
            print(__doc__, file=sys.stderr)
            return 1
        out = Path(args[1])

    out.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        path = out / f"flow-{name}.svg"
        path.write_text(render(theme), encoding="utf-8", newline="\n")
        print(f"wrote {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
