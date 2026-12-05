"""Deterministic metric aggregation from normalized repository snapshots."""

from __future__ import annotations

from collections import Counter, defaultdict

from scripts.processing.classification import DEFAULT_DOMAINS, classify_repository
from scripts.processing.models import (
    CollectionSnapshot,
    DashboardMetrics,
    DomainStat,
    FeaturedProject,
    LanguageStat,
    LicenseStat,
    RepoSummary,
    RepositoryRecord,
)

FEATURED_PRIORITY: list[str] = [
    "GlosaZero",
    "OrcaExato",
    "DocCerto",
    "RecuperaSimples",
    "AthleticSystem",
    "ContentAITech",
    "DataforgeEndToEnd",
]


def _aggregate_languages(
    eligible: list[RepositoryRecord], max_display: int = 6
) -> tuple[int, list[LanguageStat], list[LanguageStat]]:
    byte_totals: Counter[str] = Counter()
    repo_counts: Counter[str] = Counter()

    for repo in eligible:
        for lang, byte_count in repo.languages.items():
            if byte_count > 0:
                byte_totals[lang] += byte_count
                repo_counts[lang] += 1

    total_bytes = sum(byte_totals.values())
    if total_bytes == 0:
        return 0, [], []

    ordered = sorted(byte_totals.items(), key=lambda item: (-item[1], item[0].lower(), item[0]))
    full_stats = [
        LanguageStat(
            name=lang,
            bytes_count=byte_count,
            percentage=(byte_count / total_bytes) * 100.0,
            repo_count=repo_counts[lang],
        )
        for lang, byte_count in ordered
    ]

    if len(full_stats) <= max_display:
        display_stats = list(full_stats)
    else:
        head = list(full_stats[:max_display])
        tail = full_stats[max_display:]
        other_bytes = sum(item.bytes_count for item in tail)
        other_pct = (other_bytes / total_bytes) * 100.0
        other_repos = sum(1 for r in eligible if any(lang in r.languages for lang in [t.name for t in tail]))
        head.append(
            LanguageStat(
                name="Other",
                bytes_count=other_bytes,
                percentage=other_pct,
                repo_count=other_repos,
            )
        )
        display_stats = head

    return total_bytes, full_stats, display_stats


def _aggregate_collaboration(
    eligible: list[RepositoryRecord], owner: str
) -> tuple[int | None, int, str | None, int | None, int, str | None, int | None]:
    owner_lower = owner.lower()

    contributor_set: set[str] = set()
    contrib_accessible = 0
    contrib_reasons: list[str] = []

    collaborator_set: set[str] = set()
    collab_accessible = 0
    collab_reasons: list[str] = []

    collaborative_repos_count = 0
    any_collab_signal_accessible = False

    for repo in eligible:
        is_collaborative = False

        if repo.contributors is not None:
            contrib_accessible += 1
            any_collab_signal_accessible = True
            for login in repo.contributors:
                contributor_set.add(login.lower())
            if len({c.lower() for c in repo.contributors}) > 1:
                is_collaborative = True
        elif repo.contributors_status:
            contrib_reasons.append(repo.contributors_status)

        if repo.collaborators is not None:
            collab_accessible += 1
            any_collab_signal_accessible = True
            for login in repo.collaborators:
                collaborator_set.add(login.lower())
            external = [c for c in repo.collaborators if c.lower() != owner_lower]
            if len(external) > 0:
                is_collaborative = True
        elif repo.collaborators_status:
            collab_reasons.append(repo.collaborators_status)

        if is_collaborative:
            collaborative_repos_count += 1

    unique_contributors = len(contributor_set) if contrib_accessible > 0 else None
    contributors_reason = None if unique_contributors is not None else (contrib_reasons[0] if contrib_reasons else "unavailable")

    unique_collaborators = len(collaborator_set) if collab_accessible > 0 else None
    collaborators_reason = None if unique_collaborators is not None else (collab_reasons[0] if collab_reasons else "unavailable")

    collaborative_repositories = collaborative_repos_count if any_collab_signal_accessible else None

    return (
        unique_contributors,
        contrib_accessible,
        contributors_reason,
        unique_collaborators,
        collab_accessible,
        collaborators_reason,
        collaborative_repositories,
    )


