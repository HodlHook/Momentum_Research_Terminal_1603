from __future__ import annotations

"""Provisional, in-memory module calibration for the local Evidence UI.

This is *not* the production calibration pipeline.  It fits clearly-labelled
"provisional" module score-to-odds buckets from the evidence findings that are
already persisted in the local DB, joined to the realised short outcomes in the
strategy trade CSVs (outcome = the bounce failed, i.e. the short closed with
``net_r > 0``).

The fitted artifacts are served by :class:`ProvisionalCalibrationRepository`,
which looks them up by ``(strategy_id, module_id)``.  That deliberately bypasses
the strict version-compatibility match used by the SQLite repository: it keeps
the provisional path simple and robust while the full collector/calibration
stack is still being built.  Only the three modules that currently produce a
real ``failure_score`` (relative strength, overhead supply, bounce quality) get
calibrated; every other module stays neutral, exactly as before.
"""

import json
import sqlite3
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from .calibration.base_rate import fit_module_calibration
from .contracts import CalibrationStatus

# Findings in these calibration states have no usable score, so we never try to
# calibrate them (they stay provisional / unavailable as the engine intends).
_SKIP_STATES = {"unsupported_feature_mask", "not_applicable"}

# A combo needs enough labelled setups (and both outcomes present) before a
# provisional bucket fit is meaningful.
_DEFAULT_MIN_SAMPLES = 25

# Strategies with realised outcomes get their own fit; everything else (notably
# the live "Today" scan, which has no closed outcomes yet) falls back to a
# pooled-across-strategies fit under this key.
_POOL = "__pooled__"


@dataclass(frozen=True)
class _CandidateArtifact:
    """Expose research fits without allowing them to masquerade as released."""

    artifact: Any

    @property
    def calibration_status(self) -> CalibrationStatus:
        return CalibrationStatus.PROVISIONAL

    @property
    def publication_status(self) -> str:
        return "candidate"

    def __getattr__(self, name: str) -> Any:
        return getattr(self.artifact, name)


class ProvisionalCalibrationRepository:
    """Serve fitted module artifacts by ``(strategy_id, module_id)``.

    A query for a strategy without its own fit (e.g. ``live_scan``) falls back to
    the pooled per-module artifact.  ``base_rate`` returns ``None`` on purpose:
    the UI bootstrap already passes a research base rate into ``rate_evidence``
    directly, so the calibration repo only needs to supply module artifacts.
    """

    def __init__(self, module_artifacts: Mapping[tuple[str, str], Any]):
        self._modules = dict(module_artifacts)

    def __len__(self) -> int:
        return len(self._modules)

    @property
    def combos(self) -> tuple[tuple[str, str], ...]:
        return tuple(self._modules.keys())

    def base_rate(self, query: Any) -> Any | None:
        return None

    def module_artifact(self, query: Any) -> Any | None:
        strategy_id = getattr(query, "strategy_id", None)
        module_id = getattr(query, "module_id", None)
        artifact = (
            self._modules.get((strategy_id, module_id))
            or self._modules.get((_POOL, module_id))
        )
        return None if artifact is None else _CandidateArtifact(artifact)


def build_provisional_calibration(
    database: str | Path,
    *,
    min_samples: int = _DEFAULT_MIN_SAMPLES,
    bucket_count: int = 4,
    folds: int = 3,
) -> ProvisionalCalibrationRepository:
    """Fit provisional module artifacts from persisted findings + trade outcomes.

    Never raises: any per-combo failure is skipped so a partial (or empty)
    calibration repository is always returned and bootstrap can proceed.
    """

    try:
        frame = _collect_observations(database)
    except Exception:
        return ProvisionalCalibrationRepository({})
    if frame.empty:
        return ProvisionalCalibrationRepository({})

    artifacts: dict[tuple[str, str], Any] = {}

    # Per-(strategy, module) fits from each strategy's own realised outcomes.
    for (strategy_id, module_id), group in frame.groupby(["strategy_id", "module_id"]):
        artifact = _fit_one(group, strategy_id, module_id, min_samples, bucket_count, folds)
        if artifact is not None:
            artifacts[(strategy_id, module_id)] = artifact

    # Pooled per-module fits across all strategies, used as the fallback for
    # strategies without their own fit (e.g. the live "Today" scan).
    for module_id, group in frame.groupby("module_id"):
        artifact = _fit_one(group, _POOL, module_id, min_samples, bucket_count, folds)
        if artifact is not None:
            artifacts[(_POOL, module_id)] = artifact

    return ProvisionalCalibrationRepository(artifacts)


def _fit_one(
    frame: pd.DataFrame,
    strategy_id: str,
    module_id: str,
    min_samples: int,
    bucket_count: int,
    folds: int,
) -> Any | None:
    """Fit a single provisional module artifact, or return None if unsuitable."""

    if len(frame) < min_samples or frame["outcome"].nunique() < 2:
        return None
    meta = _dominant_compatibility(frame)
    try:
        return fit_module_calibration(
            frame,
            calibration_version=_version(strategy_id, module_id, len(frame)),
            compatibility={
                "strategy_id": strategy_id,
                "strategy_version": meta["strategy_version"],
                "setup_side": meta["setup_side"],
                "outcome_version": meta["outcome_version"],
                "data_mode": meta["data_mode"],
                "module_id": module_id,
                "module_version": meta["module_version"],
                "feature_version": meta["feature_version"],
                "feature_mask": meta["feature_mask"],
            },
            module_id=module_id,
            module_version=meta["module_version"],
            feature_version=meta["feature_version"],
            feature_mask=meta["feature_mask"],
            folds=folds,
            bucket_count=bucket_count,
            publication_status="candidate",
        )
    except Exception:
        return None


