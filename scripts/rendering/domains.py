"""Renderer for Section 05 — Engineering Domains SVG."""

from __future__ import annotations

from scripts.processing.models import DashboardMetrics
from scripts.rendering.svg_primitives import (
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
    format_percentage,
)


def render_domains(metrics: DashboardMetrics) -> str:
    """Render Section 05 Engineering Domains 2-column matrix SVG."""
    width = CANVAS_WIDTH
    cells: list[tuple[str, int, float, list[str], bool]] = [
        (d.domain, d.count, d.percentage, d.repositories, False)
        for d in metrics.domains
    ]
    if metrics.unclassified_repositories > 0:
        uncl_pct = (
            metrics.unclassified_repositories / metrics.eligible_repositories * 100.0
            if metrics.eligible_repositories > 0
            else 0.0
        )
        cells.append(
            (
                "Unclassified (No Metadata)",
                metrics.unclassified_repositories,
                uncl_pct,
                ["Insufficient metadata evidence"],
                True,
            )
        )

    rows_needed = (len(cells) + 1) // 2
    cell_w = 408
    cell_h = 64
    gap_x = 16
    gap_y = 12
    start_y = 92
    height = start_y + (rows_needed * cell_h) + ((rows_needed - 1) * gap_y) + 24

    header = draw_section_header(
        "03",
        "ENGINEERING DOMAINS",
        "Repository classification grounded in metadata, topics, and curated architectural evidence",
        right_label=f"{len(metrics.domains)} DOMAINS",
        width=width,
    )

    max_count = max((c[1] for c in cells), default=1) or 1
    card_nodes: list[str] = []

    for idx, (domain_name, count, pct, repos, is_muted) in enumerate(cells):
        col = idx % 2
        row = idx // 2
        cx = PADDING_X + col * (cell_w + gap_x)
        cy = start_y + row * (cell_h + gap_y)

        fill = COLORS["bg"] if is_muted else COLORS["surface"]
        stroke = COLORS["border_subtle"] if is_muted else COLORS["border"]
        bar_color = COLORS["muted_dot"] if is_muted else COLORS["accent"]
        title_color = COLORS["text_secondary"] if is_muted else COLORS["text_primary"]

        bar = draw_horizontal_bar(
            x=cx + 16,
            y=cy + 31,
            width=cell_w - 32,
            height=5,
            ratio=count / max_count,
            fill_color=bar_color,
        )
        sample_str = " · ".join(repos[:3]) if repos else "No repositories"

        card_nodes.append(
            f'  <g>\n'
            f'    <rect x="{cx}" y="{cy}" width="{cell_w}" height="{cell_h}" rx="6" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>\n'
            f'    <text x="{cx + 16}" y="{cy + 22}" font-family="{FONT_SANS}" font-size="13" '
            f'font-weight="600" fill="{title_color}">{escape_xml(truncate_text(domain_name, 34))}</text>\n'
            f'    <text x="{cx + cell_w - 16}" y="{cy + 22}" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="11.5" font-weight="600" fill="{COLORS["text_primary"]}">{count} '
            f'<tspan fill="{COLORS["text_muted"]}" font-weight="400">({format_percentage(pct)})</tspan></text>\n'
            f"    {bar}\n"
            f'    <text x="{cx + 16}" y="{cy + 52}" font-family="{FONT_MONO}" font-size="10.5" '
            f'fill="{COLORS["text_muted"]}">{escape_xml(truncate_text(sample_str, 54))}</text>\n'
            f"  </g>"
        )

    body = header + "\n" + "\n".join(card_nodes)
    return svg_document(
        width,
        height,
        "Engineering Domains",
        "Engineering domain distribution across joaosens repositories.",
        body,
    )
