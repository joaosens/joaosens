"""Reusable self-contained SVG drawing primitives."""

from __future__ import annotations

import math
from html import escape

from scripts.rendering.theme import COLORS, FONT_MONO, FONT_SANS, PADDING_X


def escape_xml(text: str | None) -> str:
    """Escape text for safe XML attribute and element interpolation."""
    if text is None:
        return ""
    return escape(str(text), quote=True)


def truncate_text(text: str | None, max_chars: int) -> str:
    """Truncate text cleanly without breaking layout boundaries."""
    if not text:
        return ""
    cleaned = " ".join(str(text).split())
    if len(cleaned) <= max_chars:
        return cleaned
    if max_chars <= 3:
        return cleaned[:max_chars]
    cut = cleaned[: max_chars - 1].rstrip()
    if " " in cut and len(cut) > max_chars // 2:
        cut = cut.rsplit(" ", 1)[0].rstrip(",;:- ")
    return f"{cut}…"


def svg_document(
    width: int,
    height: int,
    title: str,
    desc: str,
    body: str,
    include_grid: bool = True,
) -> str:
    """Wrap SVG elements in a self-contained accessible SVG root."""
    grid_defs = ""
    grid_rect = ""
    if include_grid:
        grid_defs = (
            f'<defs>'
            f'<pattern id="tech-grid" width="24" height="24" patternUnits="userSpaceOnUse">'
            f'<path d="M 24 0 L 0 0 0 24" fill="none" stroke="{COLORS["grid"]}" stroke-width="1"/>'
            f'</pattern>'
            f'</defs>'
        )
        grid_rect = f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10" fill="url(#tech-grid)" opacity="0.65"/>'

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape_xml(title)}">\n'
        f"  <title>{escape_xml(title)}</title>\n"
        f"  <desc>{escape_xml(desc)}</desc>\n"
        f"  {grid_defs}\n"
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" '
        f'fill="{COLORS["bg"]}" stroke="{COLORS["border"]}" stroke-width="1"/>\n'
        f"  {grid_rect}\n"
        f"{body}\n"
        f"</svg>\n"
    )


def draw_section_header(
    index_label: str,
    title: str,
    subtitle: str,
    right_label: str | None = None,
    width: int = 880,
) -> str:
    """Draw standardized observability section header with index badge and hairline."""
    right_x = width - PADDING_X
    right_markup = ""
    if right_label:
        right_markup = (
            f'<text x="{right_x}" y="38" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="11" font-weight="600" fill="{COLORS["text_muted"]}" letter-spacing="0.8">'
            f'{escape_xml(right_label)}</text>'
        )

    return (
        f'  <g id="section-header-{escape_xml(index_label)}">\n'
        f'    <rect x="{PADDING_X}" y="24" width="28" height="20" rx="4" '
        f'fill="{COLORS["accent_surface"]}" stroke="{COLORS["accent_border"]}" stroke-width="1"/>\n'
        f'    <text x="{PADDING_X + 14}" y="38" text-anchor="middle" font-family="{FONT_MONO}" '
        f'font-size="11" font-weight="700" fill="{COLORS["accent_soft"]}">{escape_xml(index_label)}</text>\n'
        f'    <text x="{PADDING_X + 38}" y="39" font-family="{FONT_SANS}" font-size="14" '
        f'font-weight="700" fill="{COLORS["text_primary"]}" letter-spacing="0.9">{escape_xml(title)}</text>\n'
        f"    {right_markup}\n"
        f'    <text x="{PADDING_X}" y="60" font-family="{FONT_SANS}" font-size="12" '
        f'fill="{COLORS["text_secondary"]}">{escape_xml(subtitle)}</text>\n'
        f'    <line x1="{PADDING_X}" y1="74" x2="{width - PADDING_X}" y2="74" '
        f'stroke="{COLORS["hairline"]}" stroke-width="1"/>\n'
        f"  </g>"
    )


