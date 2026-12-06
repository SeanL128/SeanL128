#!/usr/bin/env python3
"""Render the profile header (assets/header-dark.svg, assets/header-light.svg)
and README.md from data/contributions.json (run fetch_contributions.py first)
and the hand-edited data/profile.json.

All text is Bricolage Grotesque converted to outlines with fontTools, because
GitHub serves README images without web fonts. Colors are seanlindsay.dev's
OKLCH tokens converted to sRGB; the background is transparent so the image
sits on GitHub's own page color. Needs: pip install fonttools."""

import html
import json
import pathlib

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = TTFont(ROOT / "assets" / "fonts" / "BricolageGrotesque.ttf")
CMAP = FONT.getBestCmap()
UPM = FONT["head"].unitsPerEm

# Contrast on GitHub's backgrounds (#0d1117 dark, #ffffff light), WCAG 2:
# dark red 5.5, ink 15.9, soft 8.8; light red 6.2, ink 17.8, soft 7.5.
THEMES = {
    "dark": {"red": "#f34e6a", "ink": "#e9ebef", "soft": "#adb1b8"},
    "light": {"red": "#c01242", "ink": "#16181d", "soft": "#51555c"},
}

W, H = 800, 300
GAP = 32  # minimum space between the two bottom-row runs


def run(text, size, wght, opsz):
    """Return (path data at origin baseline, advance width) for a text run.
    ponytail: no GPOS kerning (fontTools has no shaper); add uharfbuzz if
    a pair ever looks loose."""
    gs = FONT.getGlyphSet(location={"wght": wght, "opsz": opsz})
    s = size / UPM
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    x = 0.0
    for ch in text:
        name = CMAP[ord(ch)]
        gs[name].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        x += gs[name].width * s
    return pen.getCommands(), x


def place(text, x, y, size, wght, opsz, fill, anchor="start"):
    d, w = run(text, size, wght, opsz)
    if anchor == "end":
        x -= w
    return f'<path transform="translate({x:.1f} {y})" fill="{fill}" d="{d}"/>', w


def header(theme, total, languages, shipped):
    c = THEMES[theme]
    parts = []
    # Top row: name left, domain right.
    parts.append(place("Sean Lindsay", 0, 34, 30, 650, 32, c["ink"])[0])
    parts.append(f'<rect x="0" y="48" width="44" height="3" fill="{c["red"]}"/>')
    parts.append(place("seanlindsay.dev", W, 34, 24, 450, 24, c["soft"], "end")[0])
    # Middle: the count, large, beside its label.
    num, nw = place(total, 0, 202, 150, 800, 96, c["red"])
    parts.append(num)
    lx = nw + 26
    parts.append(place("contributions", lx, 158, 30, 500, 30, c["ink"])[0])
    parts.append(place("in the past year", lx, 194, 30, 450, 30, c["soft"])[0])
    # Bottom row: languages left, shipped right; shrink both if they'd touch.
    left, right = " · ".join(languages), shipped
    size = 24
    while run(left, size, 450, 24)[1] + run(right, size, 450, 24)[1] + GAP > W:
        size -= 1
    parts.append(place(left, 0, 282, size, 450, 24, c["ink"])[0])
    parts.append(place(right, W, 282, size, 450, 24, c["ink"], "end")[0])
    title = html.escape(f"Sean Lindsay, seanlindsay.dev. {total} contributions in the past year. "
                        f"Languages: {', '.join(languages)}. Shipped: {shipped}.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img"><title>{title}</title>' + "".join(parts) + "</svg>\n")


def readme(total, languages, shipped, currently):
    alt = html.escape(f"Sean Lindsay: {total} contributions in the past year; languages: "
                      f"{', '.join(languages)}; shipped: {shipped}", quote=True)
    lines = [
        "<picture>",
        '  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">',
        f'  <img src="assets/header-light.svg" width="800" alt="{alt}">',
        "</picture>",
        "",
        "I'm a first-year computer science student at Penn (SEAS) building tools for AI coding agents, "
        "and I'm looking for a summer 2027 internship.",
        "",
    ]
    if currently.strip():  # left out while empty
        lines += [f"**Currently:** {currently.strip()}", ""]
    lines.append("[seanlindsay.dev](https://seanlindsay.dev) · [resume](https://seanlindsay.dev/resume.pdf) · "
                 "[email](mailto:sean@seanlindsay.dev)")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    data = json.loads((ROOT / "data" / "contributions.json").read_text())
    prof = json.loads((ROOT / "data" / "profile.json").read_text())
    total, languages = data["total"], data["languages"]
    if not total:
        raise SystemExit("no contribution total in contributions.json")
    for theme in THEMES:
        (ROOT / "assets" / f"header-{theme}.svg").write_text(header(theme, total, languages, prof["shipped"]))
    (ROOT / "README.md").write_text(readme(total, languages, prof["shipped"], prof.get("currently", "")))
    print("wrote header-dark.svg, header-light.svg, README.md")
