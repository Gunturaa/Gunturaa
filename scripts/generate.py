#!/usr/bin/env python3
"""
Animated SVG generator for Gunturaa's GitHub Profile README.
Generates Dark and Light mode contribution-square SVGs with pure CSS animations
(compatible with GitHub's image sanitizer, no external hosting required).

Usage:
  python3 scripts/generate.py          # Render SVGs from data/profile.json
  python3 scripts/generate.py --sync   # Sync live GitHub stats via GraphQL (needs GITHUB_TOKEN) then render
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import math
import os
import sys
import textwrap
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "profile.json"
OUT_DIR = ROOT / "assets" / "svg"

# ---------------------------------------------------------------------------
# Color Themes (Violet Contribution-Square Scale, WCAG AA verified >= 4.5:1)
# ---------------------------------------------------------------------------
THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#0d1117",
        "card_bg": "#111520",
        "card_bg_alt": "#151a28",
        "border": "#252b3d",
        "border_accent": "#4c2f8a",
        "text_primary": "#f0f4fc",
        "text_secondary": "#a4adc2",
        "text_muted": "#8892a8",  # ~5.6:1 on #111520
        "accent_text": "#c4b5fd",  # ~9.7:1 on #111520
        "accent_strong": "#a78bfa",
        "tag_bg": "#1b1f30",
        "tag_border": "#2e354d",
        "tag_text": "#c8d0e3",
        "sq": ["#191e2c", "#3b1d7a", "#6d28d9", "#8b5cf6", "#c4b5fd"],
        "lang_colors": ["#c4b5fd", "#8b5cf6", "#6d28d9", "#4c1d95", "#64748b", "#334155"],
        "portrait": {
            "bg_cell": "#1b162d",
            "levels": ["#120d21", "#2f1b5e", "#5b21b6", "#8b5cf6", "#c4b5fd", "#ede9fe"],
        },
        "glow_color": "#8b5cf6",
    },
    "light": {
        "bg": "#ffffff",
        "card_bg": "#fbfaff",
        "card_bg_alt": "#f4f1fe",
        "border": "#dfd9f2",
        "border_accent": "#b79cf7",
        "text_primary": "#141021",
        "text_secondary": "#47405c",
        "text_muted": "#5d5575",  # ~6.8:1 on #fbfaff
        "accent_text": "#6d28d9",  # ~6.7:1 on #fbfaff
        "accent_strong": "#5b21b6",
        "tag_bg": "#f1ecfe",
        "tag_border": "#d6c8fb",
        "tag_text": "#3f335c",
        "sq": ["#eeeaf8", "#d8c7ff", "#a78bfa", "#7c3aed", "#5b21b6"],
        "lang_colors": ["#5b21b6", "#7c3aed", "#a78bfa", "#c4b5fd", "#64748b", "#cbd5e1"],
        "portrait": {
            "bg_cell": "#ece6fa",
            "levels": ["#231142", "#4c1d95", "#6d28d9", "#8b5cf6", "#c4b5fd", "#ffffff"],
        },
        "glow_color": "#7c3aed",
    },
}

FONT_MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

# ---------------------------------------------------------------------------
# 5x7 Pixel Font for Animated Hero Name
# ---------------------------------------------------------------------------
PIXEL_FONT: dict[str, list[str]] = {
    "A": [
        ".###.",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ],
    "B": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#...#",
        "#...#",
        "####.",
    ],
    "C": [
        ".####",
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        ".####",
    ],
    "D": [
        "####.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "####.",
    ],
    "E": [
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#####",
    ],
    "F": [
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#....",
    ],
    "G": [
        ".####",
        "#....",
        "#....",
        "#.###",
        "#...#",
        "#...#",
        ".###.",
    ],
    "H": [
        "#...#",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ],
    "I": [
        "#####",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "#####",
    ],
    "J": [
        "..###",
        "...#.",
        "...#.",
        "...#.",
        "#..#.",
        "#..#.",
        ".##..",
    ],
    "K": [
        "#...#",
        "#..#.",
        "#.#..",
        "##...",
        "#.#..",
        "#..#.",
        "#...#",
    ],
    "L": [
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#####",
    ],
    "M": [
        "#...#",
        "##.##",
        "#.#.#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
    ],
    "N": [
        "#...#",
        "##..#",
        "#.#.#",
        "#..##",
        "#...#",
        "#...#",
        "#...#",
    ],
    "O": [
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ],
    "P": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#....",
        "#....",
        "#....",
    ],
    "Q": [
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "#..#.",
        ".##.#",
    ],
    "R": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#.#..",
        "#..#.",
        "#...#",
    ],
    "S": [
        ".####",
        "#....",
        "#....",
        ".###.",
        "....#",
        "....#",
        "####.",
    ],
    "T": [
        "#####",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ],
    "U": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ],
    "V": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
    ],
    "W": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "##.##",
        "#...#",
    ],
    "X": [
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        ".#.#.",
        "#...#",
        "#...#",
    ],
    "Y": [
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ],
    "Z": [
        "#####",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        "#....",
        "#####",
    ],
    " ": [
        "...",
        "...",
        "...",
        "...",
        "...",
        "...",
        "...",
    ],
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def svg_wrap(width: int, height: int, title: str, css: str, body: str, defs: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">
  <title>{esc(title)}</title>
  <defs>
    {defs}
  </defs>
  <style>
    * {{ box-sizing: border-box; }}
    .mono {{ font-family: {FONT_MONO}; }}
    .sans {{ font-family: {FONT_SANS}; }}
    {css}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; transition: none !important; }}
      .anim-cell, .anim-row, .anim-tile, .anim-bar {{ opacity: 1 !important; transform: none !important; }}
    }}
  </style>
  {body}
</svg>
"""


# ---------------------------------------------------------------------------
# 1. Hero SVG (Pixel Mosaic Portrait + Animated Block Name)
# ---------------------------------------------------------------------------
def build_portrait_cells(
    avatar_path: Path,
    grid_size: int,
    ox: float,
    oy: float,
    cell: float,
    gap: float,
    theme: dict[str, Any],
) -> str:
    if not avatar_path.exists():
        return ""

    img = Image.open(avatar_path).convert("RGB")
    w, h = img.size
    # Sample corner background color to detect uniform backdrop cleanly
    corners = [
        img.getpixel((4, 4)),
        img.getpixel((w - 5, 4)),
        img.getpixel((4, h - 5)),
        img.getpixel((w - 5, h - 5)),
    ]
    bg_r = sum(c[0] for c in corners) / 4.0
    bg_g = sum(c[1] for c in corners) / 4.0
    bg_b = sum(c[2] for c in corners) / 4.0

    small = img.resize((grid_size, grid_size), Image.Resampling.BOX)
    levels = theme["portrait"]["levels"]
    bg_cell = theme["portrait"]["bg_cell"]
    rects: list[str] = []

    for row in range(grid_size):
        for col in range(grid_size):
            r, g, b = small.getpixel((col, row))
            dist_bg = math.sqrt((r - bg_r) ** 2 + (g - bg_g) ** 2 + (b - bg_b) ** 2)
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0

            if dist_bg < 26 and 0.18 < lum < 0.55:
                fill = bg_cell
                opacity_base = "0.78"
            else:
                if lum < 0.13:
                    idx = 0
                elif lum < 0.25:
                    idx = 1
                elif lum < 0.42:
                    idx = 2
                elif lum < 0.62:
                    idx = 3
                elif lum < 0.78:
                    idx = 4
                else:
                    idx = 5
                fill = levels[idx]
                opacity_base = "1"

            x = ox + col * (cell + gap)
            y = oy + row * (cell + gap)
            delay = ((row + col) * 0.032)
            rects.append(
                f'<rect class="anim-cell px" x="{x:.1f}" y="{y:.1f}" '
                f'width="{cell:.1f}" height="{cell:.1f}" rx="1.6" '
                f'fill="{fill}" fill-opacity="{opacity_base}" '
                f'style="animation-delay:{delay:.2f}s"/>'
            )
    return "\n    ".join(rects)


