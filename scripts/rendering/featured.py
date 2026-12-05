"""Renderer for Section 06 — Featured Projects Portfolio SVG."""

from __future__ import annotations

from scripts.processing.models import DashboardMetrics
from scripts.rendering.svg_primitives import (
    draw_pill,
    draw_section_header,
    escape_xml,
    svg_document,
    truncate_text,
)
from scripts.rendering.theme import (
    CANVAS_WIDTH,
    COLORS,
    CONTENT_WIDTH,
    FONT_MONO,
    FONT_SANS,
    PADDING_X,
    get_language_color,
)


def render_featured_projects(metrics: DashboardMetrics) -> str:
    """Render Section 06 Featured Projects SVG showcase."""
    width = CANVAS_WIDTH
    projects = metrics.featured_projects
    row_h = 62
    gap_y = 10
    start_y = 92
    height = start_y + max(1, len(projects)) * row_h + max(0, len(projects) - 1) * gap_y + 24

    header = draw_section_header(
        "06",
        "FEATURED PROJECTS",
        "Selected engineering systems sourced directly from repository metadata",
        right_label=f"{len(projects)} PROJECTS",
        width=width,
    )

    cards: list[str] = []
    for idx, proj in enumerate(projects, start=1):
        cy = start_y + (idx - 1) * (row_h + gap_y)
        lang_color = get_language_color(proj.primary_language)
        lang_label = proj.primary_language or "N/A"
        domain_label = proj.domain or "Unclassified"

        pill_svg, _ = draw_pill(
            x=PADDING_X + 225,
            y=cy + 11,
            text=domain_label,
            border_color=COLORS["accent_border"],
            text_color=COLORS["accent_soft"],
            fill_color=COLORS["accent_surface"],
        )

        desc = truncate_text(proj.description, 102)
        cards.append(
            f'  <g>\n'
            f'    <rect x="{PADDING_X}" y="{cy}" width="{CONTENT_WIDTH}" height="{row_h}" rx="6" '
            f'fill="{COLORS["surface"]}" stroke="{COLORS["border"]}" stroke-width="1"/>\n'
            f'    <rect x="{PADDING_X + 1}" y="{cy + 10}" width="3" height="{row_h - 20}" rx="1.5" '
            f'fill="{COLORS["accent"]}"/>\n'
            f'    <text x="{PADDING_X + 16}" y="{cy + 25}" font-family="{FONT_MONO}" font-size="11" '
            f'font-weight="600" fill="{COLORS["text_muted"]}">{idx:02d}</text>\n'
            f'    <text x="{PADDING_X + 42}" y="{cy + 25}" font-family="{FONT_SANS}" font-size="14" '
            f'font-weight="700" fill="{COLORS["text_primary"]}">{escape_xml(truncate_text(proj.name, 24))}</text>\n'
            f"    {pill_svg}\n"
            f'    <circle cx="{PADDING_X + CONTENT_WIDTH - 165}" cy="{cy + 21}" r="4" fill="{lang_color}"/>\n'
            f'    <text x="{PADDING_X + CONTENT_WIDTH - 155}" y="{cy + 25}" font-family="{FONT_SANS}" '
            f'font-size="12" fill="{COLORS["text_secondary"]}">{escape_xml(lang_label)}</text>\n'
            f'    <text x="{PADDING_X + CONTENT_WIDTH - 18}" y="{cy + 25}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="12" font-weight="600" '
            f'fill="{COLORS["text_primary"]}">★ {proj.stars}</text>\n'
            f'    <text x="{PADDING_X + 42}" y="{cy + 47}" font-family="{FONT_SANS}" font-size="12" '
            f'fill="{COLORS["text_secondary"]}">{escape_xml(desc)}</text>\n'
            f"  </g>"
        )

    body = header + "\n" + "\n".join(cards)
    return svg_document(
        width,
        height,
        "Featured Projects",
        "Featured engineering repositories for joaosens.",
        body,
    )
