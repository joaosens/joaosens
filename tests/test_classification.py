"""Tests for evidence-based repository domain classification."""

from __future__ import annotations

from pathlib import Path

from scripts.processing.classification import classify_repository, load_classifications
from tests.fixtures import make_repo


def test_curated_override_applies_with_evidence() -> None:
    _, overrides = load_classifications(Path("data/classifications.json"))
    repo = make_repo("GlosaZero", description="Medical billing auditor")
    domain, evidence = classify_repository(repo, overrides)

    assert domain == "Backend & APIs"
    assert evidence is not None


def test_missing_metadata_does_not_fabricate_domain() -> None:
    _, overrides = load_classifications(Path("data/classifications.json"))
    repo = make_repo("LinkedinDriven", description=None, topics=[])
    domain, evidence = classify_repository(repo, overrides)

    assert domain is None
    assert evidence is None


def test_keyword_fallback_requires_word_boundary() -> None:
    repo = make_repo(
        "AirflowWarehouse",
        description="Automated ELT data pipeline with Apache Airflow",
    )
    domain, evidence = classify_repository(repo, {})

    assert domain == "Data Engineering"
    assert evidence is not None
