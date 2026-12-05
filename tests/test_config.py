"""Tests for .env configuration loading and domain/featured overrides."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.processing.aggregation import aggregate_metrics
from scripts.processing.config import load_dashboard_config, merge_classification_config
from tests.fixtures import make_repo, make_snapshot


def test_dotenv_overrides_domains_repo_domains_and_featured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for var in ("GITHUB_OWNER", "DASHBOARD_DOMAINS", "REPO_DOMAINS", "FEATURED_PROJECTS"):
        monkeypatch.delenv(var, raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "# Dashboard overrides",
                'DASHBOARD_DOMAINS="Core Platforms, AI Systems"',
                "FEATURED_PROJECTS=OrcaExato,GlosaZero",
                "REPO_DOMAINS=GlosaZero:Core Platforms,OrcaExato:Core Platforms,ContentAITech:AI Systems",
            ]
        ),
        encoding="utf-8",
    )

    config = load_dashboard_config(env_file)
    assert config.domains == ["Core Platforms", "AI Systems"]
    assert config.featured_projects == ["OrcaExato", "GlosaZero"]
    assert config.repo_domains == {
        "GlosaZero": "Core Platforms",
        "OrcaExato": "Core Platforms",
        "ContentAITech": "AI Systems",
    }

    base_domains = ["SaaS & Full-Stack", "Backend & APIs", "AI & Automation"]
    base_overrides = {
        "GlosaZero": {"domain": "Backend & APIs", "evidence": "JSON"},
        "ETLCrypto": {"domain": "Data Engineering", "evidence": "JSON"},
    }
    domain_order, merged_overrides, strict = merge_classification_config(
        base_domains, base_overrides, config
    )
    assert strict is True
    assert domain_order == ["Core Platforms", "AI Systems"]

    repos = [
        make_repo("GlosaZero", stars=10),
        make_repo("OrcaExato", stars=0),
        make_repo("ContentAITech", stars=1),
        make_repo("ETLCrypto", stars=5),  # Domain dropped in strict mode -> unclassified
    ]
    metrics = aggregate_metrics(
        make_snapshot(repos),
        domain_order=domain_order,
        classification_overrides=merged_overrides,
        featured_priority=config.featured_projects,
        strict_domains=strict,
    )

    assert [p.name for p in metrics.featured_projects] == ["OrcaExato", "GlosaZero"]
    assert metrics.featured_projects[0].domain == "Core Platforms"
    domain_map = {d.domain: d for d in metrics.domains}
    assert set(domain_map.keys()) == {"Core Platforms", "AI Systems"}
    # Featured order puts OrcaExato before GlosaZero inside Core Platforms
    assert domain_map["Core Platforms"].repositories == ["OrcaExato", "GlosaZero"]
    assert metrics.unclassified_repositories == 1


def test_repo_domains_json_and_existing_env_precedence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEATURED_PROJECTS", "DocCerto")
    monkeypatch.setenv("REPO_DOMAINS", '{"DocCerto": "Custom B2B"}')
    monkeypatch.delenv("DASHBOARD_DOMAINS", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("FEATURED_PROJECTS=GlosaZero\n", encoding="utf-8")

    config = load_dashboard_config(env_file)
    assert config.featured_projects == ["DocCerto"]
    assert config.repo_domains == {"DocCerto": "Custom B2B"}
