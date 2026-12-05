"""Shared offline test fixtures for JOAOSENS dashboard tests."""

from __future__ import annotations

from scripts.processing.models import (
    CollectionSnapshot,
    InclusionPolicy,
    RepositoryRecord,
    UserProfile,
)


def make_profile(login: str = "joaosens") -> UserProfile:
    return UserProfile(
        login=login,
        name="João Eduardo Sens",
        bio="Building scalable systems and AI architectures.",
        company="SensLabs",
        location="Curitiba Paraná",
        blog="senslabs.com.br",
        public_repos=5,
        followers=19,
        following=13,
        html_url=f"https://github.com/{login}",
    )


def make_repo(
    name: str,
    *,
    owner: str = "joaosens",
    description: str | None = "Sample engineering project",
    primary_language: str | None = "Python",
    languages: dict[str, int] | None = None,
    stars: int = 0,
    forks: int = 0,
    license_spdx: str | None = None,
    license_name: str | None = None,
    fork: bool = False,
    archived: bool = False,
    topics: list[str] | None = None,
    contributors: list[str] | None = None,
    contributors_status: str | None = None,
    collaborators: list[str] | None = None,
    collaborators_status: str | None = None,
) -> RepositoryRecord:
    return RepositoryRecord(
        name=name,
        full_name=f"{owner}/{name}",
        owner_login=owner,
        description=description,
        primary_language=primary_language,
        languages=languages if languages is not None else {"Python": 1000},
        stars=stars,
        forks=forks,
        open_issues=0,
        license_spdx=license_spdx,
        license_name=license_name,
        visibility="public",
        fork=fork,
        archived=archived,
        created_at="2025-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        pushed_at="2026-01-01T00:00:00Z",
        topics=topics or [],
        default_branch="main",
        html_url=f"https://github.com/{owner}/{name}",
        contributors=contributors,
        contributors_status=contributors_status,
        collaborators=collaborators,
        collaborators_status=collaborators_status,
    )


def make_snapshot(repos: list[RepositoryRecord], owner: str = "joaosens") -> CollectionSnapshot:
    return CollectionSnapshot(
        schema_version="1.0",
        collected_at_utc="2026-12-04T20:00:00Z",
        owner=owner,
        data_source="GitHub REST API",
        authenticated=False,
        user_profile=make_profile(owner),
        inclusion_policy=InclusionPolicy(),
        repositories=repos,
    )
