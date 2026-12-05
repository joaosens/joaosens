"""Tests for license coverage calculation and SPDX extraction."""

from __future__ import annotations

import pytest

from scripts.collect.licenses import extract_license_info
from scripts.processing.aggregation import aggregate_metrics
from tests.fixtures import make_repo, make_snapshot


def test_extract_license_info_handles_none_and_missing() -> None:
    assert extract_license_info({"license": None}) == (None, None)
    assert extract_license_info({"license": {"spdx_id": "NONE", "name": "Other"}}) == (None, None)
    assert extract_license_info({"license": {"spdx_id": "MIT", "name": "MIT License"}}) == (
        "MIT",
        "MIT License",
    )


def test_license_coverage_excludes_forks_from_denominator() -> None:
    repos = [
        make_repo("Licensed1", license_spdx="MIT", license_name="MIT License"),
        make_repo("Licensed2", license_spdx="Apache-2.0", license_name="Apache License 2.0"),
        make_repo("Unlicensed1", license_spdx=None),
        make_repo("Unlicensed2", license_spdx=None),
        make_repo("ForkedLicensed", fork=True, license_spdx="GPL-3.0"),
    ]
    metrics = aggregate_metrics(make_snapshot(repos))

    assert metrics.eligible_repositories == 4
    assert metrics.licensed_repositories == 2
    assert metrics.unlicensed_repositories == 2
    assert metrics.license_coverage_pct == pytest.approx(50.0)
    assert [item.spdx_id for item in metrics.license_distribution] == ["Apache-2.0", "MIT"]
