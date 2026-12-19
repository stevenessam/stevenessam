#!/usr/bin/env python3
"""Generate Steven's custom GitHub stats card (dark + light SVG).

One card, four columns separated by vertical lines, in the style of the
streak-stats card: Total Contributions, Current Streak (ring + flame),
Longest Streak, Profile views.

Data sources (parsed from their public SVGs, stdlib only):
- streak-stats.demolab.com for contributions / streaks / date ranges
- komarev.com profile-views badge for the views counter

Note: fetching the komarev badge increments the counter by one, so each
run of this script adds one view. Real profile visits are counted by the
discreet 1x1 badge embedded in the README.
"""

import argparse
import html
import re
import sys
import urllib.request
from pathlib import Path

USERNAME = "stevenessam"
STREAK_URL = f"https://streak-stats.demolab.com?user={USERNAME}"
VIEWS_URL = (
    f"https://komarev.com/ghpvc/?username={USERNAME}"
    "&label=Profile%20views&color=576D83&style=flat-square&abbreviated=false"
)

FONT = '"Segoe UI", Ubuntu, sans-serif'

THEMES = {
    "dark": {
        "bg": "#0D1117",
        "border": "#30363D",
        "divider": "#484F58",
        "number": "#FFFFFF",
        "label": "#E6EDF3",
        "dates": "#8B949E",
        "accent": "#58A6FF",
    },
    "light": {
        "bg": "#FFFFFF",
        "border": "#D0D7DE",
        "divider": "#D8DEE4",
        "number": "#24292F",
        "label": "#24292F",
        "dates": "#57606A",
        "accent": "#0969DA",
    },
}

# Flame path (same shape as the streak card), drawn around origin.
FLAME_PATH = (
    "M 1.5 0.67 C 1.5 0.67 2.24 3.32 2.24 5.47 C 2.24 7.53 0.89 9.2 "
    "-1.17 9.2 C -3.23 9.2 -4.79 7.53 -4.79 5.47 L -4.76 5.11 "
    "C -6.78 7.51 -8 10.62 -8 13.99 C -8 18.41 -4.42 22 0 22 "
    "C 4.42 22 8 18.41 8 13.99 C 8 8.6 5.41 3.79 1.5 0.67 Z "
    "M -0.29 19 C -2.07 19 -3.51 17.6 -3.51 15.86 C -3.51 14.24 "
    "-2.46 13.1 -0.7 12.74 C 1.07 12.38 2.9 11.53 3.92 10.16 "
    "C 4.31 11.45 4.51 12.81 4.51 14.2 C 4.51 16.85 2.36 19 -0.29 19 Z"
)


def fetch(url: str) -> str:
    request = urllib.request.Request(
        url, headers={"User-Agent": "stevenessam-stats-card/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def streak_field(svg: str, comment: str) -> str:
    """Extract the text following a marker comment in the streak SVG."""
    pattern = re.compile(
        r"<!--\s*" + re.escape(comment) + r"\s*-->.*?<text[^>]*>\s*([^<]+?)\s*</text>",
        re.DOTALL,
    )
    match = pattern.search(svg)
    if not match:
        raise ValueError(f"Could not parse '{comment}' from streak SVG")
    return html.unescape(match.group(1)).strip()


def parse_streak(svg: str) -> dict:
    return {
        "total": streak_field(svg, "Total Contributions big number"),
        "total_range": streak_field(svg, "Total Contributions range"),
        "current": streak_field(svg, "Current Streak big number"),
        "current_range": streak_field(svg, "Current Streak range"),
        "longest": streak_field(svg, "Longest Streak big number"),
        "longest_range": streak_field(svg, "Longest Streak range"),
    }


def parse_views(svg: str) -> str:
    """The badge SVG holds label + count texts (each twice, with shadow)."""
    texts = [
        html.unescape(t).strip()
        for t in re.findall(r"<text[^>]*>([^<]+)</text>", svg)
    ]
    numbers = [t for t in texts if re.fullmatch(r"[\d,]+", t)]
    if not numbers:
        raise ValueError(f"Could not parse views count from badge SVG: {texts}")
    return numbers[-1]


def text(x, y, content, fill, size, weight=400):
    return (
        f"<text x='{x}' y='{y}' text-anchor='middle' fill='{fill}' "
        f"font-family='{FONT}' font-weight='{weight}' font-size='{size}px'>"
        f"{html.escape(content)}</text>"
    )


def side_column(cx, number, label, sublabel, theme):
    """Column in the Longest Streak style: big number, label, small line."""
    parts = [
        text(cx, 80, number, theme["number"], 28, 700),
        text(cx, 116, label, theme["label"], 14),
    ]
    if sublabel:
        parts.append(text(cx, 146, sublabel, theme["dates"], 12))
    return "\n            ".join(parts)


def render_card(data: dict, theme: dict) -> str:
    width, height = 660, 195
    centers = [82.5, 247.5, 412.5, 577.5]
    dividers = "\n            ".join(
        f"<line x1='{x}' y1='28' x2='{x}' y2='170' stroke-width='1' "
        f"stroke='{theme['divider']}'/>"
        for x in (165, 330, 495)
    )
    return f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {height}' width='{width}px' height='{height}px' direction='ltr' role='img' aria-label='GitHub activity: {html.escape(data['total'])} total contributions, current streak {html.escape(data['current'])}, longest streak {html.escape(data['longest'])}, {html.escape(data['views'])} profile views'>
        <defs>
            <mask id='mask_out_ring_behind_fire'>
                <rect width='{width}' height='{height}' fill='white'/>
                <ellipse cx='{centers[1]}' cy='32' rx='13' ry='18' fill='black'/>
            </mask>
        </defs>
        <rect stroke='{theme['border']}' fill='{theme['bg']}' rx='4.5' x='0.5' y='0.5' width='{width - 1}' height='{height - 1}'/>
        <g>
            {dividers}
        </g>
        <g>
            {side_column(centers[0], data['total'], 'Total Contributions', data['total_range'], theme)}
        </g>
        <g>
            <g mask='url(#mask_out_ring_behind_fire)'>
                <circle cx='{centers[1]}' cy='71' r='40' fill='none' stroke='{theme['accent']}' stroke-width='5'/>
            </g>
            <g transform='translate({centers[1]}, 19.5)'>
                <path d='{FLAME_PATH}' fill='{theme['accent']}'/>
            </g>
            {text(centers[1], 80, data['current'], theme['number'], 28, 700)}
            {text(centers[1], 140, 'Current Streak', theme['label'], 14, 700)}
            {text(centers[1], 166, data['current_range'], theme['dates'], 12)}
        </g>
        <g>
            {side_column(centers[2], data['longest'], 'Longest Streak', data['longest_range'], theme)}
        </g>
        <g>
            {side_column(centers[3], data['views'], 'Profile views', 'Jan 1 - Present', theme)}
        </g>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Where to write stats-card-dark.svg / stats-card-light.svg "
        "(default: repository root, the parent of scripts/)",
    )
    args = parser.parse_args()

    data = parse_streak(fetch(STREAK_URL))
    data["views"] = parse_views(fetch(VIEWS_URL))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        path = args.output_dir / f"stats-card-{name}.svg"
        path.write_text(render_card(data, theme), encoding="utf-8")
        print(f"Wrote {path}")

    print(
        "Data: total={total} ({total_range}), current={current} "
        "({current_range}), longest={longest} ({longest_range}), "
        "views={views}".format(**data)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
