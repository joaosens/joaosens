"""License metadata extractor from GitHub repository payloads."""

from __future__ import annotations

from typing import Any


def extract_license_info(raw_repo: dict[str, Any]) -> tuple[str | None, str | None]:
    """Extract (spdx_id, name) from a GitHub repository payload.

    Returns (None, None) when GitHub detects no license or reports spdx_id as NONE.
    """
    license_obj = raw_repo.get("license")
    if not isinstance(license_obj, dict):
        return None, None

    spdx_id = license_obj.get("spdx_id")
    name = license_obj.get("name")
    if not spdx_id or str(spdx_id).strip().upper() == "NONE":
        return None, None

    return str(spdx_id).strip(), str(name).strip() if name else str(spdx_id).strip()
