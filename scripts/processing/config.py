"""Environment (.env) configuration loader for featured projects and domains."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path


def load_dotenv(env_path: Path | None) -> dict[str, str]:
    """Load key=value pairs from a .env file without overriding existing os.environ."""
    loaded: dict[str, str] = {}
    if env_path is None or not env_path.exists():
        return loaded

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue

        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]

        loaded[key] = value
        os.environ.setdefault(key, value)

    return loaded


def _parse_csv(raw: str | None) -> list[str] | None:
    if raw is None:
        return None
    items = [part.strip() for part in raw.split(",") if part.strip()]
    return items if items else None


def _parse_repo_domains(raw: str | None) -> dict[str, str]:
    if not raw or not raw.strip():
        return {}
    cleaned = raw.strip()
    if cleaned.startswith("{"):
        parsed = json.loads(cleaned)
        if not isinstance(parsed, dict):
            raise ValueError("REPO_DOMAINS JSON must be an object mapping repo -> domain.")
        return {
            str(k).strip(): str(v).strip()
            for k, v in parsed.items()
            if str(k).strip() and str(v).strip()
        }

    mapping: dict[str, str] = {}
    for entry in cleaned.split(","):
        item = entry.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError(
                f"Invalid REPO_DOMAINS entry '{item}'. Expected 'RepoName:Domain Name' or JSON object."
            )
        repo_name, domain_name = item.split(":", 1)
        repo_name = repo_name.strip()
        domain_name = domain_name.strip()
        if repo_name and domain_name:
            mapping[repo_name] = domain_name
    return mapping


@dataclass(slots=True)
class DashboardConfig:
    """User-configurable dashboard overrides read from environment variables / .env."""

    owner: str = "joaosens"
    domains: list[str] | None = None
    repo_domains: dict[str, str] = field(default_factory=dict)
    featured_projects: list[str] | None = None


def load_dashboard_config(env_path: Path | None = Path(".env")) -> DashboardConfig:
    """Load .env (if present) and parse dashboard configuration variables."""
    load_dotenv(env_path)
    owner = (os.environ.get("GITHUB_OWNER") or "joaosens").strip() or "joaosens"
    domains = _parse_csv(os.environ.get("DASHBOARD_DOMAINS"))
    repo_domains = _parse_repo_domains(os.environ.get("REPO_DOMAINS"))
    featured_projects = _parse_csv(os.environ.get("FEATURED_PROJECTS"))
    return DashboardConfig(
        owner=owner,
        domains=domains,
        repo_domains=repo_domains,
        featured_projects=featured_projects,
    )


def merge_classification_config(
    base_domains: list[str],
    base_overrides: dict[str, dict[str, str]],
    config: DashboardConfig,
) -> tuple[list[str], dict[str, dict[str, str]], bool]:
    """Merge JSON classifications with .env overrides.

    Returns (domains_order, overrides_map, strict_domains).
    """
    merged_overrides: dict[str, dict[str, str]] = {
        k: dict(v) for k, v in base_overrides.items()
    }
    existing_lower = {k.lower(): k for k in merged_overrides}

    for repo_name, domain_name in config.repo_domains.items():
        target_key = existing_lower.get(repo_name.lower(), repo_name)
        merged_overrides[target_key] = {
            "domain": domain_name,
            "evidence": "Configured via REPO_DOMAINS (.env)",
        }

    if config.domains is not None:
        strict_domains = True
        merged_domains = list(config.domains)
        seen_lower = {d.lower() for d in merged_domains}
        for domain_name in config.repo_domains.values():
            if domain_name.lower() not in seen_lower:
                merged_domains.append(domain_name)
                seen_lower.add(domain_name.lower())
    else:
        strict_domains = False
        merged_domains = list(base_domains)
        seen_lower = {d.lower() for d in merged_domains}
        for domain_name in config.repo_domains.values():
            if domain_name.lower() not in seen_lower:
                merged_domains.append(domain_name)
                seen_lower.add(domain_name.lower())

    return merged_domains, merged_overrides, strict_domains
