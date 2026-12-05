"""Repository language byte-distribution collector."""

from __future__ import annotations

from scripts.collect.github_client import GitHubClient


def collect_languages(client: GitHubClient, full_name: str) -> dict[str, int]:
    """Fetch byte counts per language for a repository."""
    raw = client.get_json(f"/repos/{full_name}/languages")
    if not isinstance(raw, dict):
        return {}
    return {str(lang): int(byte_count) for lang, byte_count in raw.items() if int(byte_count) >= 0}