def _aggregate_licenses(
    eligible: list[RepositoryRecord],
) -> tuple[int, int, float, list[LicenseStat]]:
    eligible_count = len(eligible)
    if eligible_count == 0:
        return 0, 0, 0.0, []

    licensed_count = 0
    spdx_counts: Counter[str] = Counter()
    spdx_names: dict[str, str] = {}

    for repo in eligible:
        if repo.license_spdx:
            licensed_count += 1
            spdx_counts[repo.license_spdx] += 1
            if repo.license_spdx not in spdx_names:
                spdx_names[repo.license_spdx] = repo.license_name or repo.license_spdx

    unlicensed_count = eligible_count - licensed_count
    coverage_pct = (licensed_count / eligible_count) * 100.0

    ordered_spdx = sorted(spdx_counts.items(), key=lambda item: (-item[1], item[0]))
    distribution = [
        LicenseStat(
            spdx_id=spdx_id,
            name=spdx_names[spdx_id],
            count=count,
            percentage=(count / eligible_count) * 100.0,
        )
        for spdx_id, count in ordered_spdx
    ]
    return licensed_count, unlicensed_count, coverage_pct, distribution


def _aggregate_domains(
    eligible: list[RepositoryRecord],
    domain_order: list[str],
    overrides: dict[str, dict[str, str]],
    strict_domains: bool = False,
    featured_priority: list[str] | None = None,
) -> tuple[list[DomainStat], int, dict[str, str | None]]:
    eligible_count = len(eligible)
    domain_repos: dict[str, list[RepositoryRecord]] = defaultdict(list)
    repo_domain_map: dict[str, str | None] = {}
    unclassified = 0

    canonical_by_lower = {d.lower(): d for d in domain_order}
    featured_rank = {name.lower(): idx for idx, name in enumerate(featured_priority or FEATURED_PRIORITY)}

    for repo in eligible:
        domain, _ = classify_repository(repo, overrides)
        if domain is not None and domain.lower() in canonical_by_lower:
            domain = canonical_by_lower[domain.lower()]
        elif strict_domains and domain is not None:
            domain = None

        repo_domain_map[repo.name] = domain
        if domain is None:
            unclassified += 1
        else:
            domain_repos[domain].append(repo)

    all_domains = list(domain_order)
    if not strict_domains:
        for extra in sorted(domain_repos.keys()):
            if extra not in all_domains:
                all_domains.append(extra)

    index_map = {name: idx for idx, name in enumerate(all_domains)}
    stats: list[DomainStat] = []
    for domain in all_domains:
        repos_in_domain = sorted(
            domain_repos.get(domain, []),
            key=lambda r: (
                0 if r.name.lower() in featured_rank else 1,
                featured_rank.get(r.name.lower(), 9999),
                -r.stars,
                -r.forks,
                r.name.lower(),
            ),
        )
        count = len(repos_in_domain)
        pct = (count / eligible_count * 100.0) if eligible_count > 0 else 0.0
        stats.append(
            DomainStat(
                domain=domain,
                count=count,
                percentage=pct,
                repositories=[r.name for r in repos_in_domain],
            )
        )

    stats.sort(key=lambda d: (-d.count, index_map.get(d.domain, 999)))
    return stats, unclassified, repo_domain_map


def _build_featured_projects(
    eligible: list[RepositoryRecord],
    repo_domain_map: dict[str, str | None],
    priority_names: list[str] | None = None,
) -> list[FeaturedProject]:
    priority = priority_names if priority_names is not None else FEATURED_PRIORITY
    by_name_lower = {repo.name.lower(): repo for repo in eligible}
    featured: list[FeaturedProject] = []

    for target in priority:
        repo = by_name_lower.get(target.lower())
        if repo is None:
            continue
        desc = (repo.description or "").strip() or "No repository description provided on GitHub."
        featured.append(
            FeaturedProject(
                name=repo.name,
                description=desc,
                primary_language=repo.primary_language,
                domain=repo_domain_map.get(repo.name),
                stars=repo.stars,
                forks=repo.forks,
                archived=repo.archived,
                html_url=repo.html_url,
            )
        )
    return featured


