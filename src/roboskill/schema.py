"""Validation rules for RoboSkill Cards schema stage 0.1."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

from . import SCHEMA_STAGE
from .yamlish import load_document


REQUIRED_FIELDS = [
    "version",
    "development_stage",
    "name",
    "summary",
    "embodiment",
    "task",
    "inputs",
    "outputs",
    "datasets",
    "metrics",
    "assets",
    "repro_steps",
]


@dataclass(frozen=True)
class ValidationIssue:
    severity: str
    field: str
    message: str

    def line(self) -> str:
        return f"{self.severity.upper():5} {self.field}: {self.message}"


@dataclass(frozen=True)
class ValidationResult:
    path: Path
    card: dict[str, Any]
    issues: tuple[ValidationIssue, ...]

    @property
    def ok(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)


def load_card(path: str | Path) -> dict[str, Any]:
    return load_document(path)


def validate_card(path: str | Path, *, strict: bool = False) -> ValidationResult:
    card_path = Path(path)
    issues: list[ValidationIssue] = []
    try:
        card = load_card(card_path)
    except Exception as exc:  # noqa: BLE001 - surface parser errors as validation errors
        return ValidationResult(card_path, {}, (ValidationIssue("error", "$", str(exc)),))

    for field in REQUIRED_FIELDS:
        if field not in card:
            issues.append(ValidationIssue("error", field, "required for schema stage 0.1"))

    version = str(card.get("version", ""))
    if version != SCHEMA_STAGE:
        issues.append(ValidationIssue("error", "version", f"expected {SCHEMA_STAGE!r}"))

    development_stage = str(card.get("development_stage", ""))
    if development_stage != SCHEMA_STAGE:
        issues.append(ValidationIssue("error", "development_stage", "must be explicitly marked as 0.1"))

    name = str(card.get("name", ""))
    if name and not re.match(r"^[a-z0-9][a-z0-9-]{1,63}$", name):
        issues.append(ValidationIssue("error", "name", "use a lowercase slug such as pick-and-place"))

    _expect_mapping(card, "embodiment", issues)
    _expect_mapping(card, "task", issues)
    _expect_mapping(card, "inputs", issues)
    _expect_mapping(card, "outputs", issues)
    _expect_non_empty_list(card, "datasets", issues)
    _expect_mapping(card, "metrics", issues)
    _expect_mapping(card, "assets", issues)
    _expect_non_empty_list(card, "repro_steps", issues)

    metrics = card.get("metrics", {})
    if isinstance(metrics, dict):
        for metric, value in metrics.items():
            if not isinstance(value, (int, float, str)):
                issues.append(ValidationIssue("error", f"metrics.{metric}", "metric values must be scalar"))

    assets = card.get("assets", {})
    if isinstance(assets, dict):
        for key, value in assets.items():
            if isinstance(value, str):
                asset_path = (card_path.parent / value).resolve()
                if not asset_path.exists():
                    issues.append(ValidationIssue("error", f"assets.{key}", f"missing file: {value}"))
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, str) and not (card_path.parent / item).exists():
                        issues.append(ValidationIssue("error", f"assets.{key}", f"missing file: {item}"))

    for optional in ["failure_modes", "limitations", "references"]:
        if optional not in card:
            issues.append(ValidationIssue("warning", optional, "recommended for publishable skill cards"))

    if strict:
        issues = [
            ValidationIssue("error" if issue.severity == "warning" else issue.severity, issue.field, issue.message)
            for issue in issues
        ]

    return ValidationResult(card_path, card, tuple(issues))


def _expect_mapping(card: dict[str, Any], field: str, issues: list[ValidationIssue]) -> None:
    if field in card and not isinstance(card[field], dict):
        issues.append(ValidationIssue("error", field, "expected a mapping"))


def _expect_non_empty_list(card: dict[str, Any], field: str, issues: list[ValidationIssue]) -> None:
    if field in card:
        value = card[field]
        if not isinstance(value, list) or not value:
            issues.append(ValidationIssue("error", field, "expected a non-empty list"))
