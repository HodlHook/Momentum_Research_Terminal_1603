from __future__ import annotations

from datetime import UTC, datetime
import math
from pathlib import Path
from typing import Any, Mapping

from .storage import EvidenceStore, canonical_hash


def calibration_release_scope(artifact: Mapping[str, Any]) -> str:
    artifact_type = str(artifact.get("artifact_type") or "module")
    module_id = str(artifact.get("module_id") or "base")
    compatibility = artifact.get("compatibility")
    if not isinstance(compatibility, Mapping):
        compatibility = {}
    digest = canonical_hash(dict(compatibility))
    return f"{artifact_type}:{module_id}:{digest}"


def publish_calibration_artifact(
    database: str | Path,
    *,
    artifact_id: str,
    approver: str,
    released_at: datetime | None = None,
    action: str = "publish",
) -> dict[str, Any]:
    store = EvidenceStore(database)
    artifact = store.get_calibration_artifact(artifact_id)
    if artifact is None:
        raise ValueError(f"unknown calibration artifact: {artifact_id}")
    if str(artifact.get("status") or "") != "walk_forward_calibrated":
        raise ValueError("only walk-forward calibrated artifacts can be released")
    report = artifact.get("report")
    if not isinstance(report, Mapping) or not bool(report.get("release_eligible")):
        raise ValueError("artifact did not pass its declared production release gates")
    gate_failures = production_gate_failures(artifact)
    if gate_failures:
        raise ValueError(
            "artifact failed production quality gates: "
            + "; ".join(gate_failures)
        )
    approver = str(approver).strip()
    if not approver:
        raise ValueError("approver is required")
    released = released_at or datetime.now(UTC)
    if released.tzinfo is None or released.utcoffset() is None:
        raise ValueError("released_at must be timezone-aware")
    released = released.astimezone(UTC)
    scope = calibration_release_scope(artifact)
    artifact_hash = canonical_hash(artifact)
    store.put_calibration_release(
        release_scope=scope,
        artifact_id=artifact_id,
        released_at=released,
        approver=approver,
        artifact_hash=artifact_hash,
        action=action,
    )
    return {
        "schema_version": "calibration-release/v1",
        "release_scope": scope,
        "artifact_id": artifact_id,
        "artifact_hash": artifact_hash,
        "released_at": released,
        "approver": approver,
        "action": action,
    }


def production_gate_failures(
    artifact: Mapping[str, Any],
) -> tuple[str, ...]:
    """Return every deterministic reason an artifact cannot be released."""

    report = artifact.get("report")
    if not isinstance(report, Mapping):
        return ("calibration report is missing",)
    failures: list[str] = []
    if not bool(report.get("release_eligible")):
        failures.append("declared sample/fold release gates did not pass")
    sample_size = int(artifact.get("sample_size") or 0)
    effective_size = float(artifact.get("effective_sample_size") or 0.0)
    oos_size = int(report.get("out_of_sample_size") or report.get("sample_size") or 0)
    folds = artifact.get("folds")
    fold_count = (
        sum(
            1
            for fold in folds
            if isinstance(fold, Mapping) and int(fold.get("train_size") or 0) > 0
        )
        if isinstance(folds, (list, tuple))
        else 0
    )
    if sample_size < 250:
        failures.append(f"sample_size {sample_size} < 250")
    if effective_size < 250:
        failures.append(f"effective_sample_size {effective_size:g} < 250")
    if oos_size < 200:
        failures.append(f"out_of_sample_size {oos_size} < 200")
    if fold_count < 3:
        failures.append(f"usable fold count {fold_count} < 3")

    ece = _finite_metric(report.get("expected_calibration_error"))
    log_loss = _finite_metric(report.get("log_loss"))
    brier = _finite_metric(report.get("brier_score"))
    if ece is None or ece > 0.10:
        failures.append("expected calibration error exceeds 0.10")
    if log_loss is None or log_loss >= math.log(2.0):
        failures.append("log loss does not beat a 50/50 forecast")
    if brier is None:
        failures.append("Brier score is missing")

    if str(artifact.get("artifact_type") or "") == "module":
        lift = _finite_metric(report.get("lift"))
        if lift is None or lift <= 1.0:
            failures.append("top-risk lift is not above 1.0")
        observed = _finite_metric(report.get("observed_rate"))
        base_probability = _finite_metric(
            artifact.get("base_failure_probability")
        )
        if (
            brier is not None
            and observed is not None
            and base_probability is not None
        ):
            base_brier = (
                observed * (1.0 - base_probability) ** 2
                + (1.0 - observed) * base_probability**2
            )
            if brier >= base_brier:
                failures.append("Brier score does not beat the module base rate")
    return tuple(failures)


def production_release_eligible(artifact: Mapping[str, Any]) -> bool:
    return not production_gate_failures(artifact)


def _finite_metric(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def rollback_calibration_artifact(
    database: str | Path,
    *,
    module_id: str,
    artifact_id: str,
    approver: str,
    released_at: datetime | None = None,
) -> dict[str, Any]:
    store = EvidenceStore(database)
    artifact = store.get_calibration_artifact(artifact_id)
    if artifact is None:
        raise ValueError(f"unknown calibration artifact: {artifact_id}")
    expected_module = str(module_id).strip()
    actual_module = str(artifact.get("module_id") or "base")
    if expected_module != actual_module:
        raise ValueError(
            f"artifact belongs to {actual_module!r}, not {expected_module!r}"
        )
    return publish_calibration_artifact(
        database,
        artifact_id=artifact_id,
        approver=approver,
        released_at=released_at,
        action="rollback",
    )


__all__ = [
    "calibration_release_scope",
    "publish_calibration_artifact",
    "production_gate_failures",
    "production_release_eligible",
    "rollback_calibration_artifact",
]
