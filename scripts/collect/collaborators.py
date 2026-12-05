"""Contributors and collaborators collectors (kept strictly separate)."""

from __future__ import annotations

from scripts.collect.github_client import GitHubClient


def collect_contributors(client: GitHubClient, full_name: str) -> tuple[list[str] | None, str | None]:
    """Fetch contributor logins for a repository, returning (None, reason) if inaccessible."""
    raw_list, reason = client.get_optional_paginated(
        f"/repos/{full_name}/contributors",
        params={"per_page": 100},
    )
    if raw_list is None:
        return None, reason

    logins: list[str] = []
    seen: set[str] = set()
    for item in raw_list:
        login = item.get("login")
        if login and login not in seen:
            seen.add(login)
            logins.append(str(login))
    return logins, None


def collect_collaborators(client: GitHubClient, full_name: str) -> tuple[list[str] | None, str | None]:
    """Fetch collaborator logins when authenticated with sufficient permissions.

    Skips HTTP calls when unauthenticated to preserve rate limit and mark state transparently.
    """
    if not client.has_token:
        return None, "requires_authentication"

    raw_list, reason = client.get_optional_paginated(
        f"/repos/{full_name}/collaborators",
        params={"per_page": 100},
    )
    if raw_list is None:
        return None, reason

    logins: list[str] = []
    seen: set[str] = set()
    for item in raw_list:
        login = item.get("login")
        if login and login not in seen:
            seen.add(login)
            logins.append(str(login))
    return logins, None
