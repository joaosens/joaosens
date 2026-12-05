"""Renderer for Section 01 — Global Overview SVG."""

from __future__ import annotations

from scripts.processing.models import DashboardMetrics
from scripts.rendering.svg_primitives import draw_metric_card, escape_xml, svg_document, truncate_text
from scripts.rendering.theme import (
    CANVAS_WIDTH,
    COLORS,
    CONTENT_WIDTH,
    FONT_MONO,
    FONT_SANS,
    PADDING_X,
    format_bytes,
    format_number,
)


def render_overview(metrics: DashboardMetrics) -> str:
    """Render the Global Overview SVG hero & KPI grid."""
    width = CANVAS_WIDTH
    height = 352

    profile = metrics.user_profile
    display_name = profile.name or metrics.owner
    meta_parts = [p for p in [profile.company, profile.location, profile.blog] if p]
    meta_line = " · ".join(meta_parts) if meta_parts else f"github.com/{metrics.owner}"

    if metrics.unique_contributors is not None:
        contrib_val = format_number(metrics.unique_contributors)
        contrib_sub = f"Across {metrics.contributors_accessible_repos}/{metrics.eligible_repositories} repos"
        contrib_color = COLORS["text_primary"]
    else:
        contrib_val = "Unavailable"
        contrib_sub = metrics.contributors_unavailable_reason or "Endpoint restricted"
        contrib_color = COLORS["text_secondary"]

    repo_sub = (
        f"{metrics.total_owned_repositories} owned · "
        f"{metrics.excluded_fork_repositories} forks excluded · "
        f"{metrics.archived_repositories} archived"
    )

    card_w = 266
    card_h = 94
    gap_x = 17
    row1_y = 122
    row2_y = 232

    cards = [
        draw_metric_card(
            PADDING_X,
            row1_y,
            card_w,
            card_h,
            "ELIGIBLE REPOSITORIES",
            format_number(metrics.eligible_repositories),
            repo_sub,
            accent=True,
        ),
        draw_metric_card(
            PADDING_X + card_w + gap_x,
            row1_y,
            card_w,
            card_h,
            "TOTAL STARS",
            format_number(metrics.total_stars),
            f"Across {metrics.eligible_repositories} original repositories",
        ),
        draw_metric_card(
            PADDING_X + (card_w + gap_x) * 2,
            row1_y,
            card_w,
            card_h,
            "TOTAL FORKS",
            format_number(metrics.total_forks),
            f"{profile.followers} followers · {profile.following} following",
        ),
        draw_metric_card(
            PADDING_X,
            row2_y,
            card_w,
            card_h,
            "UNIQUE CONTRIBUTORS",
            contrib_val,
            contrib_sub,
            value_color=contrib_color,
        ),
        draw_metric_card(
            PADDING_X + card_w + gap_x,
            row2_y,
            card_w,
            card_h,
            "LICENSED REPOSITORIES",
            f"{metrics.licensed_repositories}/{metrics.eligible_repositories}",
            f"{metrics.license_coverage_pct:.1f}% SPDX license coverage",
        ),
        draw_metric_card(
            PADDING_X + (card_w + gap_x) * 2,
            row2_y,
            card_w,
            card_h,
            "LANGUAGES DETECTED",
            format_number(metrics.total_languages_detected),
            f"{format_bytes(metrics.total_language_bytes)} aggregated bytes",
        ),
    ]

    hero = (
        f'  <g id="hero-header">\n'
        f'    <rect x="{PADDING_X}" y="22" width="38" height="20" rx="4" '
        f'fill="{COLORS["accent_surface"]}" stroke="{COLORS["accent_border"]}" stroke-width="1"/>\n'
        f'    <text x="{PADDING_X + 19}" y="35.5" text-anchor="middle" font-family="{FONT_MONO}" '
        f'font-size="10" font-weight="700" fill="{COLORS["accent_soft"]}">01</text>\n'
        f'    <text x="{PADDING_X + 48}" y="35.5" font-family="{FONT_MONO}" font-size="11" '
        f'font-weight="600" fill="{COLORS["accent_soft"]}" letter-spacing="1.2">'
        f"JOAOSENS — ENGINEERING INTELLIGENCE</text>\n"
        f'    <text x="{width - PADDING_X}" y="35.5" text-anchor="end" font-family="{FONT_MONO}" '
        f'font-size="11" fill="{COLORS["text_muted"]}">{escape_xml(truncate_text(meta_line, 44))}</text>\n'
        f'    <text x="{PADDING_X}" y="68" font-family="{FONT_SANS}" font-size="22" '
        f'font-weight="700" fill="{COLORS["text_primary"]}" letter-spacing="-0.4">'
        f"{escape_xml(display_name)}</text>\n"
        f'    <text x="{PADDING_X}" y="90" font-family="{FONT_SANS}" font-size="12.5" '
        f'fill="{COLORS["text_secondary"]}">'
        f"An overview of the systems, technologies and engineering work behind my repositories.</text>\n"
        f'    <line x1="{PADDING_X}" y1="106" x2="{PADDING_X + CONTENT_WIDTH}" y2="106" '
        f'stroke="{COLORS["hairline"]}" stroke-width="1"/>\n'
        f"  </g>"
    )

    body = hero + "\n" + "\n".join(cards)
    return svg_document(
        width,
        height,
        "JOAOSENS — Engineering Intelligence Overview",
        f"Global engineering telemetry for GitHub account {metrics.owner}.",
        body,
    )
