"""Orchestrator for collecting GitHub metrics and atomically rendering SVG assets."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import shutil
import sys
import tempfile

from scripts.collect.collaborators import collect_collaborators, collect_contributors
from scripts.collect.github_client import GitHubClient
from scripts.collect.languages import collect_languages
from scripts.collect.licenses import extract_license_info
from scripts.collect.repositories import collect_owned_repositories, collect_user_profile
from scripts.processing.aggregation import aggregate_metrics
from scripts.processing.classification import load_classifications
from scripts.processing.config import load_dashboard_config, merge_classification_config
from scripts.processing.models import (
    CollectionSnapshot,
    DashboardMetrics,
    InclusionPolicy,
    RepositoryRecord,
)
from scripts.processing.validation import validate_metrics, validate_snapshot, validate_svg
from scripts.rendering.domains import render_domains
from scripts.rendering.featured import render_featured_projects
from scripts.rendering.freshness import render_freshness
from scripts.rendering.languages import render_languages
from scripts.rendering.overview import render_overview

logger = logging.getLogger("joaosens.dashboard")


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)sZ | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )


def collect_snapshot(owner: str, client: GitHubClient) -> CollectionSnapshot:
    """Collect user profile, owned repositories, languages, contributors, and collaborators."""
    logger.info("Collecting GitHub profile and repositories for owner '%s'...", owner)
    user_profile = collect_user_profile(client, owner)
    raw_repos = collect_owned_repositories(client, owner)
    logger.info("Collected %d owned repositories from GitHub REST API.", len(raw_repos))

    records: list[RepositoryRecord] = []
    for raw in raw_repos:
        full_name = str(raw["full_name"])
        is_fork = bool(raw.get("fork", False))
        spdx_id, lic_name = extract_license_info(raw)

        if is_fork:
            # Forks are preserved in inventory but excluded from original-project metrics.
            languages: dict[str, int] = {}
            contributors = None
            contrib_status = "excluded_fork"
            collaborators = None
            collab_status = "excluded_fork"
        else:
            languages = collect_languages(client, full_name)
            contributors, contrib_status = collect_contributors(client, full_name)
            collaborators, collab_status = collect_collaborators(client, full_name)

        records.append(
            RepositoryRecord(
                name=str(raw["name"]),
                full_name=full_name,
                owner_login=str((raw.get("owner") or {}).get("login") or owner),
                description=raw.get("description"),
                primary_language=raw.get("language"),
                languages=languages,
                stars=int(raw.get("stargazers_count", 0)),
                forks=int(raw.get("forks_count", 0)),
                open_issues=int(raw.get("open_issues_count", 0)),
                license_spdx=spdx_id,
                license_name=lic_name,
                visibility=str(raw.get("visibility", "public")),
                fork=is_fork,
                archived=bool(raw.get("archived", False)),
                created_at=str(raw.get("created_at", "")),
                updated_at=str(raw.get("updated_at", "")),
                pushed_at=raw.get("pushed_at"),
                topics=[str(t) for t in (raw.get("topics") or [])],
                default_branch=str(raw.get("default_branch", "main")),
                html_url=str(raw.get("html_url", f"https://github.com/{full_name}")),
                contributors=contributors,
                contributors_status=contrib_status,
                collaborators=collaborators,
                collaborators_status=collab_status,
            )
        )

    collected_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    logger.info("Collection complete using %d HTTP requests.", client.request_count)
    return CollectionSnapshot(
        schema_version="1.0",
        collected_at_utc=collected_at,
        owner=owner,
        data_source="GitHub REST API",
        authenticated=client.has_token,
        user_profile=user_profile,
        inclusion_policy=InclusionPolicy(),
        repositories=records,
    )


def render_all_svgs(metrics: DashboardMetrics) -> dict[str, str]:
    """Render the active dashboard SVG panels in memory."""
    return {
        "overview.svg": render_overview(metrics),
        "languages.svg": render_languages(metrics),
        "domains.svg": render_domains(metrics),
        "featured-projects.svg": render_featured_projects(metrics),
        "freshness.svg": render_freshness(metrics),
    }


def write_snapshot_atomic(snapshot: CollectionSnapshot, snapshot_path: Path) -> None:
    """Atomically write snapshot JSON to disk."""
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(snapshot.to_dict(), indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=".snapshot_", suffix=".tmp", dir=str(snapshot_path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
        os.replace(tmp_name, snapshot_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def publish_svgs_atomic(svgs: dict[str, str], output_dir: Path) -> None:
    """Validate all SVGs in a staging temp directory and publish atomically."""
    for filename, content in svgs.items():
        validate_svg(content, filename)

    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".svg_stage_", dir=str(output_dir.parent)) as tmp_dir:
        tmp_path = Path(tmp_dir)
        for filename, content in svgs.items():
            staged_file = tmp_path / filename
            staged_file.write_text(content, encoding="utf-8", newline="\n")
            # Re-parse staged file from disk before replacing live assets.
            validate_svg(staged_file.read_text(encoding="utf-8"), filename)

        for filename in svgs:
            src = tmp_path / filename
            dst = output_dir / filename
            shutil.move(str(src), str(dst))


def run_pipeline(
    owner: str | None,
    output_dir: Path,
    snapshot_path: Path,
    classifications_path: Path,
    from_snapshot: bool = False,
    token: str | None = None,
    env_file: Path | None = Path(".env"),
) -> DashboardMetrics:
    """Execute end-to-end dashboard generation with validation and atomic publishing."""
    config = load_dashboard_config(env_file)
    resolved_owner = owner or config.owner

    if from_snapshot:
        logger.info("Loading repository snapshot from %s", snapshot_path)
        raw_snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        snapshot = CollectionSnapshot.from_dict(raw_snapshot)
    else:
        resolved_token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        client = GitHubClient(token=resolved_token)
        snapshot = collect_snapshot(resolved_owner, client)

    validate_snapshot(snapshot)

    base_domains, base_overrides = load_classifications(classifications_path)
    domain_order, overrides, strict_domains = merge_classification_config(
        base_domains, base_overrides, config
    )
    metrics = aggregate_metrics(
        snapshot,
        domain_order=domain_order,
        classification_overrides=overrides,
        featured_priority=config.featured_projects,
        strict_domains=strict_domains,
    )
    validate_metrics(metrics)

    svgs = render_all_svgs(metrics)
    publish_svgs_atomic(svgs, output_dir)

    if not from_snapshot:
        write_snapshot_atomic(snapshot, snapshot_path)

    logger.info(
        "Dashboard generated successfully: %d eligible repos, %d stars, %d languages, %d SVGs written.",
        metrics.eligible_repositories,
        metrics.total_stars,
        metrics.total_languages_detected,
        len(svgs),
    )
    return metrics


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate JOAOSENS GitHub Profile SVG Dashboard.")
    parser.add_argument("--owner", default=None, help="Target GitHub username (defaults to GITHUB_OWNER or joaosens).")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("assets/dashboard"),
        help="Directory for generated SVG files.",
    )
    parser.add_argument(
        "--snapshot-path",
        type=Path,
        default=Path("data/repository_snapshot.json"),
        help="Path to store or load repository snapshot JSON.",
    )
    parser.add_argument(
        "--classifications-path",
        type=Path,
        default=Path("data/classifications.json"),
        help="Path to domain classifications JSON.",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=Path(".env"),
        help="Optional path to .env file for featured projects and domain overrides.",
    )
    parser.add_argument(
        "--from-snapshot",
        action="store_true",
        help="Render dashboard from existing snapshot JSON without calling GitHub API.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    configure_logging()
    args = parse_args(argv)
    try:
        run_pipeline(
            owner=args.owner,
            output_dir=args.output_dir,
            snapshot_path=args.snapshot_path,
            classifications_path=args.classifications_path,
            from_snapshot=args.from_snapshot,
            env_file=args.env_file,
        )
        return 0
    except Exception as exc:
        logger.error("Dashboard pipeline failed; existing assets preserved. Error: %s", exc, exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
