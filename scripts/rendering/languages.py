"""Renderer for Section 02 — Byte-Weighted Language Distribution SVG."""

from __future__ import annotations

from scripts.processing.models import DashboardMetrics
from scripts.rendering.svg_primitives import (
    draw_donut_chart,
    draw_horizontal_bar,
    draw_section_header,
    escape_xml,
    svg_document,
    truncate_text,
)
from scripts.rendering.theme import (
    CANVAS_WIDTH,
    COLORS,
    FONT_MONO,
    FONT_SANS,
    PADDING_X,
    format_bytes,
    format_percentage,
    get_language_color,
)


def render_languages(metrics: DashboardMetrics) -> str:
    """Render Section 02 Language Distribution SVG (donut + ranked byte bars)."""
    width = CANVAS_WIDTH
    rows = metrics.languages_display
    panel_h = max(218, 28 + len(rows) * 28 + 6)
    height = 92 + panel_h + 24

    header = draw_section_header(
        "02",
        "LANGUAGE DISTRIBUTION",
        "Byte-weighted distribution aggregated from GitHub Languages API across eligible repositories",
        right_label=f"{format_bytes(metrics.total_language_bytes)} TOTAL",
        width=width,
    )

    panel_y = 92
    left_w = 290
    right_x = PADDING_X + left_w + 16
    right_w = width - PADDING_X - right_x

    left_panel = f'<rect x="{PADDING_X}" y="{panel_y}" width="{left_w}" height="{panel_h}" rx="6" fill="{COLORS["surface"]}" stroke="{COLORS["border"]}" stroke-width="1"/>'
    right_panel = f'<rect x="{right_x}" y="{panel_y}" width="{right_w}" height="{panel_h}" rx="6" fill="{COLORS["surface"]}" stroke="{COLORS["border"]}" stroke-width="1"/>'

    if rows and metrics.total_language_bytes > 0:
        segments = [
            (stat.bytes_count / metrics.total_language_bytes, get_language_color(stat.name))
            for stat in rows
        ]
        donut = draw_donut_chart(
            cx=PADDING_X + left_w // 2,
            cy=panel_y + panel_h // 2 - 4,
            radius=68,
            thickness=16,
            segments=segments,
            center_value=str(metrics.total_languages_detected),
            center_label="LANGUAGES",
        )
    else:
        donut = (
            f'<text x="{PADDING_X + left_w // 2}" y="{panel_y + panel_h // 2}" '
            f'text-anchor="middle" font-family="{FONT_SANS}" font-size="13" '
            f'fill="{COLORS["text_muted"]}">No language byte data available</text>'
        )

    bar_rows: list[str] = []
    if rows:
        max_pct = max(stat.percentage for stat in rows) or 100.0
        for idx, stat in enumerate(rows):
            ry = panel_y + 26 + idx * 28
            color = get_language_color(stat.name)
            ratio = stat.percentage / max_pct if max_pct > 0 else 0.0
            bar = draw_horizontal_bar(
                x=right_x + 132,
                y=ry - 7,
                width=220,
                height=7,
                ratio=ratio,
                fill_color=color,
            )
            bar_rows.append(
                f'  <g>\n'
                f'    <circle cx="{right_x + 22}" cy="{ry - 3.5}" r="4" fill="{color}"/>\n'
                f'    <text x="{right_x + 34}" y="{ry}" font-family="{FONT_SANS}" font-size="12.5" '
                f'font-weight="600" fill="{COLORS["text_primary"]}">{escape_xml(truncate_text(stat.name, 14))}</text>\n'
                f"    {bar}\n"
                f'    <text x="{right_x + right_w - 92}" y="{ry}" text-anchor="end" '
                f'font-family="{FONT_MONO}" font-size="11.5" font-weight="600" '
                f'fill="{COLORS["text_primary"]}">{format_percentage(stat.percentage)}</text>\n'
                f'    <text x="{right_x + right_w - 18}" y="{ry}" text-anchor="end" '
                f'font-family="{FONT_MONO}" font-size="11" fill="{COLORS["text_muted"]}">'
                f"{escape_xml(format_bytes(stat.bytes_count))}</text>\n"
                f"  </g>"
            )

    body = (
        f"{header}\n"
        f"  {left_panel}\n"
        f"  {right_panel}\n"
        f"  <g>\n    {donut}\n  </g>\n"
        + "\n".join(bar_rows)
    )
    return svg_document(
        width,
        height,
        "Language Distribution",
        "Byte-weighted programming language distribution across joaosens repositories.",
        body,
    )
