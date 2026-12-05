"""Renderer for Section 07 — Data Freshness Telemetry Bar SVG."""

from __future__ import annotations

from scripts.processing.models import DashboardMetrics
from scripts.rendering.svg_primitives import escape_xml, svg_document
from scripts.rendering.theme import (
    CANVAS_WIDTH,
    COLORS,
    CONTENT_WIDTH,
    FONT_MONO,
    PADDING_X,
    format_utc_timestamp,
)


def render_freshness(metrics: DashboardMetrics) -> str:
    """Render Section 07 Data Freshness footer SVG."""
    width = CANVAS_WIDTH
    height = 56
    ts_label = format_utc_timestamp(metrics.collected_at_utc)
    inventory_label = (
        f"PROCESSED: {metrics.eligible_repositories} ELIGIBLE / "
        f"{metrics.total_owned_repositories} OWNED"
    )
    source_label = f"SOURCE: {metrics.data_source.upper()}"

    body = (
        f'  <g id="data-freshness">\n'
        f'    <rect x="{PADDING_X}" y="12" width="{CONTENT_WIDTH}" height="32" rx="6" '
        f'fill="{COLORS["surface"]}" stroke="{COLORS["border_subtle"]}" stroke-width="1"/>\n'
        f'    <circle cx="{PADDING_X + 18}" cy="28" r="4" fill="{COLORS["success"]}"/>\n'
        f'    <text x="{PADDING_X + 30}" y="32" font-family="{FONT_MONO}" font-size="11" '
        f'fill="{COLORS["text_secondary"]}">'
        f'<tspan fill="{COLORS["text_muted"]}">LAST SYNC: </tspan>'
        f'<tspan fill="{COLORS["text_primary"]}" font-weight="600">{escape_xml(ts_label)}</tspan>'
        f"</text>\n"
        f'    <text x="{width / 2:.0f}" y="32" text-anchor="middle" font-family="{FONT_MONO}" '
        f'font-size="11" fill="{COLORS["text_secondary"]}">{escape_xml(inventory_label)}</text>\n'
        f'    <text x="{width - PADDING_X - 16}" y="32" text-anchor="end" font-family="{FONT_MONO}" '
        f'font-size="11" fill="{COLORS["text_muted"]}">{escape_xml(source_label)}</text>\n'
        f"  </g>"
    )

    return svg_document(
        width,
        height,
        "Data Freshness",
        "Last update timestamp and repository processing summary.",
        body,
        include_grid=False,
    )