def aggregate_metrics(
    snapshot: CollectionSnapshot,
    domain_order: list[str] | None = None,
    classification_overrides: dict[str, dict[str, str]] | None = None,
    featured_priority: list[str] | None = None,
    strict_domains: bool = False,
) -> DashboardMetrics:
    """Aggregate normalized repository snapshot into deterministic DashboardMetrics."""
    owner_lower = snapshot.owner.lower()
    owned_repos = [
        repo for repo in snapshot.repositories if not repo.owner_login or repo.owner_login.lower() == owner_lower
    ]

    eligible = [repo for repo in owned_repos if not repo.fork]
    excluded_forks = len(owned_repos) - len(eligible)
    archived_count = sum(1 for repo in eligible if repo.archived)

    total_stars = sum(repo.stars for repo in eligible)
    total_forks = sum(repo.forks for repo in eligible)
    total_open_issues = sum(repo.open_issues for repo in eligible)

    total_lang_bytes, languages_full, languages_display = _aggregate_languages(eligible)

    (
        unique_contributors,
        contrib_accessible,
        contrib_reason,
        unique_collaborators,
        collab_accessible,
        collab_reason,
        collaborative_repositories,
    ) = _aggregate_collaboration(eligible, snapshot.owner)

    licensed_count, unlicensed_count, license_coverage_pct, license_distribution = _aggregate_licenses(eligible)

    domains, unclassified_count, repo_domain_map = _aggregate_domains(
        eligible,
        domain_order if domain_order is not None else DEFAULT_DOMAINS,
        classification_overrides or {},
        strict_domains=strict_domains,
        featured_priority=featured_priority,
    )

    ranked = sorted(
        eligible,
        key=lambda r: (-r.stars, -r.forks, r.name.lower()),
    )
    top_starred = [
        RepoSummary(
            name=repo.name,
            full_name=repo.full_name,
            description=repo.description,
            primary_language=repo.primary_language,
            stars=repo.stars,
            forks=repo.forks,
            license_spdx=repo.license_spdx,
            archived=repo.archived,
            html_url=repo.html_url,
        )
        for repo in ranked[:6]
    ]

    featured = _build_featured_projects(eligible, repo_domain_map, priority_names=featured_priority)

    return DashboardMetrics(
        owner=snapshot.owner,
        collected_at_utc=snapshot.collected_at_utc,
        data_source=snapshot.data_source,
        user_profile=snapshot.user_profile,
        inclusion_policy=snapshot.inclusion_policy,
        total_owned_repositories=len(owned_repos),
        excluded_fork_repositories=excluded_forks,
        eligible_repositories=len(eligible),
        archived_repositories=archived_count,
        total_stars=total_stars,
        total_forks=total_forks,
        total_open_issues=total_open_issues,
        unique_contributors=unique_contributors,
        contributors_accessible_repos=contrib_accessible,
        contributors_unavailable_reason=contrib_reason,
        unique_collaborators=unique_collaborators,
        collaborators_accessible_repos=collab_accessible,
        collaborators_unavailable_reason=collab_reason,
        collaborative_repositories=collaborative_repositories,
        total_language_bytes=total_lang_bytes,
        total_languages_detected=len(languages_full),
        languages_full=languages_full,
        languages_display=languages_display,
        licensed_repositories=licensed_count,
        unlicensed_repositories=unlicensed_count,
        license_coverage_pct=license_coverage_pct,
        license_distribution=license_distribution,
        domains=domains,
        unclassified_repositories=unclassified_count,
        top_starred_repositories=top_starred,
        featured_projects=featured,
    )
