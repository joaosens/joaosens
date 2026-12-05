"""Tests for byte-weighted language distribution aggregation."""

from __future__ import annotations

import pytest

from scripts.processing.aggregation import aggregate_metrics
from tests.fixtures import make_repo, make_snapshot


def test_language_distribution_uses_bytes_not_repo_count() -> None:
    # 2 tiny Python repos (100 bytes each) vs 1 large TypeScript repo (1800 bytes)
    repos = [
        make_repo("PySmall1", primary_language="Python", languages={"Python": 100}),
        make_repo("PySmall2", primary_language="Python", languages={"Python": 100}),
        make_repo("TsLarge", primary_language="TypeScript", languages={"TypeScript": 1800}),
    ]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert metrics.total_language_bytes == 2000
    assert metrics.languages_full[0].name == "TypeScript"
    assert metrics.languages_full[0].percentage == pytest.approx(90.0)
    assert metrics.languages_full[1].name == "Python"
    assert metrics.languages_full[1].percentage == pytest.approx(10.0)
    assert sum(lang.percentage for lang in metrics.languages_full) == pytest.approx(100.0)


def test_language_top_n_grouping_into_other() -> None:
    langs = {
        "Python": 1000,
        "TypeScript": 800,
        "JavaScript": 600,
        "HTML": 400,
        "CSS": 300,
        "Shell": 200,
        "Dockerfile": 100,
        "Makefile": 50,
    }
    repos = [make_repo("Polyglot", languages=langs)]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert metrics.total_languages_detected == 8
    assert len(metrics.languages_display) == 7  # top 6 + Other
    assert metrics.languages_display[-1].name == "Other"
    assert metrics.languages_display[-1].bytes_count == 150
    assert sum(lang.percentage for lang in metrics.languages_display) == pytest.approx(100.0)


def test_empty_languages_does_not_crash() -> None:
    repos = [make_repo("EmptyDocs", primary_language=None, languages={})]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert metrics.total_language_bytes == 0
    assert metrics.total_languages_detected == 0
    assert metrics.languages_full == []
    assert metrics.languages_display == []
