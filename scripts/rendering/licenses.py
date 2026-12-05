"""Renderer for Section 04 — License Coverage SVG."""

from __future__ import annotations

from scripts.processing.models import DashboardMetrics
from scripts.rendering.svg_primitives import (
    draw_horizontal_bar,
    draw_section_header,
    escape_xml,
    svg_document,
)
from scripts.rendering.theme import (
    CANVAS_WIDTH,
    COLORS,
    FONT_MONO,
    FONT_SANS,
    PADDING_X,
    format_percentage,
)


def render_licenses(metrics: DashboardMetrics) -> str:
    """Render Section 04 License Coverage SVG."""
    width = CANVAS_WIDTH
    breakdown_rows = list(metrics.license_distribution[:4])
    row_count = len(breakdown_rows) + 1  # +1 for Undetected / Unlicensed
    card_h = max(136, 46 + row_count * 26 + 14)
    height = 92 + card_h + 24

    header = draw_section_header(
        "04",
        "LICENSE COVERAGE",
        "SPDX license detection status across eligible original repositories",
        right_label=f"{metrics.licensed_repositories}/{metrics.eligible_repositories} LICENSED",
        width=width,
    )

    card_y = 92
    left_w = 320
    right_x = PADDING_X + left_w + 16
    right_w = width - PADDING_X - right_x

    ratio = (
        metrics.licensed_repositories / metrics.eligible_repositories
        if metrics.eligible_repositories > 0
        else 0.0
    )
    coverage_bar = draw_horizontal_bar(
        x=PADDING_X + 20,
        y=card_y + 82,
        width=left_w - 40,
        height=8,
        ratio=ratio,
        fill_color=COLORS["accent"],
    )

    left_card = (
        f'  <g>\n'
        f'    <rect x="{PADDING_X}" y="{card_y}" width="{left_w}" height="{card_h}" rx="6" '
        f'fill="{COLORS["surface"]}" stroke="{COLORS["border"]}" stroke-width="1"/>\n'
        f'    <text x="{PADDING_X + 20}" y="{card_y + 26}" font-family="{FONT_MONO}" font-size="10.5" '
        f'font-weight="600" fill="{COLORS["text_muted"]}" letter-spacing="0.8">COVERAGE RATIO</text>\n'
        f'    <text x="{PADDING_X + 20}" y="{card_y + 66}" font-family="{FONT_SANS}" font-size="32" '
        f'font-weight="700" fill="{COLORS["text_primary"]}">{format_percentage(metrics.license_coverage_pct)}</text>\n'
        f"    {coverage_bar}\n"
        f'    <text x="{PADDING_X + 20}" y="{card_y + 114}" font-family="{FONT_SANS}" font-size="11.5" '
        f'fill="{COLORS["text_secondary"]}">{metrics.licensed_repositories} licensed · '
        f"{metrics.unlicensed_repositories} without detected license</text>\n"
        f"  </g>"
    )

    right_card_bg = (
        f'<rect x="{right_x}" y="{card_y}" width="{right_w}" height="{card_h}" rx="6" '
        f'fill="{COLORS["surface"]}" stroke="{COLORS["border"]}" stroke-width="1"/>\n'
        f'  <text x="{right_x + 20}" y="{card_y + 26}" font-family="{FONT_MONO}" font-size="10.5" '
        f'font-weight="600" fill="{COLORS["text_muted"]}" letter-spacing="0.8">SPDX BREAKDOWN</text>'
    )

    entries: list[tuple[str, int, float, str]] = [
        (item.spdx_id, item.count, item.percentage, COLORS["accent"])
        for item in breakdown_rows
    ]
    unlicensed_pct = (
        (metrics.unlicensed_repositories / metrics.eligible_repositories) * 100.0
        if metrics.eligible_repositories > 0
        else 0.0
    )
    entries.append(("No detected license", metrics.unlicensed_repositories, unlicensed_pct, COLORS["muted_dot"]))

    rows_markup: list[str] = []
    for idx, (label, count, pct, bar_color) in enumerate(entries):
        ry = card_y + 52 + idx * 26
        bar = draw_horizontal_bar(
            x=right_x + 170,
            y=ry - 7,
            width=190,
            height=7,
            ratio=pct / 100.0,
            fill_color=bar_color,
        )
        rows_markup.append(
            f'  <g>\n'
            f'    <text x="{right_x + 20}" y="{ry}" font-family="{FONT_SANS}" font-size="12" '
            f'font-weight="600" fill="{COLORS["text_primary"]}">{escape_xml(label)}</text>\n'
            f"    {bar}\n"
            f'    <text x="{right_x + right_w - 76}" y="{ry}" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="11.5" fill="{COLORS["text_primary"]}">{count} repos</text>\n'
            f'    <text x="{right_x + right_w - 20}" y="{ry}" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="11" fill="{COLORS["text_muted"]}">{format_percentage(pct)}</text>\n'
            f"  </g>"
        )

    body = header + "\n" + left_card + "\n  " + right_card_bg + "\n" + "\n".join(rows_markup)
    return svg_document(
        width,
        height,
        "License Coverage",
        "SPDX license coverage and breakdown across eligible repositories.",
        body,
    )
