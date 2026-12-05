"""Repository and user profile collectors for GitHub REST API."""

from __future__ import annotations

from typing import Any

from scripts.collect.github_client import GitHubClient
from scripts.processing.models import UserProfile


def collect_user_profile(client: GitHubClient, owner: str) -> UserProfile:
    """Fetch user profile metadata for the target GitHub owner."""
    raw = client.get_json(f"/users/{owner}")
    return UserProfile(
        login=str(raw["login"]),
        name=raw.get("name"),
        bio=raw.get("bio"),
        company=raw.get("company"),
        location=raw.get("location"),
        blog=raw.get("blog"),
        public_repos=int(raw.get("public_repos", 0)),
        followers=int(raw.get("followers", 0)),
        following=int(raw.get("following", 0)),
        html_url=str(raw.get("html_url", f"https://github.com/{owner}")),
    )


def collect_owned_repositories(client: GitHubClient, owner: str) -> list[dict[str, Any]]:
    """Fetch all paginated repositories owned strictly by `owner`."""
    raw_repos = client.get_paginated(
        f"/users/{owner}/repos",
        params={"type": "owner", "per_page": 100, "sort": "updated"},
    )
    owner_lower = owner.lower()
    owned_repos: list[dict[str, Any]] = []
    for repo in raw_repos:
        repo_owner = ((repo.get("owner") or {}).get("login") or "").lower()
        if repo_owner == owner_lower:
            owned_repos.append(repo)
    return owned_repos