def render_hero(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    W, H = 840, 304

    # Portrait frame on left: 24x24 grid placed cleanly below top header bar
    grid_n = 24
    p_cell = 7.2
    p_gap = 1.4
    p_total = grid_n * p_cell + (grid_n - 1) * p_gap  # 205.0
    px_ox = 30.0
    px_oy = 66.0

    portrait_svg = build_portrait_cells(
        ROOT / data["avatar_local"], grid_n, px_ox, px_oy, p_cell, p_gap, t
    )

    # Pixel name on right
    name = data["display_name"].upper()
    name_ox = 276.0
    name_oy = 78.0
    n_cell = 9.0
    n_gap = 2.0
    pitch = n_cell + n_gap

    name_rects: list[str] = []
    cursor_col = 0
    for ch in name:
        glyph = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        cols = len(glyph[0])
        for r_idx, row_str in enumerate(glyph):
            for c_idx, ch_bit in enumerate(row_str):
                x = name_ox + (cursor_col + c_idx) * pitch
                y = name_oy + r_idx * pitch
                if ch_bit == "#":
                    # Vary violet brightness across letter depth for rich texture
                    lvl = 4 if (r_idx in (0, 1) or (cursor_col + c_idx + r_idx) % 5 == 0) else 3
                    if r_idx == 6:
                        lvl = 2
                    fill = t["sq"][lvl]
                    glow_attr = ' filter="url(#violetGlow)"' if lvl == 4 else ""
                    delay = 0.25 + (cursor_col + c_idx) * 0.036 + r_idx * 0.025
                    name_rects.append(
                        f'<rect class="anim-cell nm" x="{x:.1f}" y="{y:.1f}" '
                        f'width="{n_cell:.1f}" height="{n_cell:.1f}" rx="2.2" '
                        f'fill="{fill}"{glow_attr} style="animation-delay:{delay:.2f}s"/>'
                    )
                else:
                    # Faint empty contribution square scaffold behind letters
                    name_rects.append(
                        f'<rect x="{x:.1f}" y="{y:.1f}" '
                        f'width="{n_cell:.1f}" height="{n_cell:.1f}" rx="2.2" '
                        f'fill="{t["sq"][0]}" fill-opacity="0.55"/>'
                    )
        cursor_col += cols + 1

    # Subtle decorative legend squares at top-right of hero (real GitHub scale reference)
    legend_x = W - 150
    legend_y = 26
    legend_sq = []
    legend_sq.append(
        f'<text class="mono" x="{legend_x - 36}" y="{legend_y + 9}" font-size="10" fill="{t["text_muted"]}">Less</text>'
    )
    for i, c in enumerate(t["sq"]):
        lx = legend_x + i * 14
        legend_sq.append(
            f'<rect x="{lx}" y="{legend_y}" width="10" height="10" rx="2" fill="{c}"/>'
        )
    legend_sq.append(
        f'<text class="mono" x="{legend_x + 76}" y="{legend_y + 9}" font-size="10" fill="{t["text_muted"]}">More</text>'
    )

    defs = f"""
    <filter id="violetGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    """

    css = """
    @keyframes buildCycle {
      0%   { opacity: 0; transform: scale(0.45); }
      7%   { opacity: 1; transform: scale(1); }
      82%  { opacity: 1; transform: scale(1); }
      91%  { opacity: 0; transform: scale(0.55); }
      100% { opacity: 0; transform: scale(0.45); }
    }
    @keyframes fadeCopy {
      0%   { opacity: 0; transform: translateY(4px); }
      12%  { opacity: 1; transform: translateY(0); }
      84%  { opacity: 1; transform: translateY(0); }
      93%  { opacity: 0; transform: translateY(2px); }
      100% { opacity: 0; transform: translateY(4px); }
    }
    @keyframes blinkCursor {
      0%, 49% { opacity: 1; }
      50%, 100% { opacity: 0.15; }
    }
    .px {
      transform-box: fill-box;
      transform-origin: center;
      opacity: 0;
      animation: buildCycle 14s ease-out infinite;
    }
    .nm {
      transform-box: fill-box;
      transform-origin: center;
      opacity: 0;
      animation: buildCycle 14s cubic-bezier(0.22, 1, 0.36, 1) infinite;
    }
    .copy-in {
      opacity: 0;
      animation: fadeCopy 14s ease-out infinite;
    }
    .cursor {
      animation: blinkCursor 1.1s steps(1, end) infinite;
    }
    """

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>

  <!-- Top-left handle prompt -->
  <rect x="28" y="23" width="9" height="9" rx="2" fill="{t['sq'][3]}"/>
  <text class="mono" x="44" y="32" font-size="12" fill="{t['text_muted']}">{esc(data['username'])} / README.md</text>

  <!-- Top-right contribution scale legend -->
  {"".join(legend_sq)}
  <line x1="28" y1="46" x2="{W - 28}" y2="46" stroke="{t['border']}" stroke-width="1"/>

  <!-- Pixelated avatar frame -->
  <rect x="{px_ox - 6:.1f}" y="{px_oy - 6:.1f}" width="{p_total + 12:.1f}" height="{p_total + 12:.1f}" rx="8" fill="{t['bg']}" stroke="{t['border']}"/>
  <g>
    {portrait_svg}
  </g>

  <!-- Animated block-square username -->
  <g>
    {"".join(name_rects)}
  </g>

  <!-- Subtitle and location -->
  <g class="anim-row copy-in" style="animation-delay:1.5s">
    <text class="sans" x="{name_ox:.1f}" y="196" font-size="16" font-weight="600" fill="{t['text_primary']}">{esc(data['tagline'])}</text>
    <text class="mono" x="{name_ox:.1f}" y="224" font-size="12.5" fill="{t['text_secondary']}">{esc(data['location'])}   ·   {esc(data['website_label'])}</text>

    <!-- Status terminal line -->
    <rect x="{name_ox:.1f}" y="242" width="520" height="30" rx="6" fill="{t['bg']}" stroke="{t['border']}"/>
    <text class="mono" x="{name_ox + 12:.1f}" y="261" font-size="11.5" fill="{t['accent_text']}">$</text>
    <text class="mono" x="{name_ox + 26:.1f}" y="261" font-size="11.5" fill="{t['text_secondary']}">whoami  &gt;  {esc(data['full_name'])} · {data['stats']['public_repos']} public repos · {data['stats']['total_stars']} stars</text>
    <rect class="cursor" x="{name_ox + 498:.1f}" y="251" width="7" height="12" rx="1.5" fill="{t['sq'][3]}"/>
  </g>
    """
    return svg_wrap(W, H, f"{data['username']} GitHub Hero Banner", css, body, defs)


# ---------------------------------------------------------------------------
# 2. About SVG (git log --graph)
# ---------------------------------------------------------------------------
def render_about(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    commits = data["about_commits"]
    W = 840
    row_h = 37
    H = 66 + len(commits) * row_h + 18

    start_y = 76
    rail_x = 40
    end_y = start_y + (len(commits) - 1) * row_h

    rows_svg: list[str] = []
    for idx, c in enumerate(commits):
        cy = start_y + idx * row_h
        is_head = bool(c.get("ref"))
        node_fill = t["sq"][4] if is_head else t["sq"][3] if idx < 3 else t["sq"][2]
        delay = 0.25 + idx * 0.22

        ref_svg = ""
        msg_x = 128
        if is_head:
            ref_text = f"({c['ref']})"
            ref_w = len(ref_text) * 7.2 + 14
            ref_svg = (
                f'<rect x="122" y="{cy - 11}" width="{ref_w:.1f}" height="20" rx="4" '
                f'fill="{t["card_bg_alt"]}" stroke="{t["border_accent"]}"/>'
                f'<text class="mono" x="129" y="{cy + 3}" font-size="11" font-weight="600" '
                f'fill="{t["accent_text"]}">{esc(ref_text)}</text>'
            )
            msg_x = 122 + ref_w + 10

        ring_svg = ""
        if is_head:
            ring_svg = f'<rect x="{rail_x - 8}" y="{cy - 8}" width="16" height="16" rx="4" fill="none" stroke="{t["sq"][3]}" stroke-width="1.3" stroke-opacity="0.65"/>'

        rows_svg.append(
            f'<g class="anim-row commit-row" style="animation-delay:{delay:.2f}s">'
            f"{ring_svg}"
            f'<rect x="{rail_x - 5}" y="{cy - 5}" width="10" height="10" rx="2.2" fill="{node_fill}"/>'
            f'<text class="mono" x="62" y="{cy + 4}" font-size="12" font-weight="600" fill="{t["accent_text"]}">{esc(c["hash"])}</text>'
            f"{ref_svg}"
            f'<text class="sans" x="{msg_x:.1f}" y="{cy + 4}" font-size="13.5" fill="{t["text_primary"]}">{esc(c["message"])}</text>'
            f"</g>"
        )

    css = """
    @keyframes rowCycle {
      0%   { opacity: 0; transform: translateX(-8px); }
      8%   { opacity: 1; transform: translateX(0); }
      85%  { opacity: 1; transform: translateX(0); }
      93%  { opacity: 0; transform: translateX(-4px); }
      100% { opacity: 0; transform: translateX(-8px); }
    }
    @keyframes railDraw {
      0%   { stroke-dashoffset: 260; opacity: 0.2; }
      15%  { stroke-dashoffset: 0; opacity: 1; }
      85%  { stroke-dashoffset: 0; opacity: 1; }
      95%  { stroke-dashoffset: 260; opacity: 0.2; }
      100% { stroke-dashoffset: 260; opacity: 0.2; }
    }
    .commit-row {
      opacity: 0;
      animation: rowCycle 14s ease-out infinite;
    }
    .git-rail {
      stroke-dasharray: 260;
      animation: railDraw 14s ease-out infinite;
    }
    """

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>

  <!-- Section Header -->
  <rect x="26" y="22" width="9" height="9" rx="2" fill="{t['sq'][3]}"/>
  <text class="mono" x="42" y="31" font-size="13.5" font-weight="700" fill="{t['text_primary']}">about</text>
  <text class="mono" x="{W - 26}" y="31" text-anchor="end" font-size="11.5" fill="{t['text_muted']}">git log --graph --oneline</text>
  <line x1="26" y1="46" x2="{W - 26}" y2="46" stroke="{t['border']}" stroke-width="1"/>

  <!-- Branch Rail -->
  <line class="git-rail" x1="{rail_x}" y1="{start_y}" x2="{rail_x}" y2="{end_y}" stroke="{t['border_accent']}" stroke-width="2"/>

  <!-- Commit Entries -->
  {"".join(rows_svg)}
    """
    return svg_wrap(W, H, "About Gunturaa - git log", css, body)


# ---------------------------------------------------------------------------
# 3. Stack SVG (2x8 Tech Grid with Custom Crisp Vector Marks)
# ---------------------------------------------------------------------------
def stack_glyph(name: str, cx: float, cy: float, accent: str, ink: str) -> str:
    """Clean custom geometric marks for each technology (no generic emoji/Lucide)."""
    n = name.lower()
    if n == "typescript":
        return (
            f'<rect x="{cx - 13}" y="{cy - 13}" width="26" height="26" rx="5" fill="{accent}" fill-opacity="0.16" stroke="{accent}" stroke-width="1.4"/>'
            f'<text class="mono" x="{cx}" y="{cy + 4.5}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{ink}">TS</text>'
        )
    if n == "javascript":
        return (
            f'<rect x="{cx - 13}" y="{cy - 13}" width="26" height="26" rx="5" fill="{accent}" fill-opacity="0.16" stroke="{accent}" stroke-width="1.4"/>'
            f'<text class="mono" x="{cx}" y="{cy + 4.5}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{ink}">JS</text>'
        )
    if n == "react":
        return (
            f'<circle cx="{cx}" cy="{cy}" r="2.6" fill="{accent}"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="12" ry="4.8" fill="none" stroke="{ink}" stroke-width="1.3"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="12" ry="4.8" fill="none" stroke="{ink}" stroke-width="1.3" transform="rotate(60 {cx} {cy})"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="12" ry="4.8" fill="none" stroke="{ink}" stroke-width="1.3" transform="rotate(120 {cx} {cy})"/>'
        )
    if n == "next.js":
        return (
            f'<circle cx="{cx}" cy="{cy}" r="12.5" fill="none" stroke="{ink}" stroke-width="1.4"/>'
            f'<path d="M{cx - 5} {cy + 6} V{cy - 6} L{cx + 6} {cy + 7} M{cx + 5} {cy - 6} V{cy + 1}" fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if n == "python":
        return (
            f'<rect x="{cx - 9}" y="{cy - 11}" width="11" height="10" rx="3" fill="{accent}" fill-opacity="0.85"/>'
            f'<rect x="{cx - 2}" y="{cy + 1}" width="11" height="10" rx="3" fill="none" stroke="{ink}" stroke-width="1.5"/>'
            f'<circle cx="{cx - 5.5}" cy="{cy - 7.5}" r="1.2" fill="#ffffff"/>'
            f'<circle cx="{cx + 5.5}" cy="{cy + 7.5}" r="1.2" fill="{accent}"/>'
        )
    if n == "c++":
        return (
            f'<polygon points="{cx},{cy - 13} {cx + 11.5},{cy - 6.5} {cx + 11.5},{cy + 6.5} {cx},{cy + 13} {cx - 11.5},{cy + 6.5} {cx - 11.5},{cy - 6.5}" fill="none" stroke="{accent}" stroke-width="1.4"/>'
            f'<text class="mono" x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{ink}">C++</text>'
        )
    if n == "c#":
        return (
            f'<polygon points="{cx},{cy - 13} {cx + 11.5},{cy - 6.5} {cx + 11.5},{cy + 6.5} {cx},{cy + 13} {cx - 11.5},{cy + 6.5} {cx - 11.5},{cy - 6.5}" fill="{accent}" fill-opacity="0.16" stroke="{accent}" stroke-width="1.4"/>'
            f'<text class="mono" x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="{ink}">C#</text>'
        )
    if n == "php":
        return (
            f'<ellipse cx="{cx}" cy="{cy}" rx="14" ry="9" fill="none" stroke="{accent}" stroke-width="1.4"/>'
            f'<text class="mono" x="{cx}" y="{cy + 3.5}" text-anchor="middle" font-size="9.5" font-weight="700" fill="{ink}">PHP</text>'
        )
    if n == "vite":
        return (
            f'<path d="M{cx - 10} {cy - 9} L{cx} {cy + 11} L{cx + 10} {cy - 9} Z" fill="none" stroke="{ink}" stroke-width="1.4" stroke-linejoin="round"/>'
            f'<path d="M{cx + 2} {cy - 10} L{cx - 3} {cy + 1} H{cx + 2} L{cx - 1} {cy + 9}" fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if n == "tailwind":
        return (
            f'<path d="M{cx - 11} {cy - 2} C{cx - 8} {cy - 8} {cx - 2} {cy - 8} {cx} {cy - 3} C{cx + 2} {cy + 2} {cx + 8} {cy + 2} {cx + 11} {cy - 4}" fill="none" stroke="{accent}" stroke-width="1.9" stroke-linecap="round"/>'
            f'<path d="M{cx - 11} {cy + 5} C{cx - 8} {cy - 1} {cx - 2} {cy - 1} {cx} {cy + 4} C{cx + 2} {cy + 9} {cx + 8} {cy + 9} {cx + 11} {cy + 3}" fill="none" stroke="{ink}" stroke-width="1.6" stroke-linecap="round"/>'
        )
    if n == "node.js":
        return (
            f'<polygon points="{cx},{cy - 13} {cx + 11},{cy - 6.5} {cx + 11},{cy + 6.5} {cx},{cy + 13} {cx - 11},{cy + 6.5} {cx - 11},{cy - 6.5}" fill="none" stroke="{ink}" stroke-width="1.4"/>'
            f'<text class="mono" x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="10" font-weight="700" fill="{accent}">JS</text>'
        )
    if n == "html/css":
        return (
            f'<path d="M{cx - 6} {cy - 5} L{cx - 12} {cy} L{cx - 6} {cy + 5} M{cx + 6} {cy - 5} L{cx + 12} {cy} L{cx + 6} {cy + 5} M{cx + 2} {cy - 7} L{cx - 2} {cy + 7}" fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if n == "flask":
        return (
            f'<path d="M{cx - 4} {cy - 10} H{cx + 4} M{cx - 3} {cy - 10} V{cy - 3} L{cx - 10} {cy + 9} Q{cx - 11} {cy + 11} {cx - 8} {cy + 11} H{cx + 8} Q{cx + 11} {cy + 11} {cx + 10} {cy + 9} L{cx + 3} {cy - 3} V{cy - 10}" fill="none" stroke="{ink}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<line x1="{cx - 6}" y1="{cy + 5}" x2="{cx + 6}" y2="{cy + 5}" stroke="{accent}" stroke-width="2" stroke-linecap="round"/>'
        )
    if n == "mysql":
        return (
            f'<ellipse cx="{cx}" cy="{cy - 7}" rx="10" ry="3.8" fill="none" stroke="{accent}" stroke-width="1.5"/>'
            f'<path d="M{cx - 10} {cy - 7} V{cy + 7} A10 3.8 0 0 0 {cx + 10} {cy + 7} V{cy - 7}" fill="none" stroke="{ink}" stroke-width="1.4"/>'
            f'<path d="M{cx - 10} {cy} A10 3.8 0 0 0 {cx + 10} {cy}" fill="none" stroke="{accent}" stroke-width="1.2" stroke-opacity="0.8"/>'
        )
    if n == "linux":
        return (
            f'<rect x="{cx - 12}" y="{cy - 9}" width="24" height="18" rx="3.5" fill="none" stroke="{ink}" stroke-width="1.4"/>'
            f'<path d="M{cx - 7} {cy - 2} L{cx - 3} {cy + 1.5} L{cx - 7} {cy + 5}" fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<line x1="{cx}" y1="{cy + 5}" x2="{cx + 7}" y2="{cy + 5}" stroke="{accent}" stroke-width="1.7" stroke-linecap="round"/>'
        )
    # ESP32 microcontroller chip with pins
    return (
        f'<rect x="{cx - 8}" y="{cy - 8}" width="16" height="16" rx="2.5" fill="{accent}" fill-opacity="0.18" stroke="{accent}" stroke-width="1.5"/>'
        f'<rect x="{cx - 3.5}" y="{cy - 3.5}" width="7" height="7" rx="1" fill="{ink}"/>'
        f'<path d="M{cx - 4} {cy - 12} V{cy - 8} M{cx} {cy - 12} V{cy - 8} M{cx + 4} {cy - 12} V{cy - 8} '
        f'M{cx - 4} {cy + 8} V{cy + 12} M{cx} {cy + 8} V{cy + 12} M{cx + 4} {cy + 8} V{cy + 12} '
        f'M{cx - 12} {cy - 4} H{cx - 8} M{cx - 12} {cy} H{cx - 8} M{cx - 12} {cy + 4} H{cx - 8} '
        f'M{cx + 8} {cy - 4} H{cx + 12} M{cx + 8} {cy} H{cx + 12} M{cx + 8} {cy + 4} H{cx + 12}" '
        f'stroke="{ink}" stroke-width="1.3" stroke-linecap="round"/>'
    )


def render_stack(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    items = data["stack"][:16]
    W, H = 840, 232
    cols = 8
    tile_w = 88
    tile_h = 72
    gap_x = 11
    gap_y = 12
    total_w = cols * tile_w + (cols - 1) * gap_x
    ox = (W - total_w) / 2.0
    oy = 62

    tiles_svg: list[str] = []
    for idx, item in enumerate(items):
        r = idx // cols
        c = idx % cols
        x = ox + c * (tile_w + gap_x)
        y = oy + r * (tile_h + gap_y)
        cx = x + tile_w / 2.0
        cy = y + 27
        delay = 0.2 + (r * 3 + c) * 0.11

        glyph = stack_glyph(item["name"], cx, cy, t["sq"][3], t["text_primary"])
        tiles_svg.append(
            f'<g class="anim-tile tile" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{tile_w}" height="{tile_h}" rx="8" fill="{t["card_bg_alt"]}" stroke="{t["border"]}"/>'
            f'<rect x="{x + 7:.1f}" y="{y + 7:.1f}" width="4" height="4" rx="1" fill="{t["sq"][2]}"/>'
            f"{glyph}"
            f'<text class="mono" x="{cx:.1f}" y="{y + 59:.1f}" text-anchor="middle" font-size="10.5" fill="{t["text_secondary"]}">{esc(item["name"])}</text>'
            f"</g>"
        )

    css = """
    @keyframes tileCycle {
      0%   { opacity: 0; transform: scale(0.84); }
      7%   { opacity: 1; transform: scale(1); }
      84%  { opacity: 1; transform: scale(1); }
      92%  { opacity: 0; transform: scale(0.9); }
      100% { opacity: 0; transform: scale(0.84); }
    }
    .tile {
      transform-box: fill-box;
      transform-origin: center;
      opacity: 0;
      animation: tileCycle 14s cubic-bezier(0.22, 1, 0.36, 1) infinite;
    }
    """

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>

  <!-- Header -->
  <rect x="26" y="22" width="9" height="9" rx="2" fill="{t['sq'][3]}"/>
  <text class="mono" x="42" y="31" font-size="13.5" font-weight="700" fill="{t['text_primary']}">stack</text>
  <text class="mono" x="{W - 26}" y="31" text-anchor="end" font-size="11.5" fill="{t['text_muted']}">ls ~/stack | wc -l   {len(items)}</text>
  <line x1="26" y1="46" x2="{W - 26}" y2="46" stroke="{t['border']}" stroke-width="1"/>

  {"".join(tiles_svg)}
    """
    return svg_wrap(W, H, "Gunturaa Tech Stack", css, body)


# ---------------------------------------------------------------------------
# 4. Stats & Languages SVG (Side-by-Side Contribution-Block Charts)
# ---------------------------------------------------------------------------
def render_stats_langs(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    W, H = 840, 256
    card_w = 410
    gap = 20
    rx_right = card_w + gap
    st = data["stats"]

    # Build stats rows dynamically from verified numbers
    if st.get("synced_from_graphql") and st.get("prs") is not None:
        stat_rows = [
            ("commits", int(st["contributions_year"])),
            ("pull reqs", int(st["prs"])),
            ("issues", int(st["issues"] or 0)),
            ("stars", int(st["total_stars"])),
            ("repos", int(st["public_repos"])),
        ]
    else:
        stat_rows = [
            ("contrib (1y)", int(st["contributions_year"])),
            ("public repos", int(st["public_repos"])),
            ("stars", int(st["total_stars"])),
            ("followers", int(st["followers"])),
            ("forks", int(st["total_forks"])),
        ]

    max_val = max((v for _, v in stat_rows), default=1) or 1
    bars_svg: list[str] = []
    bar_cols = 16
    sq_s = 10
    sq_g = 3
    bar_x = 122

    for r_idx, (label, val) in enumerate(stat_rows):
        ry = 76 + r_idx * 34
        # Square-root scale so small non-zero numbers still display readable blocks
        filled = max(1, round(math.sqrt(val / max_val) * bar_cols)) if val > 0 else 0
        bars_svg.append(
            f'<text class="mono" x="24" y="{ry + 9}" font-size="11.5" fill="{t["text_secondary"]}">{esc(label)}</text>'
        )
        for c_idx in range(bar_cols):
            sx = bar_x + c_idx * (sq_s + sq_g)
            if c_idx < filled:
                ratio = (c_idx + 1) / max(filled, 1)
                lvl = 1 if ratio < 0.28 else 2 if ratio < 0.58 else 3 if ratio < 0.85 else 4
                fill = t["sq"][lvl]
                delay = 0.25 + r_idx * 0.18 + c_idx * 0.045
                bars_svg.append(
                    f'<rect class="anim-cell sq-bar" x="{sx}" y="{ry}" width="{sq_s}" height="{sq_s}" rx="2.2" '
                    f'fill="{fill}" style="animation-delay:{delay:.2f}s"/>'
                )
            else:
                bars_svg.append(
                    f'<rect x="{sx}" y="{ry}" width="{sq_s}" height="{sq_s}" rx="2.2" fill="{t["sq"][0]}"/>'
                )
        bars_svg.append(
            f'<text class="mono" x="{card_w - 24}" y="{ry + 9}" text-anchor="end" font-size="12.5" font-weight="700" fill="{t["text_primary"]}">{val:,}</text>'
        )

    # Right Card: 10x5 (50-cell) Language Waffle Grid
    langs = data["languages"]
    lang_colors = t["lang_colors"]
    cells_list: list[int] = []
    for idx, lang in enumerate(langs):
        count = round(lang["pct"] / 2.0)
        cells_list.extend([idx] * count)
    while len(cells_list) < 50:
        cells_list.append(len(langs) - 1)
    cells_list = cells_list[:50]

    waffle_svg: list[str] = []
    w_cols = 10
    w_cell = 16
    w_gap = 4.5
    w_ox = rx_right + 26
    w_oy = 66

    for idx, lang_idx in enumerate(cells_list):
        wr = idx // w_cols
        wc = idx % w_cols
        wx = w_ox + wc * (w_cell + w_gap)
        wy = w_oy + wr * (w_cell + w_gap)
        color = lang_colors[lang_idx % len(lang_colors)]
        delay = 0.2 + (wr * 2 + wc) * 0.055
        waffle_svg.append(
            f'<rect class="anim-cell sq-bar" x="{wx:.1f}" y="{wy:.1f}" width="{w_cell}" height="{w_cell}" rx="3" '
            f'fill="{color}" style="animation-delay:{delay:.2f}s"/>'
        )

    # Language Legend (2 columns below waffle, or clean right column next to 10x5!)
    # 10 cols * 20.5 = 200.5px wide -> fits side by side with a 155px legend on the right!
    legend_svg: list[str] = []
    leg_x = w_ox + 216
    for idx, lang in enumerate(langs[:6]):
        ly = 74 + idx * 27
        color = lang_colors[idx % len(lang_colors)]
        legend_svg.append(
            f'<rect x="{leg_x:.1f}" y="{ly - 8}" width="10" height="10" rx="2" fill="{color}"/>'
            f'<text class="sans" x="{leg_x + 16:.1f}" y="{ly + 1}" font-size="11.5" fill="{t["text_primary"]}">{esc(lang["name"])}</text>'
            f'<text class="mono" x="{rx_right + card_w - 22}" y="{ly + 1}" text-anchor="end" font-size="11.5" font-weight="600" fill="{t["text_muted"]}">{lang["pct"]}%</text>'
        )

    css = """
    @keyframes sqPop {
      0%   { opacity: 0; transform: scale(0.45); }
      7%   { opacity: 1; transform: scale(1); }
      84%  { opacity: 1; transform: scale(1); }
      92%  { opacity: 0; transform: scale(0.55); }
      100% { opacity: 0; transform: scale(0.45); }
    }
    .sq-bar {
      transform-box: fill-box;
      transform-origin: center;
      opacity: 0;
      animation: sqPop 14s cubic-bezier(0.22, 1, 0.36, 1) infinite;
    }
    """

    body = f"""
  <!-- Left Card: Stats -->
  <rect x="0.5" y="0.5" width="{card_w - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>
  <rect x="24" y="22" width="9" height="9" rx="2" fill="{t['sq'][3]}"/>
  <text class="mono" x="40" y="31" font-size="13.5" font-weight="700" fill="{t['text_primary']}">stats</text>
  <text class="mono" x="{card_w - 24}" y="31" text-anchor="end" font-size="11" fill="{t['text_muted']}">github.com/{esc(data['username'])}</text>
  <line x1="24" y1="46" x2="{card_w - 24}" y2="46" stroke="{t['border']}" stroke-width="1"/>
  {"".join(bars_svg)}

  <!-- Right Card: Languages -->
  <rect x="{rx_right + 0.5}" y="0.5" width="{card_w - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>
  <rect x="{rx_right + 24}" y="22" width="9" height="9" rx="2" fill="{t['sq'][3]}"/>
  <text class="mono" x="{rx_right + 40}" y="31" font-size="13.5" font-weight="700" fill="{t['text_primary']}">languages</text>
  <text class="mono" x="{rx_right + card_w - 24}" y="31" text-anchor="end" font-size="11" fill="{t['text_muted']}">{esc(data['languages_source_note'])}</text>
  <line x1="{rx_right + 24}" y1="46" x2="{rx_right + card_w - 24}" y2="46" stroke="{t['border']}" stroke-width="1"/>
  {"".join(waffle_svg)}
  {"".join(legend_svg)}
  <text class="mono" x="{w_ox:.1f}" y="{H - 22}" font-size="10.5" fill="{t['text_muted']}">1 square = 2% share · auto-synced daily</text>
    """
    return svg_wrap(W, H, "Gunturaa GitHub Stats and Languages", css, body)


# ---------------------------------------------------------------------------
# 5. Streak / 52-Week Heatmap SVG
# ---------------------------------------------------------------------------
def render_streak(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    W, H = 840, 212

    end_date = datetime.date.fromisoformat(data["calendar_end_date"])
    # Start on Sunday 52 weeks earlier
    days_since_sunday = (end_date.weekday() + 1) % 7
    last_sunday = end_date - datetime.timedelta(days=days_since_sunday)
    start_sunday = last_sunday - datetime.timedelta(weeks=51)
    active_map: dict[str, int] = data.get("calendar_active_days", {})

    cal_ox = 54.0
    cal_oy = 84.0
    cell = 9.0
    gap = 2.4
    pitch = cell + gap

    cells_svg: list[str] = []
    month_labels: list[str] = []
    seen_months: set[tuple[int, int]] = set()
    last_label_x = -999.0
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for week in range(52):
        wk_date = start_sunday + datetime.timedelta(weeks=week)
        ym = (wk_date.year, wk_date.month)
        mx = cal_ox + week * pitch
        if ym not in seen_months and week < 50 and (mx - last_label_x) >= 34.0:
            seen_months.add(ym)
            last_label_x = mx
            month_labels.append(
                f'<text class="mono" x="{mx:.1f}" y="{cal_oy - 10}" font-size="10" fill="{t["text_muted"]}">{month_names[wk_date.month - 1]}</text>'
            )
        else:
            seen_months.add(ym)

        for dow in range(7):
            d = wk_date + datetime.timedelta(days=dow)
            if d > end_date:
                continue
            ds = d.isoformat()
            lvl = int(active_map.get(ds, 0))
            lvl = max(0, min(4, lvl))
            x = cal_ox + week * pitch
            y = cal_oy + dow * pitch
            fill = t["sq"][lvl]
            delay = 0.15 + week * 0.032 + dow * 0.018
            cls = "anim-cell cal-active" if lvl > 0 else "anim-cell cal-idle"
            cells_svg.append(
                f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2" '
                f'fill="{fill}" style="animation-delay:{delay:.2f}s"/>'
            )

    # Day labels
    day_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    day_svg = "".join(
        f'<text class="mono" x="24" y="{cal_oy + idx * pitch + 8:.1f}" font-size="10" fill="{t["text_muted"]}">{lbl}</text>'
        for idx, lbl in day_labels
    )

    st = data["stats"]
    summary_x = 674
    range_label = f"{month_names[start_sunday.month - 1]} {start_sunday.year} - {month_names[end_date.month - 1]} {end_date.year}"

    css = """
    @keyframes calWave {
      0%   { opacity: 0.25; }
      8%   { opacity: 1; }
      85%  { opacity: 1; }
      94%  { opacity: 0.25; }
      100% { opacity: 0.25; }
    }
    @keyframes calPop {
      0%   { opacity: 0; transform: scale(0.4); }
      9%   { opacity: 1; transform: scale(1.12); }
      14%  { opacity: 1; transform: scale(1); }
      84%  { opacity: 1; transform: scale(1); }
      92%  { opacity: 0; transform: scale(0.5); }
      100% { opacity: 0; transform: scale(0.4); }
    }
    .cal-idle {
      animation: calWave 14s ease-out infinite;
    }
    .cal-active {
      transform-box: fill-box;
      transform-origin: center;
      opacity: 0;
      animation: calPop 14s cubic-bezier(0.22, 1, 0.36, 1) infinite;
    }
    """

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>

  <!-- Header -->
  <rect x="26" y="22" width="9" height="9" rx="2" fill="{t['sq'][3]}"/>
  <text class="mono" x="42" y="31" font-size="13.5" font-weight="700" fill="{t['text_primary']}">activity</text>
  <text class="mono" x="{W - 26}" y="31" text-anchor="end" font-size="11.5" fill="{t['text_muted']}">{esc(range_label)}</text>
  <line x1="26" y1="46" x2="{W - 26}" y2="46" stroke="{t['border']}" stroke-width="1"/>

  {"".join(month_labels)}
  {day_svg}
  {"".join(cells_svg)}

  <!-- Summary divider & figures (clean vertical stack, zero horizontal collision) -->
  <line x1="658" y1="62" x2="658" y2="{H - 20}" stroke="{t['border']}" stroke-width="1"/>

  <text class="mono" x="{summary_x}" y="86" font-size="20" font-weight="700" fill="{t['accent_text']}">{st['contributions_year']:,}</text>
  <text class="mono" x="{summary_x}" y="101" font-size="10.5" fill="{t['text_muted']}">contributions (1y)</text>

  <text class="mono" x="{summary_x}" y="132" font-size="17" font-weight="700" fill="{t['text_primary']}">{st['longest_streak']} days</text>
  <text class="mono" x="{summary_x}" y="147" font-size="10.5" fill="{t['text_muted']}">longest streak</text>

  <text class="mono" x="{summary_x}" y="176" font-size="17" font-weight="700" fill="{t['text_primary']}">{st['active_days']} days</text>
  <text class="mono" x="{summary_x}" y="191" font-size="10.5" fill="{t['text_muted']}">active days</text>
    """
    return svg_wrap(W, H, "Gunturaa 52-Week Contribution Activity", css, body)


# ---------------------------------------------------------------------------
# 6. Projects Header & 4 Individual Clickable Project Card SVGs
# ---------------------------------------------------------------------------
def render_projects_header(mode: str) -> str:
    t = THEMES[mode]
    W, H = 840, 38
    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{t['card_bg']}" stroke="{t['border']}"/>
  <rect x="20" y="14.5" width="9" height="9" rx="2" fill="{t['sq'][3]}"/>
  <text class="mono" x="36" y="23.5" font-size="13.5" font-weight="700" fill="{t['text_primary']}">projects</text>
  <text class="mono" x="{W - 20}" y="23.5" text-anchor="end" font-size="11.5" fill="{t['text_muted']}">gh repo list --featured</text>
    """
    return svg_wrap(W, H, "Featured Projects Header", "", body)


def render_project_card(project: dict[str, Any], index: int, mode: str) -> str:
    t = THEMES[mode]
    W, H = 412, 152

    wrapped = textwrap.wrap(project["description"], width=50)[:2]
    desc_lines = "".join(
        f'<text class="sans" x="22" y="{68 + i * 19}" font-size="12.5" fill="{t["text_secondary"]}">{esc(line)}</text>'
        for i, line in enumerate(wrapped)
    )

    # Tech tags at bottom
    tag_x = 22.0
    tags_svg: list[str] = []
    for tag in project["tags"][:4]:
        tw = len(tag) * 6.8 + 16
        if tag_x + tw > W - 20:
            break
        tags_svg.append(
            f'<rect x="{tag_x:.1f}" y="109" width="{tw:.1f}" height="22" rx="5" fill="{t["tag_bg"]}" stroke="{t["tag_border"]}"/>'
            f'<text class="mono" x="{tag_x + tw / 2:.1f}" y="123.5" text-anchor="middle" font-size="10.5" fill="{t["tag_text"]}">{esc(tag)}</text>'
        )
        tag_x += tw + 7

    # Badge (MIT / v1.0 / star count)
    badge = project.get("badge", "Public")
    badge_w = max(44, len(badge) * 7.2 + 16)
    badge_x = W - 22 - badge_w

    # Small square meter in bottom accent bar (12 tiny violet squares)
    bar_sq: list[str] = []
    for i in range(18):
        bx = 22 + i * 20.5
        delay = 0.25 + index * 0.2 + i * 0.04
        lvl = 4 if i >= 14 else 3 if i >= 8 else 2
        bar_sq.append(
            f'<rect class="anim-cell pbar" x="{bx:.1f}" y="{H - 10}" width="16" height="3" rx="1.5" '
            f'fill="{t["sq"][lvl]}" style="animation-delay:{delay:.2f}s"/>'
        )

    css = """
    @keyframes barSweep {
      0%   { opacity: 0.15; }
      10%  { opacity: 1; }
      84%  { opacity: 1; }
      94%  { opacity: 0.15; }
      100% { opacity: 0.15; }
    }
    .pbar {
      animation: barSweep 14s ease-out infinite;
    }
    """

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>

  <!-- Repo icon + Title -->
  <rect x="22" y="23" width="12" height="14" rx="2.5" fill="none" stroke="{t['sq'][3]}" stroke-width="1.5"/>
  <line x1="25" y1="28" x2="31" y2="28" stroke="{t['sq'][3]}" stroke-width="1.3"/>
  <line x1="25" y1="32" x2="29" y2="32" stroke="{t['sq'][3]}" stroke-width="1.3"/>
  <text class="mono" x="42" y="34" font-size="14" font-weight="700" fill="{t['text_primary']}">{esc(project['name'])}</text>

  <!-- Right real badge -->
  <rect x="{badge_x:.1f}" y="19" width="{badge_w:.1f}" height="21" rx="5" fill="{t['card_bg_alt']}" stroke="{t['border_accent']}"/>
  <text class="mono" x="{badge_x + badge_w / 2:.1f}" y="33" text-anchor="middle" font-size="10.5" font-weight="600" fill="{t['accent_text']}">{esc(badge)}</text>

  <!-- Description -->
  {desc_lines}

  <!-- Tech Tags -->
  {"".join(tags_svg)}

  <!-- Animated bottom contribution-bar -->
  {"".join(bar_sq)}
    """
    return svg_wrap(W, H, f"Project {project['name']}", css, body)


# ---------------------------------------------------------------------------
# 7. Clickable Social Button SVGs + Git Push Footer SVG
# ---------------------------------------------------------------------------
def social_icon(sid: str, cx: float, cy: float, color: str) -> str:
    if sid == "portfolio":
        return (
            f'<circle cx="{cx}" cy="{cy}" r="8" fill="none" stroke="{color}" stroke-width="1.5"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="3.8" ry="8" fill="none" stroke="{color}" stroke-width="1.3"/>'
            f'<line x1="{cx - 8}" y1="{cy}" x2="{cx + 8}" y2="{cy}" stroke="{color}" stroke-width="1.3"/>'
        )
    if sid == "linkedin":
        return (
            f'<rect x="{cx - 8}" y="{cy - 8}" width="16" height="16" rx="3" fill="none" stroke="{color}" stroke-width="1.5"/>'
            f'<text class="sans" x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{color}">in</text>'
        )
    if sid == "instagram":
        return (
            f'<rect x="{cx - 8}" y="{cy - 8}" width="16" height="16" rx="4.5" fill="none" stroke="{color}" stroke-width="1.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="3.6" fill="none" stroke="{color}" stroke-width="1.5"/>'
            f'<circle cx="{cx + 4.8}" cy="{cy - 4.8}" r="1.1" fill="{color}"/>'
        )
    # email
    return (
        f'<rect x="{cx - 8.5}" y="{cy - 6}" width="17" height="12" rx="2.2" fill="none" stroke="{color}" stroke-width="1.5"/>'
        f'<path d="M{cx - 8} {cy - 5} L{cx} {cy + 1.5} L{cx + 8} {cy - 5}" fill="none" stroke="{color}" stroke-width="1.4" stroke-linejoin="round"/>'
    )


def render_social_btn(item: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    W, H = 202, 48
    icon = social_icon(item["id"], 24, 24, t["accent_text"])
    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{t['card_bg']}" stroke="{t['border']}"/>
  {icon}
  <text class="sans" x="44" y="21" font-size="12.5" font-weight="600" fill="{t['text_primary']}">{esc(item['label'])}</text>
  <text class="mono" x="44" y="36" font-size="10.5" fill="{t['text_muted']}">{esc(item['handle'])}</text>
    """
    return svg_wrap(W, H, f"{item['label']} ({item['handle']})", "", body)


def render_footer(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    W, H = 840, 74
    total_objs = int(data["stats"]["contributions_year"])
    sq_count = 36
    sq_w = 10
    sq_g = 3.5
    ox = 26.0
    oy = 44.0

    squares: list[str] = []
    for i in range(sq_count):
        sx = ox + i * (sq_w + sq_g)
        ratio = i / (sq_count - 1)
        lvl = 1 if ratio < 0.2 else 2 if ratio < 0.5 else 3 if ratio < 0.82 else 4
        delay = 0.3 + i * 0.055
        squares.append(
            f'<rect x="{sx:.1f}" y="{oy}" width="{sq_w}" height="{sq_w}" rx="2" fill="{t["sq"][0]}"/>'
            f'<rect class="anim-cell fsq" x="{sx:.1f}" y="{oy}" width="{sq_w}" height="{sq_w}" rx="2" '
            f'fill="{t["sq"][lvl]}" style="animation-delay:{delay:.2f}s"/>'
        )

    css = """
    @keyframes pushFill {
      0%   { opacity: 0; }
      5%   { opacity: 1; }
      85%  { opacity: 1; }
      93%  { opacity: 0; }
      100% { opacity: 0; }
    }
    .fsq {
      opacity: 0;
      animation: pushFill 14s ease-out infinite;
    }
    """

    done_x = ox + sq_count * (sq_w + sq_g) + 12
    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}"/>
  <text class="mono" x="26" y="29" font-size="12" fill="{t['accent_text']}">$</text>
  <text class="mono" x="40" y="29" font-size="12" fill="{t['text_primary']}">git push origin main</text>
  <text class="mono" x="{W - 26}" y="29" text-anchor="end" font-size="11" fill="{t['text_muted']}">auto-built via GitHub Actions</text>
  {"".join(squares)}
  <text class="mono" x="{done_x:.1f}" y="53" font-size="11" fill="{t['text_secondary']}">Writing objects: 100% ({total_objs}/{total_objs}), done.</text>
    """
    return svg_wrap(W, H, "Git Push Footer Progress", css, body)


# ---------------------------------------------------------------------------
# Live GitHub GraphQL Sync (Used in GitHub Actions)
# ---------------------------------------------------------------------------
GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    avatarUrl
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        name
        description
        url
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
  }
}
"""

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def sync_from_github(data: dict[str, Any]) -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("Warning: GITHUB_TOKEN not set; skipping live sync and using cached data/profile.json.", file=sys.stderr)
        return data

    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": data["username"]}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "gunturaa-readme-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))

    user = res["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]

    active_days: dict[str, int] = {}
    all_days: list[tuple[str, int]] = []
    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            lvl = LEVEL_MAP.get(day["contributionLevel"], 0)
            all_days.append((day["date"], day["contributionCount"]))
            if lvl > 0:
                active_days[day["date"]] = lvl

    longest = 0
    cur = 0
    for _, count in all_days:
        if count > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0

    repos = user["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    total_forks = sum(r["forkCount"] for r in repos)
    repo_by_name = {r["name"]: r for r in repos}

    # Update featured project stars/forks live
    for proj in data["featured_projects"]:
        live = repo_by_name.get(proj["name"])
        if live:
            proj["stars"] = live["stargazerCount"]
            proj["forks"] = live["forkCount"]
            if live["stargazerCount"] > 0:
                proj["badge"] = f"★ {live['stargazerCount']}"

    # Aggregate language bytes
    lang_bytes: dict[str, int] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            lname = edge["node"]["name"]
            if lname == "Jupyter Notebook":
                continue
            lang_bytes[lname] = lang_bytes.get(lname, 0) + edge["size"]

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda x: -x[1])
    final_langs: list[dict[str, Any]] = []
    used_pct = 0
    for lname, sz in top_langs[:5]:
        pct = max(1, round(sz * 100 / total_bytes))
        used_pct += pct
        final_langs.append({"name": lname, "pct": pct})
    rem = max(0, 100 - used_pct)
    if rem > 0:
        final_langs.append({"name": "Other", "pct": rem})

    data["stats"].update(
        {
            "contributions_year": cal["totalContributions"],
            "public_repos": user["repositories"]["totalCount"],
            "total_stars": total_stars,
            "total_forks": total_forks,
            "followers": user["followers"]["totalCount"],
            "prs": user["pullRequests"]["totalCount"],
            "issues": user["issues"]["totalCount"],
            "longest_streak": longest,
            "active_days": len(active_days),
            "synced_from_graphql": True,
        }
    )
    data["languages"] = final_langs
    data["languages_source_note"] = "by code size"
    if all_days:
        data["calendar_end_date"] = all_days[-1][0]
    data["calendar_active_days"] = active_days

    # Refresh local avatar
    avatar_url = user.get("avatarUrl") or data["avatar_url"]
    avatar_dest = ROOT / data["avatar_local"]
    avatar_dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(avatar_url, avatar_dest)

    DATA_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Synced live GitHub stats for {data['username']}: {cal['totalContributions']} contributions, {total_stars} stars.")
    return data


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def build_all(data: dict[str, Any]) -> list[Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    def save(filename: str, content: str) -> None:
        path = OUT_DIR / filename
        path.write_text(content, encoding="utf-8")
        written.append(path)

    for mode in ("dark", "light"):
        save(f"hero-{mode}.svg", render_hero(data, mode))
        save(f"about-{mode}.svg", render_about(data, mode))
        save(f"stack-{mode}.svg", render_stack(data, mode))
        save(f"stats-langs-{mode}.svg", render_stats_langs(data, mode))
        save(f"streak-{mode}.svg", render_streak(data, mode))
        save(f"projects-header-{mode}.svg", render_projects_header(mode))
        for idx, proj in enumerate(data["featured_projects"][:4], start=1):
            save(f"project-{idx}-{mode}.svg", render_project_card(proj, idx - 1, mode))
        for item in data["socials"][:4]:
            save(f"social-{item['id']}-{mode}.svg", render_social_btn(item, mode))
        save(f"footer-{mode}.svg", render_footer(data, mode))

    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate animated GitHub profile README SVGs.")
    parser.add_argument("--sync", action="store_true", help="Fetch live stats from GitHub GraphQL API first.")
    args = parser.parse_args()

    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if args.sync:
        data = sync_from_github(data)

    files = build_all(data)
    print(f"Generated {len(files)} SVG assets in {OUT_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
