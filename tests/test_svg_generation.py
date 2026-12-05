"""Tests for SVG rendering, XML validation, and atomic failure preservation."""

from __future__ import annotations

from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from scripts.generate_dashboard import publish_svgs_atomic, render_all_svgs
from scripts.processing.aggregation import aggregate_metrics
from scripts.processing.classification import load_classifications
from scripts.processing.validation import ValidationError, validate_metrics, validate_svg
from tests.fixtures import make_repo, make_snapshot


def _sample_metrics():
    repos = [
        make_repo(
            "GlosaZero",
            description="Deterministic TISS/ANS medical billing auditor & XML appeal generator.",
            primary_language="Python",
            languages={"Python": 45000, "SQL": 5000},
            stars=2,
            forks=1,
            license_spdx="MIT",
            license_name="MIT License",
            contributors=["joaosens"],
            collaborators=None,
            collaborators_status="requires_authentication",
        ),
        make_repo(
            "OrcaExato",
            description="Deterministic CPQ engine for custom furniture with margin guard.",
            primary_language="TypeScript",
            languages={"TypeScript": 60000, "CSS": 4000},
            stars=1,
            forks=0,
            contributors=["joaosens", "contributor2"],
            collaborators=None,
            collaborators_status="requires_authentication",
        ),
        make_repo(
            "LinkedinDriven",
            description=None,
            primary_language="Python",
            languages={"Python": 1200},
            license_spdx="MIT",
            license_name="MIT License",
            contributors=["joaosens"],
            collaborators=None,
            collaborators_status="requires_authentication",
        ),
    ]
    domain_order, overrides = load_classifications(Path("data/classifications.json"))
    return aggregate_metrics(make_snapshot(repos), domain_order=domain_order, classification_overrides=overrides)


def test_all_svgs_render_valid_xml_without_external_dependencies() -> None:
    metrics = _sample_metrics()
    validate_metrics(metrics)
    svgs = render_all_svgs(metrics)

    assert set(svgs.keys()) == {
        "overview.svg",
        "languages.svg",
        "collaboration.svg",
        "licenses.svg",
        "domains.svg",
        "featured-projects.svg",
        "freshness.svg",
    }

    for filename, content in svgs.items():
        validate_svg(content, filename)
        root = ET.fromstring(content)
        assert root.tag.endswith("svg")
        assert root.attrib["width"] == "880"


def test_validate_svg_rejects_script_and_external_urls() -> None:
    bad_script = '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100"><script>alert(1)</script></svg>'
    with pytest.raises(ValidationError):
        validate_svg(bad_script, "bad.svg")

    bad_url = '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100"><image href="https://example.com/x.png"/></svg>'
    with pytest.raises(ValidationError):
        validate_svg(bad_url, "bad_url.svg")


def test_atomic_publish_preserves_existing_assets_on_validation_failure(tmp_path: Path) -> None:
    output_dir = tmp_path / "assets" / "dashboard"
    output_dir.mkdir(parents=True)
    existing = output_dir / "overview.svg"
    existing_content = '<svg xmlns="http://www.w3.org/2000/svg" width="880" height="100" viewBox="0 0 880 100"></svg>'
    existing.write_text(existing_content, encoding="utf-8")

    metrics = _sample_metrics()
    svgs = render_all_svgs(metrics)
    svgs["freshness.svg"] = "<svg>broken"  # Inject invalid XML in last SVG

    with pytest.raises(ValidationError):
        publish_svgs_atomic(svgs, output_dir)

    # Original file must remain intact.
    assert existing.read_text(encoding="utf-8") == existing_content