def draw_metric_card(
    x: int,
    y: int,
    width: int,
    height: int,
    label: str,
    value: str,
    subtext: str | None = None,
    accent: bool = False,
    value_color: str | None = None,
) -> str:
    """Draw a structured KPI card with uppercase mono label, prominent value, and subtext."""
    fill = COLORS["accent_surface"] if accent else COLORS["surface"]
    stroke = COLORS["accent_border"] if accent else COLORS["border"]
    val_fill = value_color or COLORS["text_primary"]
    value_size = 24 if len(value) <= 10 else 18

    accent_bar = ""
    if accent:
        accent_bar = (
            f'<rect x="{x + 1}" y="{y + 10}" width="3" height="{height - 20}" rx="1.5" '
            f'fill="{COLORS["accent"]}"/>'
        )

    sub_markup = ""
    if subtext:
        sub_markup = (
            f'<text x="{x + 16}" y="{y + height - 15}" font-family="{FONT_SANS}" '
            f'font-size="11" fill="{COLORS["text_muted"]}">{escape_xml(truncate_text(subtext, 40))}</text>'
        )

    return (
        f'  <g>\n'
        f'    <rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>\n'
        f"    {accent_bar}\n"
        f'    <text x="{x + 16}" y="{y + 23}" font-family="{FONT_MONO}" font-size="10" '
        f'font-weight="600" fill="{COLORS["text_muted"]}" letter-spacing="0.8">{escape_xml(label)}</text>\n'
        f'    <text x="{x + 16}" y="{y + 53}" font-family="{FONT_SANS}" font-size="{value_size}" '
        f'font-weight="700" fill="{val_fill}" letter-spacing="-0.4">{escape_xml(value)}</text>\n'
        f"    {sub_markup}\n"
        f"  </g>"
    )


def draw_horizontal_bar(
    x: int,
    y: int,
    width: int,
    height: int,
    ratio: float,
    fill_color: str,
    track_color: str | None = None,
) -> str:
    """Draw a crisp horizontal progress/distribution bar."""
    clamped = max(0.0, min(1.0, ratio))
    fill_w = max(4.0, round(width * clamped, 2)) if clamped > 0 else 0.0
    radius = min(height / 2, 3)
    track = track_color or COLORS["track"]

    fill_rect = ""
    if fill_w > 0:
        fill_rect = (
            f'<rect x="{x}" y="{y}" width="{fill_w}" height="{height}" '
            f'rx="{radius}" fill="{fill_color}"/>'
        )

    return (
        f'<g>'
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{track}"/>'
        f"{fill_rect}"
        f"</g>"
    )


def draw_donut_chart(
    cx: int,
    cy: int,
    radius: int,
    thickness: int,
    segments: list[tuple[float, str]],
    center_value: str,
    center_label: str,
) -> str:
    """Draw a vector donut chart using circle stroke-dasharray segments."""
    circumference = 2.0 * math.pi * radius
    parts: list[str] = [
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
        f'stroke="{COLORS["track"]}" stroke-width="{thickness}"/>'
    ]

    non_zero = [(ratio, color) for ratio, color in segments if ratio > 0]
    gap = 2.0 if len(non_zero) > 1 else 0.0
    offset = 0.0

    for ratio, color in non_zero:
        seg_len = circumference * ratio
        visible_len = max(1.5, seg_len - gap) if seg_len > gap else seg_len
        dash_array = f"{visible_len:.2f} {circumference:.2f}"
        dash_offset = f"{-offset:.2f}"
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
            f'stroke="{color}" stroke-width="{thickness}" stroke-linecap="butt" '
            f'stroke-dasharray="{dash_array}" stroke-dashoffset="{dash_offset}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += seg_len

    parts.append(
        f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-family="{FONT_SANS}" '
        f'font-size="24" font-weight="700" fill="{COLORS["text_primary"]}">{escape_xml(center_value)}</text>'
    )
    parts.append(
        f'<text x="{cx}" y="{cy + 21}" text-anchor="middle" font-family="{FONT_MONO}" '
        f'font-size="10" font-weight="600" fill="{COLORS["text_muted"]}" letter-spacing="0.8">'
        f'{escape_xml(center_label)}</text>'
    )
    return "\n    ".join(parts)