def _collect_observations(database: str | Path) -> pd.DataFrame:
    """Return one row per (setup, module) with score, outcome, and metadata.

    Columns: ``strategy_id, module_id, failure_score, outcome, evaluation_at,
    outcome_at`` plus the compatibility metadata columns used to build artifacts.
    """

    outcomes = _trade_outcomes()  # strategy_id -> {(coin, date): (outcome, outcome_at)}
    contexts = _load_contexts(database)  # setup_id -> context meta
    rows: list[dict[str, Any]] = []

    uri = f"file:{Path(database)}?mode=ro"
    with sqlite3.connect(uri, uri=True) as connection:
        cursor = connection.execute(
            "SELECT setup_id, module_id, payload_json FROM evidence_findings"
        )
        for setup_id, module_id, payload_json in cursor:
            ctx = contexts.get(setup_id)
            if ctx is None:
                continue
            strat_outcomes = outcomes.get(ctx["strategy_id"])
            if not strat_outcomes:
                continue
            label = strat_outcomes.get((ctx["coin"], ctx["date"]))
            if label is None:
                continue
            finding = json.loads(payload_json)
            if finding.get("calibration_status") in _SKIP_STATES:
                continue
            score = finding.get("failure_score")
            if score is None:
                continue
            outcome, outcome_at = label
            rows.append(
                {
                    "strategy_id": ctx["strategy_id"],
                    "module_id": module_id,
                    "failure_score": float(score),
                    "outcome": int(outcome),
                    "evaluation_at": ctx["evaluation_at"],
                    "outcome_at": outcome_at,
                    "module_version": finding.get("module_version") or "unknown",
                    "feature_version": finding.get("feature_version") or "unknown",
                    "feature_mask": finding.get("feature_mask") or "unknown",
                    "strategy_version": ctx["strategy_version"],
                    "setup_side": ctx["setup_side"],
                    "outcome_version": ctx["outcome_version"],
                    "data_mode": ctx["data_mode"],
                }
            )

    return pd.DataFrame(rows)


def _load_contexts(database: str | Path) -> dict[str, dict[str, Any]]:
    contexts: dict[str, dict[str, Any]] = {}
    uri = f"file:{Path(database)}?mode=ro"
    with sqlite3.connect(uri, uri=True) as connection:
        cursor = connection.execute("SELECT setup_id, payload_json FROM evidence_contexts")
        for setup_id, payload_json in cursor:
            payload = json.loads(payload_json)
            evaluation_at = payload.get("evaluation_at")
            if not evaluation_at:
                continue
            contexts[setup_id] = {
                "strategy_id": payload.get("strategy_id"),
                "strategy_version": payload.get("strategy_version") or "unknown",
                "coin": str(payload.get("symbol") or "").upper(),
                "date": str(evaluation_at)[:10],
                "evaluation_at": evaluation_at,
                "setup_side": payload.get("setup_side") or "short",
                "outcome_version": payload.get("outcome_version") or "unknown",
                "data_mode": str(payload.get("data_mode") or "live_as_known"),
            }
    return contexts


def _trade_outcomes() -> dict[str, dict[tuple[str, str], tuple[int, str]]]:
    """Map each strategy's ``(coin, signal-date)`` to ``(outcome, outcome_at)``.

    ``outcome = 1`` when the short worked (the bounce failed), i.e. ``net_r > 0``.
    """

    from qualla.ui_server import STRATEGIES, load_strategy_trades

    outcomes: dict[str, dict[tuple[str, str], tuple[int, str]]] = {}
    for strategy_id, spec in STRATEGIES.items():
        try:
            trades = load_strategy_trades(spec)
        except Exception:
            continue
        if trades.empty or "coin" not in trades.columns or "signal_time" not in trades.columns:
            continue
        per_strategy: dict[tuple[str, str], tuple[int, str]] = {}
        for _, row in trades.iterrows():
            coin = str(row.get("coin") or "").strip().upper()
            signal = pd.to_datetime(row.get("signal_time"), utc=True, errors="coerce")
            net_r = pd.to_numeric(row.get("net_r"), errors="coerce")
            if not coin or pd.isna(signal) or pd.isna(net_r):
                continue
            key = (coin, signal.strftime("%Y-%m-%d"))
            outcome = 1 if float(net_r) > 0 else 0
            exit_time = pd.to_datetime(row.get("exit_time"), utc=True, errors="coerce")
            outcome_at = (
                exit_time if not pd.isna(exit_time) else signal + timedelta(days=1)
            ).strftime("%Y-%m-%dT%H:%M:%SZ")
            # If a coin recurs on a date, treat a win on any matching trade as a win.
            prior = per_strategy.get(key)
            if prior is None or outcome > prior[0]:
                per_strategy[key] = (outcome, outcome_at)
        outcomes[strategy_id] = per_strategy
    return outcomes


def _dominant_compatibility(frame: pd.DataFrame) -> dict[str, str]:
    def pick(column: str) -> str:
        values = frame[column].dropna()
        return str(values.mode().iloc[0]) if not values.empty else "unknown"

    return {key: pick(key) for key in (
        "module_version", "feature_version", "feature_mask",
        "strategy_version", "setup_side", "outcome_version", "data_mode",
    )}


def _version(strategy_id: str, module_id: str, sample_size: int) -> str:
    short = module_id.split(".")[-2] if "." in module_id else module_id
    return f"ui-provisional-{short}-{strategy_id}/v1:{sample_size}"
