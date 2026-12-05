"""Normalized data models and metric schemas for the JOAOSENS dashboard."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class UserProfile:
    """GitHub user profile metadata."""

    login: str
    name: str | None
    bio: str | None
    company: str | None
    location: str | None
    blog: str | None
    public_repos: int
    followers: int
    following: int
    html_url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UserProfile":
        return cls(
            login=str(data["login"]),
            name=data.get("name"),
            bio=data.get("bio"),
            company=data.get("company"),
            location=data.get("location"),
            blog=data.get("blog"),
            public_repos=int(data.get("public_repos", 0)),
            followers=int(data.get("followers", 0)),
            following=int(data.get("following", 0)),
            html_url=str(data.get("html_url", "")),
        )


@dataclass(slots=True)
class RepositoryRecord:
    """Normalized record for a single GitHub repository."""

    name: str
    full_name: str
    owner_login: str
    description: str | None
    primary_language: str | None
    languages: dict[str, int]
    stars: int
    forks: int
    open_issues: int
    license_spdx: str | None
    license_name: str | None
    visibility: str
    fork: bool
    archived: bool
    created_at: str
    updated_at: str
    pushed_at: str | None
    topics: list[str]
    default_branch: str
    html_url: str
    contributors: list[str] | None = None
    contributors_status: str | None = None
    collaborators: list[str] | None = None
    collaborators_status: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RepositoryRecord":
        raw_langs = data.get("languages") or {}
        languages = {str(k): int(v) for k, v in raw_langs.items()}
        raw_contrib = data.get("contributors")
        raw_collab = data.get("collaborators")
        return cls(
            name=str(data["name"]),
            full_name=str(data["full_name"]),
            owner_login=str(data.get("owner_login", "")),
            description=data.get("description"),
            primary_language=data.get("primary_language"),
            languages=languages,
            stars=int(data.get("stars", 0)),
            forks=int(data.get("forks", 0)),
            open_issues=int(data.get("open_issues", 0)),
            license_spdx=data.get("license_spdx"),
            license_name=data.get("license_name"),
            visibility=str(data.get("visibility", "public")),
            fork=bool(data.get("fork", False)),
            archived=bool(data.get("archived", False)),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
            pushed_at=data.get("pushed_at"),
            topics=[str(t) for t in (data.get("topics") or [])],
            default_branch=str(data.get("default_branch", "main")),
            html_url=str(data.get("html_url", "")),
            contributors=[str(c) for c in raw_contrib] if raw_contrib is not None else None,
            contributors_status=data.get("contributors_status"),
            collaborators=[str(c) for c in raw_collab] if raw_collab is not None else None,
            collaborators_status=data.get("collaborators_status"),
        )


@dataclass(slots=True)
class InclusionPolicy:
    """Explicit repository inclusion rules documented in snapshot & metrics."""

    include_owned_only: bool = True
    exclude_forks_from_metrics: bool = True
    preserve_archived_in_inventory: bool = True
    exclude_external_contributions: bool = True
    description: str = (
        "Includes repositories owned by the target account. Excludes forks from "
        "original-project metrics. Preserves archived repositories in inventory and "
        "identifies them separately. Excludes third-party repositories."
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "InclusionPolicy":
        if not data:
            return cls()
        return cls(
            include_owned_only=bool(data.get("include_owned_only", True)),
            exclude_forks_from_metrics=bool(data.get("exclude_forks_from_metrics", True)),
            preserve_archived_in_inventory=bool(data.get("preserve_archived_in_inventory", True)),
            exclude_external_contributions=bool(data.get("exclude_external_contributions", True)),
            description=str(data.get("description", cls.description)),
        )


@dataclass(slots=True)
class CollectionSnapshot:
    """Complete raw-normalized snapshot of a collection run."""

    schema_version: str
    collected_at_utc: str
    owner: str
    data_source: str
    authenticated: bool
    user_profile: UserProfile
    inclusion_policy: InclusionPolicy
    repositories: list[RepositoryRecord]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "collected_at_utc": self.collected_at_utc,
            "owner": self.owner,
            "data_source": self.data_source,
            "authenticated": self.authenticated,
            "user_profile": self.user_profile.to_dict(),
            "inclusion_policy": self.inclusion_policy.to_dict(),
            "repositories": [repo.to_dict() for repo in self.repositories],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CollectionSnapshot":
        return cls(
            schema_version=str(data.get("schema_version", "1.0")),
            collected_at_utc=str(data["collected_at_utc"]),
            owner=str(data["owner"]),
            data_source=str(data.get("data_source", "GitHub REST API")),
            authenticated=bool(data.get("authenticated", False)),
            user_profile=UserProfile.from_dict(data["user_profile"]),
            inclusion_policy=InclusionPolicy.from_dict(data.get("inclusion_policy")),
            repositories=[RepositoryRecord.from_dict(r) for r in data.get("repositories", [])],
        )


@dataclass(slots=True)
class LanguageStat:
    """Aggregated language distribution record (byte-weighted)."""

    name: str
    bytes_count: int
    percentage: float
    repo_count: int = 0


@dataclass(slots=True)
class LicenseStat:
    """License SPDX distribution record."""

    spdx_id: str
    name: str
    count: int
    percentage: float


@dataclass(slots=True)
class DomainStat:
    """Engineering domain classification summary."""

    domain: str
    count: int
    percentage: float
    repositories: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RepoSummary:
    """Compact repository summary for rankings."""

    name: str
    full_name: str
    description: str | None
    primary_language: str | None
    stars: int
    forks: int
    license_spdx: str | None
    archived: bool
    html_url: str


@dataclass(slots=True)
class FeaturedProject:
    """Featured project entry for portfolio showcase."""

    name: str
    description: str
    primary_language: str | None
    domain: str | None
    stars: int
    forks: int
    archived: bool
    html_url: str


@dataclass(slots=True)
class DashboardMetrics:
    """Aggregated deterministic metrics consumed by SVG renderers."""

    owner: str
    collected_at_utc: str
    data_source: str
    user_profile: UserProfile
    inclusion_policy: InclusionPolicy

    # Inventory counts
    total_owned_repositories: int
    excluded_fork_repositories: int
    eligible_repositories: int
    archived_repositories: int

    # Global counters (eligible repositories only)
    total_stars: int
    total_forks: int
    total_open_issues: int

    # Collaboration & contributor metrics (kept strictly separate; None = unavailable)
    unique_contributors: int | None
    contributors_accessible_repos: int
    contributors_unavailable_reason: str | None
    unique_collaborators: int | None
    collaborators_accessible_repos: int
    collaborators_unavailable_reason: str | None
    collaborative_repositories: int | None

    # Language metrics (byte-weighted)
    total_language_bytes: int
    total_languages_detected: int
    languages_full: list[LanguageStat]
    languages_display: list[LanguageStat]

    # License metrics
    licensed_repositories: int
    unlicensed_repositories: int
    license_coverage_pct: float
    license_distribution: list[LicenseStat]

    # Domains
    domains: list[DomainStat]
    unclassified_repositories: int

    # Rankings & Featured
    top_starred_repositories: list[RepoSummary]
    featured_projects: list[FeaturedProject]
