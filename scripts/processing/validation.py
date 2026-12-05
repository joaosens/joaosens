"""Schema, metric, and SVG output validation guards."""

from __future__ import annotations

from datetime import datetime
import re
import xml.etree.ElementTree as ET

from scripts.processing.models import CollectionSnapshot, DashboardMetrics


class ValidationError(ValueError):
    """Raised when snapshot, metrics, or generated SVG fails validation."""


_FORBIDDEN_SVG_PATTERNS = (
    re.compile(r"<script\b", re.IGNORECASE),
    re.compile(r"<foreignObject\b", re.IGNORECASE),
    re.compile(r"@import\b", re.IGNORECASE),
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"javascript:", re.IGNORECASE),
)


def validate_snapshot(snapshot: CollectionSnapshot) -> None:
    """Validate structural integrity of a collected repository snapshot."""
    if not snapshot.owner or not snapshot.owner.strip():
        raise ValidationError("Snapshot owner must be non-empty.")

    try:
        ts = snapshot.collected_at_utc.replace("Z", "+00:00")
        datetime.fromisoformat(ts)
    except ValueError as exc:
        raise ValidationError(f"Invalid UTC timestamp in snapshot: {snapshot.collected_at_utc}") from exc

    if not snapshot.repositories:
        raise ValidationError("Snapshot contains zero repositories.")

    for repo in snapshot.repositories:
        if not repo.name or not repo.full_name:
            raise ValidationError("Repository record missing name or full_name.")
        if repo.stars < 0 or repo.forks < 0 or repo.open_issues < 0:
            raise ValidationError(f"Negative counter on repository {repo.full_name}.")
        for lang, byte_count in repo.languages.items():
            if byte_count < 0:
                raise ValidationError(f"Negative byte count for {lang} in {repo.full_name}.")


def validate_metrics(metrics: DashboardMetrics) -> None:
    """Validate mathematical invariants of aggregated dashboard metrics."""
    if metrics.total_owned_repositories < 0 or metrics.eligible_repositories < 0:
        raise ValidationError("Repository inventory counts cannot be negative.")

    if metrics.eligible_repositories + metrics.excluded_fork_repositories != metrics.total_owned_repositories:
        raise ValidationError(
            "Inventory mismatch: eligible + excluded_forks != total_owned_repositories."
        )

    if metrics.total_stars < 0 or metrics.total_forks < 0:
        raise ValidationError("Total stars and forks cannot be negative.")

    if metrics.licensed_repositories + metrics.unlicensed_repositories != metrics.eligible_repositories:
        raise ValidationError(
            "License invariant failed: licensed + unlicensed != eligible_repositories."
        )

    if not (0.0 <= metrics.license_coverage_pct <= 100.0):
        raise ValidationError(
            f"License coverage percentage out of bounds: {metrics.license_coverage_pct}"
        )

    if metrics.total_language_bytes > 0:
        full_sum = sum(stat.percentage for stat in metrics.languages_full)
        if abs(full_sum - 100.0) > 0.5:
            raise ValidationError(f"Full language percentages sum to {full_sum:.2f}%, expected ~100%.")
        display_sum = sum(stat.percentage for stat in metrics.languages_display)
        if abs(display_sum - 100.0) > 0.5:
            raise ValidationError(f"Display language percentages sum to {display_sum:.2f}%, expected ~100%.")


def validate_svg(svg_content: str, name: str = "dashboard.svg") -> None:
    """Validate SVG XML, viewBox, dimensions, and absence of external/unsafe constructs."""
    if not svg_content or not svg_content.strip():
        raise ValidationError(f"SVG {name} is empty.")

    sanitized_for_url_check = svg_content.replace("http://www.w3.org/2000/svg", "")
    for pattern in _FORBIDDEN_SVG_PATTERNS:
        if pattern.search(sanitized_for_url_check):
            raise ValidationError(f"SVG {name} contains forbidden pattern: {pattern.pattern}")

    try:
        root = ET.fromstring(svg_content)
    except ET.ParseError as exc:
        raise ValidationError(f"SVG {name} is invalid XML: {exc}") from exc

    tag = root.tag.split("}")[-1]
    if tag != "svg":
        raise ValidationError(f"SVG {name} root tag is <{tag}>, expected <svg>.")

    width_raw = root.attrib.get("width")
    height_raw = root.attrib.get("height")
    view_box = root.attrib.get("viewBox")

    if not width_raw or not height_raw or not view_box:
        raise ValidationError(f"SVG {name} missing width, height, or viewBox attribute.")

    try:
        width = int(float(width_raw))
        height = int(float(height_raw))
    except ValueError as exc:
        raise ValidationError(f"SVG {name} has non-numeric dimensions: {width_raw}x{height_raw}") from exc

    if width <= 0 or height <= 0:
        raise ValidationError(f"SVG {name} dimensions must be positive: {width}x{height}")

    expected_vb = f"0 0 {width} {height}"
    if view_box != expected_vb:
        raise ValidationError(f"SVG {name} viewBox '{view_box}' does not match '{expected_vb}'.")
