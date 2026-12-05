"""Tests for repository inclusion policy, collaboration separation, and deterministic aggregation."""

from __future__ import annotations

from scripts.processing.aggregation import aggregate_metrics
from tests.fixtures import make_repo, make_snapshot


def test_fork_exclusion_and_archived_preservation() -> None:
    repos = [
        make_repo("GlosaZero", stars=3, forks=1, archived=False, contributors=["joaosens"]),
        make_repo("OldTool", stars=2, forks=0, archived=True, contributors=["joaosens"]),
        make_repo("ForkedLib", stars=99, forks=50, fork=True, languages={"Rust": 99999}),
        make_repo("ThirdPartyRepo", owner="someone_else", stars=500),
    ]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert metrics.total_owned_repositories == 3
    assert metrics.excluded_fork_repositories == 1
    assert metrics.eligible_repositories == 2
    assert metrics.archived_repositories == 1
    assert metrics.total_stars == 5
    assert metrics.total_forks == 1
    assert "Rust" not in {lang.name for lang in metrics.languages_full}


def test_contributors_and_collaborators_separation_and_unavailable_none() -> None:
    repos = [
        make_repo(
            "RepoA",
            contributors=["joaosens", "alice"],
            collaborators=None,
            collaborators_status="requires_authentication",
        ),
        make_repo(
            "RepoB",
            contributors=["joaosens", "bob", "Alice"],  # case-insensitive dedupe
            collaborators=None,
            collaborators_status="requires_authentication",
        ),
    ]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert metrics.unique_contributors == 3  # joaosens, alice, bob
    assert metrics.contributors_accessible_repos == 2
    assert metrics.unique_collaborators is None
    assert metrics.collaborators_unavailable_reason == "requires_authentication"
    assert metrics.collaborative_repositories == 2


def test_inaccessible_contributors_remains_none_not_zero() -> None:
    repos = [
        make_repo(
            "RepoLocked",
            contributors=None,
            contributors_status="http_403",
            collaborators=None,
            collaborators_status="http_403",
        )
    ]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert metrics.unique_contributors is None
    assert metrics.contributors_unavailable_reason == "http_403"
    assert metrics.unique_collaborators is None
    assert metrics.collaborators_unavailable_reason == "http_403"
    assert metrics.collaborative_repositories is None


def test_featured_projects_preserve_requested_priority() -> None:
    repos = [
        make_repo("DataforgeEndToEnd", stars=1),
        make_repo("GlosaZero", stars=0),
        make_repo("ContentAITech", stars=1),
        make_repo("OrcaExato", stars=0),
    ]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert [p.name for p in metrics.featured_projects] == [
        "GlosaZero",
        "OrcaExato",
        "ContentAITech",
        "DataforgeEndToEnd",
    ]