def draw_stat_indicator(
    x: int,
    y: int,
    label: str,
    value: str,
    dot_color: str | None = None,
) -> str:
    """Draw a compact inline status indicator with optional colored dot."""
    dot = dot_color or COLORS["accent"]
    return (
        f'<g>'
        f'<circle cx="{x + 4}" cy="{y - 4}" r="3.5" fill="{dot}"/>'
        f'<text x="{x + 14}" y="{y}" font-family="{FONT_MONO}" font-size="11" '
        f'fill="{COLORS["text_secondary"]}">'
        f'<tspan fill="{COLORS["text_muted"]}">{escape_xml(label)}: </tspan>'
        f'<tspan fill="{COLORS["text_primary"]}" font-weight="600">{escape_xml(value)}</tspan>'
        f"</text>"
        f"</g>"
    )


def draw_pill(
    x: int,
    y: int,
    text: str,
    border_color: str | None = None,
    text_color: str | None = None,
    fill_color: str | None = None,
) -> tuple[str, int]:
    """Draw a compact pill badge and return (svg_markup, pixel_width)."""
    est_width = max(48, int(len(text) * 6.5) + 18)
    fill = fill_color or COLORS["surface_elevated"]
    stroke = border_color or COLORS["border"]
    fg = text_color or COLORS["text_secondary"]
    markup = (
        f'<g>'
        f'<rect x="{x}" y="{y}" width="{est_width}" height="20" rx="4" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="{x + est_width / 2:.1f}" y="{y + 13.5}" text-anchor="middle" '
        f'font-family="{FONT_MONO}" font-size="10" font-weight="500" fill="{fg}">'
        f"{escape_xml(text)}</text>"
        f"</g>"
    )
    return markup, est_width


def draw_repository_row(
    x: int,
    y: int,
    width: int,
    height: int,
    rank: int,
    name: str,
    description: str | None,
    language: str | None,
    lang_color: str,
    stars: int,
    forks: int,
    right_tag: str | None = None,
) -> str:
    """Draw a compact, clean ranked repository row."""
    desc_text = truncate_text(description or "No description provided.", 56)
    lang_label = language or "N/A"
    rank_label = f"{rank:02d}"

    tag_markup = ""
    if right_tag:
        tag_markup, _ = draw_pill(
            x + width - 255,
            y + (height - 20) // 2,
            right_tag,
            border_color=COLORS["border"],
            text_color=COLORS["text_muted"],
        )

    return (
        f'  <g>\n'
        f'    <rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" '
        f'fill="{COLORS["surface"]}" stroke="{COLORS["border_subtle"]}" stroke-width="1"/>\n'
        f'    <text x="{x + 14}" y="{y + 21}" font-family="{FONT_MONO}" font-size="11" '
        f'font-weight="600" fill="{COLORS["text_muted"]}">{rank_label}</text>\n'
        f'    <text x="{x + 42}" y="{y + 21}" font-family="{FONT_SANS}" font-size="13" '
        f'font-weight="600" fill="{COLORS["text_primary"]}">{escape_xml(truncate_text(name, 26))}</text>\n'
        f'    <text x="{x + 235}" y="{y + 21}" font-family="{FONT_SANS}" font-size="11.5" '
        f'fill="{COLORS["text_secondary"]}">{escape_xml(desc_text)}</text>\n'
        f"    {tag_markup}\n"
        f'    <circle cx="{x + width - 175}" cy="{y + 17}" r="4" fill="{lang_color}"/>\n'
        f'    <text x="{x + width - 165}" y="{y + 21}" font-family="{FONT_SANS}" font-size="11.5" '
        f'fill="{COLORS["text_secondary"]}">{escape_xml(lang_label)}</text>\n'
        f'    <text x="{x + width - 66}" y="{y + 21}" text-anchor="end" font-family="{FONT_MONO}" '
        f'font-size="11.5" fill="{COLORS["text_primary"]}">★ {stars}</text>\n'
        f'    <text x="{x + width - 14}" y="{y + 21}" text-anchor="end" font-family="{FONT_MONO}" '
        f'font-size="11" fill="{COLORS["text_muted"]}">⑂ {forks}</text>\n'
        f"  </g>"
    )
