#!/usr/bin/env python3
"""Replaces per-language brand colors in a github-readme-stats SVG with a
single-accent ramp, so every card keeps the same palette.

Usage: monochrome.py <svg> <dark|light>
"""
import re
import sys

PALETTES = {
    "dark": {"bg": "0d1117", "accent": "58a6ff",
             "keep": {"0d1117", "161b22", "30363d", "e6edf3", "8b949e", "c9d1d9", "58a6ff"}},
    "light": {"bg": "ffffff", "accent": "0969da",
              "keep": {"ffffff", "f6f8fa", "d0d7de", "1f2328", "656d76", "24292f", "0969da"}},
}
WEIGHTS = [1.0, 0.8, 0.62, 0.46, 0.32, 0.22]  # accent share per language rank


def blend(accent: str, bg: str, w: float) -> str:
    a = [int(accent[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(bg[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join(f"{round(x * w + y * (1 - w)):02x}" for x, y in zip(a, b))


def main(path: str, mode: str) -> None:
    pal = PALETTES[mode]
    svg = open(path, encoding="utf-8").read()
    mapping: dict[str, str] = {}

    def repl(m: re.Match) -> str:
        raw = m.group(1).lower()
        if len(raw) == 3:
            raw = "".join(c * 2 for c in raw)
        if raw in pal["keep"]:
            return "#" + raw
        if raw not in mapping:
            w = WEIGHTS[min(len(mapping), len(WEIGHTS) - 1)]
            mapping[raw] = blend(pal["accent"], pal["bg"], w)
        return "#" + mapping[raw]

    svg = re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", repl, svg)
    open(path, "w", encoding="utf-8").write(svg)
    print(f"{path}: {len(mapping)} non-palette colors remapped")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
