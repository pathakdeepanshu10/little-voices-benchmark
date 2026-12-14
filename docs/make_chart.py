"""Draw docs/img/sample-two-skills.svg from results/sample_results.csv.

The chart compares Track 1 (recognised) with Track 2 (errors caught) for the
three synthetic sample models that write words. For such a model the two pull
against each other: writing the word the child meant hides how they said it.
It uses only the Python standard library.

    lvb-report
    python docs/make_chart.py
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "results" / "sample_results.csv"
OUT_PATH = ROOT / "docs" / "img" / "sample-two-skills.svg"

MODELS = [
    ("model-a-autocorrects", "model-a", "auto-corrects the child"),
    ("model-b-literal", "model-b", "writes what it hears"),
    ("model-c-mixed", "model-c", "somewhere in between"),
]
SERIES = [
    ("t1_recognised", "Track 1: understood the word the child meant", "#257de0", -8),
    ("t2_errors_caught", "Track 2: caught the child's errors", "#f47230", 8),
]

WIDTH, HEIGHT = 880, 300
X0, X1 = 260, 840  # plot area, 0% to 100%
ROW_Y = [130, 182, 234]
FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'


def x(value: float) -> float:
    return X0 + value * (X1 - X0)


def load() -> dict[tuple[str, str], tuple[float, float, float]]:
    out = {}
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["slice"] == "overall":
                out[(row["model"], row["metric"])] = (
                    float(row["value"]), float(row["ci_low"]), float(row["ci_high"])
                )
    return out


def main() -> None:
    data = load()
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">',
        "  <title id=\"title\">Synthetic sample: understanding a child and noticing errors are different skills</title>",
    ]
    desc = []
    for key, short, _ in MODELS:
        t1 = data[(key, "t1_recognised")][0]
        t2 = data[(key, "t2_errors_caught")][0]
        desc.append(f"{short}: {t1:.0%} recognised, {t2:.0%} of errors caught")
    s.append(f'  <desc id="desc">Synthetic data, not real models. {"; ".join(desc)}. '
             "Lines show 95% intervals.</desc>")
    s += [
        "  <style>",
        f"    text {{ font-family: {FONT}; fill: #1f2328; }}",
        "    .muted { fill: #59636e; }",
        "    .small { font-size: 12px; }",
        "  </style>",
        f'  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" fill="#ffffff" stroke="#d1d9e0"/>',
        # Title and synthetic tag
        '  <text x="28" y="40" font-size="15" font-weight="600">Two different skills</text>',
        '  <text x="28" y="60" class="small muted">For a model that writes words, writing the word the child meant '
        "hides how they said it. Lines show 95% intervals.</text>",
        f'  <rect x="{WIDTH - 196}" y="24" width="168" height="26" rx="13" fill="#fff8c5" stroke="#d4a72c"/>',
        f'  <text x="{WIDTH - 112}" y="41" text-anchor="middle" font-size="11" font-weight="600" '
        'letter-spacing="0.04em">SYNTHETIC DATA</text>',
    ]
    # Legend
    lx = 28
    for _, label, color, _ in SERIES:
        s.append(f'  <circle cx="{lx + 6}" cy="88" r="6" fill="{color}"/>')
        s.append(f'  <text x="{lx + 18}" y="92" class="small">{label}</text>')
        lx += 18 + len(label) * 6.6 + 28
    # Grid
    for tick in (0, 0.25, 0.5, 0.75, 1.0):
        gx = x(tick)
        s.append(f'  <line x1="{gx:.1f}" y1="108" x2="{gx:.1f}" y2="256" stroke="#e7e7e7"/>')
        s.append(f'  <text x="{gx:.1f}" y="276" text-anchor="middle" class="small muted">{tick:.0%}</text>')
    # Rows
    for (key, short, behaviour), y in zip(MODELS, ROW_Y):
        s.append(f'  <text x="28" y="{y - 3}" font-size="14" font-weight="600">{short}</text>')
        s.append(f'  <text x="28" y="{y + 14}" class="small muted">{behaviour}</text>')
        for metric, _, color, dy in SERIES:
            value, lo, hi = data[(key, metric)]
            cy = y + dy
            s.append(f'  <line x1="{x(lo):.1f}" y1="{cy}" x2="{x(hi):.1f}" y2="{cy}" stroke="{color}" '
                     'stroke-width="2" stroke-linecap="round" stroke-opacity="0.45"/>')
            s.append(f'  <circle cx="{x(value):.1f}" cy="{cy}" r="6" fill="{color}" stroke="#ffffff" stroke-width="2"/>')
            if key == MODELS[0][0]:  # label the story row only, just beyond the interval
                s.append(f'  <text x="{x(hi) + 8 if dy < 0 else x(lo) - 8:.1f}" y="{cy + 4}" '
                         f'text-anchor="{"start" if dy < 0 else "end"}" font-size="12" font-weight="600">'
                         f"{value:.0%}</text>")
    s.append("</svg>")
    OUT_PATH.write_text("\n".join(s) + "\n", encoding="utf-8", newline="\n")  # same bytes on every OS
    print(f"Wrote {OUT_PATH.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
