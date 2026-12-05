"""Evidence-based engineering domain classification."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from scripts.processing.models import RepositoryRecord

DEFAULT_DOMAINS: list[str] = [
    "SaaS & Full-Stack",
    "Backend & APIs",
    "AI & Automation",
    "Data Engineering",
    "Machine Learning",
    "Creative Engineering",
    "Developer Tools & Infrastructure",
]

_KEYWORD_RULES: list[tuple[str, list[str]]] = [
    (
        "Machine Learning",
        [
            r"\bmachine learning\b",
            r"\bml\b",
            r"\bforecasting\b",
            r"\bclassifier\b",
            r"\bprediction\b",
            r"\bhistgradientboosting\b",
            r"\bscikit-learn\b",
            r"\bpytorch\b",
            r"\btensorflow\b",
        ],
    ),
    (
        "Data Engineering",
        [
            r"\betl\b",
            r"\belt\b",
            r"\bairflow\b",
            r"\bgreat expectations\b",
            r"\bdata pipeline\b",
            r"\bdata warehouse\b",
            r"\bdbt\b",
            r"\bspark\b",
            r"\bkafka\b",
        ],
    ),
    (
        "Creative Engineering",
        [
            r"\bremotion\b",
            r"\bwebgl\b",
            r"\bshader\b",
            r"\b2\.5d\b",
            r"\bcinematic\b",
            r"\bmotion graphics\b",
            r"\bopencv\b",
            r"\banimation\b",
            r"\bobs overlay\b",
            r"\blyric video\b",
        ],
    ),
    (
        "AI & Automation",
        [
            r"\bgemini\b",
            r"\bgroq\b",
            r"\belevenlabs\b",
            r"\bllm\b",
            r"\bautonomous\b",
            r"\bautomation\b",
            r"\bplaywright\b",
            r"\bprospecting\b",
            r"\binbound\b",
            r"\bopenai\b",
        ],
    ),
    (
        "Backend & APIs",
        [
            r"\bfastapi\b",
            r"\brest api\b",
            r"\bgraphql\b",
            r"\bmicroservice\b",
            r"\bauditor\b",
            r"\breconciliation\b",
            r"\btax audit\b",
            r"\bxml\b",
        ],
    ),
    (
        "SaaS & Full-Stack",
        [
            r"\bsaas\b",
            r"\bfull[- ]stack\b",
            r"\breact\b",
            r"\bnext\.js\b",
            r"\bportal\b",
            r"\bplatform\b",
            r"\bcpq\b",
            r"\blanding page\b",
        ],
    ),
    (
        "Developer Tools & Infrastructure",
        [
            r"\bstarter kit\b",
            r"\bbootstrap\b",
            r"\bcli\b",
            r"\bboilerplate\b",
            r"\btemplate\b",
            r"\binfrastructure\b",
            r"\bdocker\b",
            r"\bgithub action\b",
            r"\bdeveloper profile\b",
        ],
    ),
]


def load_classifications(path: Path | None) -> tuple[list[str], dict[str, dict[str, str]]]:
    """Load canonical domain order and curated repository overrides from JSON."""
    if path is None or not path.exists():
        return list(DEFAULT_DOMAINS), {}

    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    domains = [str(d) for d in data.get("domains", DEFAULT_DOMAINS)]
    raw_repos = data.get("repositories", {})
    overrides: dict[str, dict[str, str]] = {}
    for repo_name, entry in raw_repos.items():
        if isinstance(entry, dict) and entry.get("domain"):
            overrides[str(repo_name)] = {
                "domain": str(entry["domain"]),
                "evidence": str(entry.get("evidence", "Curated classification")),
            }
    return domains, overrides


def classify_repository(
    repo: RepositoryRecord,
    overrides: dict[str, dict[str, str]] | None = None,
) -> tuple[str | None, str | None]:
    """Classify a repository using curated overrides first, then metadata evidence.

    Returns (None, None) when no reliable evidence exists.
    """
    if overrides and repo.name in overrides:
        entry = overrides[repo.name]
        return entry["domain"], entry.get("evidence")

    evidence_parts: list[str] = []
    if repo.description:
        evidence_parts.append(repo.description)
    if repo.topics:
        evidence_parts.extend(repo.topics)

    corpus = " ".join(evidence_parts).strip().lower()
    if not corpus:
        return None, None

    for domain, patterns in _KEYWORD_RULES:
        for pattern in patterns:
            match = re.search(pattern, corpus)
            if match:
                return domain, f"Metadata keyword match: '{match.group(0)}'"

    return None, None
