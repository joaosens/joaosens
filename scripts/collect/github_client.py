"""Resilient GitHub REST API client with pagination, retries, rate limits, and caching."""

from __future__ import annotations

import logging
import re
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

_LINK_NEXT_RE = re.compile(r'<([^>]+)>;\s*rel="next"')
_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class GitHubAPIError(RuntimeError):
    """Raised when a critical GitHub API call fails."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class GitHubRateLimitError(GitHubAPIError):
    """Raised when GitHub API rate limit is exhausted."""


class GitHubClient:
    """HTTP client for GitHub REST API v3 with per-run response caching."""

    BASE_URL = "https://api.github.com"

    def __init__(
        self,
        token: str | None = None,
        timeout: int = 20,
        max_retries: int = 3,
        session: requests.Session | None = None,
    ) -> None:
        self._token = token.strip() if token and token.strip() else None
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = session or requests.Session()
        self._cache: dict[tuple[str, str, tuple[tuple[str, str], ...]], tuple[int, Any, dict[str, str]]] = {}
        self.request_count = 0

        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "joaosens-engineering-intelligence/1.0",
            }
        )
        if self._token:
            self.session.headers["Authorization"] = f"Bearer {self._token}"

    @property
    def has_token(self) -> bool:
        return self._token is not None

    def _normalize_url(self, path_or_url: str) -> str:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            return path_or_url
        if not path_or_url.startswith("/"):
            path_or_url = f"/{path_or_url}"
        return f"{self.BASE_URL}{path_or_url}"

    def _request(self, path_or_url: str, params: dict[str, Any] | None = None) -> tuple[int, Any, dict[str, str]]:
        url = self._normalize_url(path_or_url)
        norm_params = tuple(sorted((str(k), str(v)) for k, v in (params or {}).items()))
        cache_key = ("GET", url, norm_params)
        if cache_key in self._cache:
            return self._cache[cache_key]

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                self.request_count += 1
                response = self.session.get(url, params=dict(norm_params) or None, timeout=self.timeout)
                status = response.status_code
                headers = dict(response.headers)

                if status == 403 and headers.get("X-RateLimit-Remaining") == "0":
                    reset_ts = headers.get("X-RateLimit-Reset", "unknown")
                    raise GitHubRateLimitError(
                        f"GitHub API rate limit exhausted (reset={reset_ts}) at {url}",
                        status_code=403,
                    )

                if status in _RETRYABLE_STATUS_CODES:
                    if attempt < self.max_retries:
                        delay = self._compute_backoff(attempt, headers)
                        logger.warning(
                            "Transient HTTP %s for %s; retrying in %.1fs (attempt %d/%d)",
                            status,
                            url,
                            delay,
                            attempt + 1,
                            self.max_retries,
                        )
                        time.sleep(delay)
                        continue
                    raise GitHubAPIError(
                        f"GitHub API returned HTTP {status} after {self.max_retries} retries for {url}",
                        status_code=status,
                    )

                if status == 204:
                    result = (status, None, headers)
                    self._cache[cache_key] = result
                    return result

                payload: Any = None
                if response.content:
                    try:
                        payload = response.json()
                    except ValueError:
                        payload = response.text

                result = (status, payload, headers)
                if 200 <= status < 300 or status in (401, 403, 404):
                    self._cache[cache_key] = result
                return result

            except (requests.Timeout, requests.ConnectionError) as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    delay = float(2**attempt)
                    logger.warning(
                        "Network error (%s) for %s; retrying in %.1fs (attempt %d/%d)",
                        type(exc).__name__,
                        url,
                        delay,
                        attempt + 1,
                        self.max_retries,
                    )
                    time.sleep(delay)
                    continue
                raise GitHubAPIError(
                    f"Network error after {self.max_retries} retries for {url}: {exc}"
                ) from exc

        raise GitHubAPIError(f"Request failed for {url}: {last_exc}")

    @staticmethod
    def _compute_backoff(attempt: int, headers: dict[str, str]) -> float:
        retry_after = headers.get("Retry-After")
        if retry_after:
            try:
                return max(1.0, min(float(retry_after), 30.0))
            except ValueError:
                pass
        return float(2**attempt)

    @staticmethod
    def _extract_next_link(headers: dict[str, str]) -> str | None:
        link_header = headers.get("Link") or headers.get("link")
        if not link_header:
            return None
        match = _LINK_NEXT_RE.search(link_header)
        return match.group(1) if match else None

    def get_json(self, path_or_url: str, params: dict[str, Any] | None = None) -> Any:
        """Execute a critical GET request and return parsed JSON."""
        status, payload, _ = self._request(path_or_url, params=params)
        if not (200 <= status < 300):
            raise GitHubAPIError(
                f"GitHub API error HTTP {status} for {path_or_url}",
                status_code=status,
            )
        return payload

    def get_paginated(self, path: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Execute a critical paginated GET request following Link rel='next'."""
        items: list[dict[str, Any]] = []
        next_target: str | None = path
        next_params = dict(params or {})

        while next_target is not None:
            status, payload, headers = self._request(next_target, params=next_params or None)
            if status == 204:
                break
            if not (200 <= status < 300):
                raise GitHubAPIError(
                    f"GitHub API pagination error HTTP {status} for {next_target}",
                    status_code=status,
                )
            if not isinstance(payload, list):
                raise GitHubAPIError(
                    f"Expected list response for paginated endpoint {next_target}, got {type(payload).__name__}"
                )
            items.extend(payload)
            next_target = self._extract_next_link(headers)
            next_params = {}  # Link URL already includes query string

        return items

    def get_optional_paginated(
        self, path: str, params: dict[str, Any] | None = None
    ) -> tuple[list[dict[str, Any]] | None, str | None]:
        """Execute a non-critical paginated GET; returns (items, unavailable_reason)."""
        items: list[dict[str, Any]] = []
        next_target: str | None = path
        next_params = dict(params or {})

        try:
            while next_target is not None:
                status, payload, headers = self._request(next_target, params=next_params or None)
                if status == 204:
                    return items, None
                if status in (401, 403, 404):
                    return None, f"http_{status}"
                if not (200 <= status < 300):
                    return None, f"http_{status}"
                if not isinstance(payload, list):
                    return None, "invalid_payload"
                items.extend(payload)
                next_target = self._extract_next_link(headers)
                next_params = {}
            return items, None
        except GitHubRateLimitError:
            raise
        except GitHubAPIError as exc:
            logger.warning("Optional endpoint %s unavailable: %s", path, exc)
            return None, "request_failed"
