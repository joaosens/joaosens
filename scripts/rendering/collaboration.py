"""Renderer for Section 03 — Open Source & Collaboration SVG."""

from __future__ import annotations

from scripts.processing.models import DashboardMetrics
from scripts.rendering.svg_primitives import (
    draw_metric_card,
    draw_repository_row,
    draw_section_header,
    draw_stat_indicator,
    escape_xml,
    svg_document,
)
from scripts.rendering.theme import (
    CANVAS_WIDTH,
    COLORS,
    CONTENT_WIDTH,
    FONT_MONO,
    PADDING_X,
    format_number,
    get_language_color,
)


def render_collaboration(metrics: DashboardMetrics) -> str:
    """Render Section 03 Open Source & Collaboration SVG."""
    width = CANVAS_WIDTH
    top_repos = metrics.top_starred_repositories[:5]
    rows_count = len(top_repos)
    start_y = 216
    height = start_y + max(1, rows_count) * 40 - 6 + 24

    header = draw_section_header(
        "03",
        "OPEN SOURCE & COLLABORATION",
        "Stars, forks, contributor reach, and access-scoped collaborator metrics kept strictly distinct",
        right_label=f"{metrics.eligible_repositories} ELIGIBLE REPOS",
        width=width,
    )

    if metrics.unique_contributors is not None:
        contrib_val = format_number(metrics.unique_contributors)
        contrib_sub = f"{metrics.contributors_accessible_repos}/{metrics.eligible_repositories} accessible"
        contrib_col = COLORS["text_primary"]
    else:
        contrib_val = "Unavailable"
        contrib_sub = metrics.contributors_unavailable_reason or "Restricted"
        contrib_col = COLORS["text_secondary"]

    if metrics.unique_collaborators is not None:
        collab_val = format_number(metrics.unique_collaborators)
        collab_sub = f"{metrics.collaborators_accessible_repos}/{metrics.eligible_repositories} accessible"
        collab_col = COLORS["text_primary"]
    else:
        collab_val = "Restricted"
        collab_sub = (
            "Requires push scope"
            if metrics.collaborators_unavailable_reason in ("requires_authentication", "http_401", "http_403")
            else (metrics.collaborators_unavailable_reason or "Unavailable")
        )
        collab_col = COLORS["text_secondary"]

    card_w = 196
    gap = 16
    card_y = 90
    card_h = 80

    cards = [
        draw_metric_card(
            PADDING_X,
            card_y,
            card_w,
            card_h,
            "STARS",
            format_number(metrics.total_stars),
            "Original projects",
        ),
        draw_metric_card(
            PADDING_X + (card_w + gap),
            card_y,
            card_w,
            card_h,
            "FORKS",
            format_number(metrics.total_forks),
            "Community forks",
        ),
        draw_metric_card(
            PADDING_X + (card_w + gap) * 2,
            card_y,
            card_w,
            card_h,
            "CONTRIBUTORS",
            contrib_val,
            contrib_sub,
            value_color=contrib_col,
        ),
        draw_metric_card(
            PADDING_X + (card_w + gap) * 3,
            card_y,
            card_w,
            card_h,
            "COLLABORATORS",
            collab_val,
            collab_sub,
            value_color=collab_col,
        ),
    ]

    collab_repos_val = (
        str(metrics.collaborative_repositories)
        if metrics.collaborative_repositories is not None
        else "Unavailable"
    )
    strip_y = 192
    strip = (
        f'  <g>\n'
        f'    <rect x="{PADDING_X}" y="{strip_y - 16}" width="{CONTENT_WIDTH}" height="28" rx="5" '
        f'fill="{COLORS["surface"]}" stroke="{COLORS["border_subtle"]}" stroke-width="1"/>\n'
        f'    {draw_stat_indicator(PADDING_X + 14, strip_y + 2, "COLLABORATIVE REPOSITORIES", collab_repos_val, COLORS["accent"])}\n'
        f'    <text x="{width - PADDING_X - 14}" y="{strip_y + 2}" text-anchor="end" '
        f'font-family="{FONT_MONO}" font-size="10.5" fill="{COLORS["text_muted"]}">'
        f"TOP STARRED REPOSITORIES (RANKED)</text>\n"
        f"  </g>"
    )

    repo_rows: list[str] = []
    for idx, repo in enumerate(top_repos, start=1):
        ry = start_y + (idx - 1) * 40
        repo_rows.append(
            draw_repository_row(
                x=PADDING_X,
                y=ry,
                width=CONTENT_WIDTH,
                height=34,
                rank=idx,
                name=repo.name,
                description=repo.description,
                language=repo.primary_language,
                lang_color=get_language_color(repo.primary_language),
                stars=repo.stars,
                forks=repo.forks,
            )
        )

    if not repo_rows:
        repo_rows.append(
            f'<text x="{PADDING_X}" y="{start_y + 20}" font-family="{FONT_MONO}" font-size="12" '
            f'fill="{COLORS["text_muted"]}">{escape_xml("No repositories available.")}</text>'
        )

    body = header + "\n" + "\n".join(cards) + "\n" + strip + "\n" + "\n".join(repo_rows)
    return svg_document(
        width,
        height,
        "Open Source & Collaboration",
        "Stars, forks, contributors, collaborators, and top starred repositories.",
        body,
    )
