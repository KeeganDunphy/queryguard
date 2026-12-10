"""Regenerate the README chart from the saved evaluation report."""

from html import escape
import json
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
report = json.loads((PROJECT_DIR / "reports" / "evaluation.json").read_text(encoding="utf-8"))
rows = [
    (group["label"], group["passed"] / group["total"], f'{group["passed"]}/{group["total"]}')
    for group in report["summary"]
]
title = "Checks passed in the QueryGuard development suite"
unit = "Share of authored cases passed"
maximum = max(value for label, value, display in rows) or 1
height = 100 + 62 * len(rows)
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {height}" role="img" aria-labelledby="title description">',
    f'<title id="title">{escape(title)}</title>',
    f'<desc id="description">{escape(unit)}. Bars start at zero. '
    + escape(". ".join(f"{label}: {display}" for label, value, display in rows))
    + "</desc>",
    f'<rect width="820" height="{height}" rx="8" fill="#f6f4ee"/>',
    f'<text x="24" y="32" fill="#203d35" font-family="Arial,sans-serif" font-size="20" font-weight="bold">{escape(title)}</text>',
    f'<text x="24" y="54" fill="#56665e" font-family="Arial,sans-serif" font-size="13">{escape(unit)} · shared zero-based scale</text>',
]
for index, (label, value, display) in enumerate(rows):
    top = 84 + 62 * index
    parts.extend(
        [
            f'<text x="24" y="{top}" fill="#203d35" font-family="Arial,sans-serif" font-size="14">{escape(label)}</text>',
            f'<text x="790" y="{top}" text-anchor="end" fill="#203d35" font-family="Arial,sans-serif" font-size="14">{escape(display)}</text>',
            f'<rect x="24" y="{top+10}" width="766" height="12" fill="#e2e6dc"/>',
            f'<rect x="24" y="{top+10}" width="{766*value/maximum:.1f}" height="12" fill="#203d35"/>',
        ]
    )
parts.append("</svg>")
output = PROJECT_DIR / "reports" / "results.svg"
output.write_text("\n".join(parts), encoding="utf-8")
print(output)
