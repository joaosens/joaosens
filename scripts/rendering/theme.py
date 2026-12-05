"""Visual design tokens and formatting helpers for JOAOSENS SVG dashboards."""

from __future__ import annotations

from datetime import datetime, timezone

CANVAS_WIDTH = 880
PADDING_X = 24
CONTENT_WIDTH = CANVAS_WIDTH - (PADDING_X * 2)

COLORS = {
    "bg": "#09090B",
    "surface": "#111114",
    "surface_elevated": "#18181B",
    "border": "#27272A",
    "border_subtle": "#1E1E22",
    "hairline": "#1E1E22",
    "grid": "#141418",
    "text_primary": "#FAFAFA",
    "text_secondary": "#A1A1AA",
    "text_muted": "#71717A",
    "accent": "#8B5CF6",
    "accent_strong": "#7C3AED",
    "accent_soft": "#A78BFA",
    "accent_surface": "#161124",
    "accent_border": "#3B276B",
    "track": "#1F1F24",
    "success": "#10B981",
    "warning": "#D97706",
    "muted_dot": "#52525B",
}

LANGUAGE_COLORS: dict[str, str] = {
    "Python": "#8B5CF6",
    "TypeScript": "#3B82F6",
    "JavaScript": "#D97706",
    "HTML": "#EA580C",
    "CSS": "#0891B2",
    "Luau": "#6366F1",
    "Shell": "#10B981",
    "PLpgSQL": "#EC4899",
    "SQL": "#EC4899",
    "Dockerfile": "#38BDF8",
    "Makefile": "#64748B",
    "Batchfile": "#64748B",
    "PowerShell": "#38BDF8",
    "Other": "#52525B",
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"


def get_language_color(language: str | None) -> str:
    """Return a restrained, deterministic color token for a language name."""
    if not language:
        return COLORS["muted_dot"]
    return LANGUAGE_COLORS.get(language, "#71717A")


def format_number(value: int | float) -> str:
    """Format an integer with comma separators."""
    return f"{int(value):,}"


def format_bytes(byte_count: int) -> str:
    """Format byte totals into human-readable units."""
    if byte_count < 1024:
        return f"{byte_count} B"
    if byte_count < 1024 * 1024:
        return f"{byte_count / 1024:.1f} KB"
    if byte_count < 1024 * 1024 * 1024:
        return f"{byte_count / (1024 * 1024):.2f} MB"
    return f"{byte_count / (1024 * 1024 * 1024):.2f} GB"


def format_percentage(pct: float) -> str:
    """Format percentage concisely while preserving small non-zero values."""
    if 0.0 < pct < 0.1:
        return "<0.1%"
    return f"{pct:.1f}%"


def format_utc_timestamp(iso_str: str) -> str:
    """Format an ISO timestamp into a concise UTC label."""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        dt_utc = dt.astimezone(timezone.utc)
        return dt_utc.strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return iso_str
