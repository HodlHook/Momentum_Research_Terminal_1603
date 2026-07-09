from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from .calibration import fit_base_rate_artifact, fit_module_calibration
from .releases import (
    calibration_release_scope,
    publish_calibration_artifact,
    production_gate_failures,
    rollback_calibration_artifact,
)
from .storage import EvidenceStore, canonical_hash


BASE_RATE_ALIASES = frozenset({"base", "base_rate", "strategy_base_rate"})


def build_target_before_stop_dataset(
    trades_path: str | Path,
    output_path: str | Path,
    *,
    setup_side: str,
    market_regime: str | None,
    outcome_version: str,
    interval: str = "1d",
    maximum_horizon_bars: int = 20,
) -> dict[str, Any]:
    source = Path(trades_path)
    output = Path(output_path)
    if not source.exists():
        raise ValueError(f"trade history does not exist: {source}")
    frame = pd.read_csv(source)
    required = {
        "coin",
        "signal_time",
        "exit_time",
        "exit_reason",
        "side",
        "entry",
        "stop",
        "target",
        "holding_bars",
    }
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(
            "trade history is missing required columns: " + ", ".join(missing)
        )
    frame = frame.loc[frame["side"].astype(str) == setup_side].copy()
    if market_regime:
        if "regime" not in frame.columns:
            raise ValueError("market-regime filtering requires a regime column")
        frame = frame.loc[frame["regime"].astype(str) == market_regime].copy()
    frame["signal_time"] = pd.to_datetime(
        frame["signal_time"],
        utc=True,
        errors="coerce",
    )
    frame["exit_time"] = pd.to_datetime(
        frame["exit_time"],
        utc=True,
        errors="coerce",
    )
    frame["exit_reason"] = frame["exit_reason"].astype(str).str.lower()
    for column in ("entry", "stop", "target", "holding_bars"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    valid_geometry = (
        (frame["target"] < frame["entry"]) & (frame["entry"] < frame["stop"])
        if setup_side == "short"
        else (frame["stop"] < frame["entry"]) & (frame["entry"] < frame["target"])
    )
    frame = frame.loc[
        frame["signal_time"].notna()
        & frame["exit_time"].notna()
        & (frame["exit_time"] >= frame["signal_time"])
        & frame["exit_reason"].isin({"target", "stop", "time"})
        & frame["holding_bars"].between(1, int(maximum_horizon_bars))
        & valid_geometry
    ].copy()
    if frame.empty:
        raise ValueError("no completed target/stop/time outcomes remain")
    if interval != "1d":
        raise ValueError("only the audited 1d outcome cutoff is currently supported")
    cutoff_offset = pd.Timedelta(days=1) - pd.Timedelta(milliseconds=1)
    frame["evaluation_at"] = frame["signal_time"] + cutoff_offset
    frame["outcome_at"] = frame["exit_time"] + cutoff_offset
    frame["outcome"] = frame["exit_reason"].eq("target").astype(int)
    frame["outcome_version"] = outcome_version
    frame["outcome_rule"] = "target_before_stop_with_time_as_non_failure"
    frame["positive_outcome"] = "setup_target_reached_before_stop"
    frame["negative_outcome"] = "stop_or_time_exit_before_target"
    frame["maximum_horizon_bars"] = int(maximum_horizon_bars)
    frame["source_trade_file"] = str(source)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    frame["source_trade_sha256"] = source_hash
    frame = frame.sort_values(
        ["evaluation_at", "coin", "exit_time"],
        kind="mergesort",
    ).reset_index(drop=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    metadata = {
        "schema_version": "evidence-outcome-dataset/v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "source": str(source),
        "source_sha256": source_hash,
        "output": str(output),
        "rows": len(frame),
        "setup_side": setup_side,
        "market_regime": market_regime,
        "interval": interval,
        "maximum_horizon_bars": int(maximum_horizon_bars),
        "outcome_version": outcome_version,
        "outcome_rule": "target_before_stop_with_time_as_non_failure",
        "positive_outcome": "setup_target_reached_before_stop",
        "negative_outcome": "stop_or_time_exit_before_target",
        "outcomes": {
            str(key): int(value)
            for key, value in frame["outcome"].value_counts().sort_index().items()
        },
        "exit_reasons": {
            str(key): int(value)
            for key, value in frame["exit_reason"].value_counts().sort_index().items()
        },
    }
    metadata_path = output.with_suffix(output.suffix + ".metadata.json")
    metadata_path.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {**metadata, "metadata": str(metadata_path)}


def build_candidate_calibration(
    database: str | Path,
    *,
    dataset: str | Path,
    module_id: str,
    calibration_as_of: datetime,
    calibration_version: str,
    strategy_id: str,
    strategy_version: str,
    setup_side: str,
    outcome_version: str,
    data_mode: str,
    analysis_interval: str | None = None,
    market_regime: str | None = None,
    module_version: str | None = None,
    feature_version: str | None = None,
    feature_mask: str | None = None,
    score_column: str | None = None,
    folds: int = 5,
    embargo_days: int = 1,
    bucket_count: int = 4,
    minimum_samples: int = 250,
    minimum_effective_samples: float = 250.0,
    minimum_folds: int = 3,
) -> dict[str, Any]:
    path = Path(dataset)
    if not path.exists():
        raise ValueError(f"calibration dataset does not exist: {path}")
    frame = pd.read_csv(path)
    required = {"evaluation_at", "outcome_at", "outcome"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(
            "calibration dataset is missing required columns: "
            + ", ".join(missing)
        )
    frame["evaluation_at"] = pd.to_datetime(
        frame["evaluation_at"],
        utc=True,
        errors="coerce",
    )
    frame["outcome_at"] = pd.to_datetime(
        frame["outcome_at"],
        utc=True,
        errors="coerce",
    )
    frame["outcome"] = pd.to_numeric(frame["outcome"], errors="coerce")
    frame = frame.loc[
        frame["evaluation_at"].notna()
        & frame["outcome_at"].notna()
        & frame["outcome"].isin((0, 1))
        & (frame["evaluation_at"] <= pd.Timestamp(calibration_as_of))
        & (frame["outcome_at"] <= pd.Timestamp(calibration_as_of))
    ].copy()
    if "side" in frame.columns:
        frame = frame.loc[frame["side"].astype(str) == setup_side]
    if market_regime and "regime" in frame.columns:
        frame = frame.loc[frame["regime"].astype(str) == market_regime]
    if len(frame) < minimum_samples:
        raise ValueError(
            f"only {len(frame)} eligible observations remain; "
            f"minimum is {minimum_samples}"
        )

    compatibility: dict[str, Any] = {
        "strategy_id": strategy_id,
        "strategy_version": strategy_version,
        "setup_side": setup_side,
        "outcome_version": outcome_version,
        "data_mode": data_mode,
    }
    if analysis_interval:
        compatibility["analysis_interval"] = analysis_interval
    if market_regime:
        compatibility["market_regime"] = market_regime

    common = {
        "observations": frame,
        "calibration_version": calibration_version,
        "folds": folds,
        "embargo": timedelta(days=max(0, int(embargo_days))),
        "publication_status": "candidate",
        "minimum_samples": minimum_samples,
        "minimum_effective_samples": minimum_effective_samples,
        "minimum_folds": minimum_folds,
    }
    if module_id in BASE_RATE_ALIASES:
        artifact = fit_base_rate_artifact(**common, compatibility=compatibility)
    else:
        missing_identity = [
            name
            for name, value in (
                ("module_version", module_version),
                ("feature_version", feature_version),
                ("feature_mask", feature_mask),
                ("score_column", score_column),
            )
            if not value
        ]
        if missing_identity:
            raise ValueError(
                "module calibration requires: " + ", ".join(missing_identity)
            )
        assert module_version is not None
        assert feature_version is not None
        assert feature_mask is not None
        assert score_column is not None
        if score_column not in frame.columns:
            raise ValueError(f"score column is missing from dataset: {score_column}")
        compatibility.update(
            {
                "module_id": module_id,
                "module_version": module_version,
                "feature_version": feature_version,
                "feature_mask": feature_mask,
            }
        )
        artifact = fit_module_calibration(
            **common,
            compatibility=compatibility,
            module_id=module_id,
            module_version=module_version,
            feature_version=feature_version,
            feature_mask=feature_mask,
            score_column=score_column,
            bucket_count=bucket_count,
        )

    store = EvidenceStore(database)
    artifact.persist(store)
    payload = artifact.to_payload()
    report = dict(payload.get("report") or {})
    gate_failures = production_gate_failures(payload)
    return {
        "schema_version": "calibration-candidate-result/v1",
        "artifact_id": payload["artifact_id"],
        "artifact_type": payload["artifact_type"],
        "module_id": payload.get("module_id"),
        "calibration_version": payload["calibration_version"],
        "publication_status": payload["publication_status"],
        "sample_size": payload["sample_size"],
        "effective_sample_size": payload["effective_sample_size"],
        "reliability": payload["reliability"],
        "release_eligible": not gate_failures,
        "sample_gates_passed": bool(report.get("release_eligible")),
        "production_gate_failures": gate_failures,
        "report": report,
        "compatibility": dict(payload.get("compatibility") or {}),
        "artifact_hash": artifact.artifact_hash,
    }


def publish_candidate(
    database: str | Path,
    *,
    artifact_id: str,
    approver: str,
) -> dict[str, Any]:
    return publish_calibration_artifact(
        database,
        artifact_id=artifact_id,
        approver=approver,
    )


def rollback_release(
    database: str | Path,
    *,
    module_id: str,
    artifact_id: str,
    approver: str,
) -> dict[str, Any]:
    return rollback_calibration_artifact(
        database,
        module_id=module_id,
        artifact_id=artifact_id,
        approver=approver,
    )


def calibration_status(database: str | Path) -> dict[str, Any]:
    """Report candidates, quality blockers, and currently active pointers."""

    store = EvidenceStore(database, migrate=False)
    with store.connection(read_only=True) as connection:
        rows = connection.execute(
            """
            SELECT artifact_id, payload_json
            FROM calibration_artifacts
            ORDER BY created_at_ms DESC, artifact_id
            """
        ).fetchall()
    artifacts: list[dict[str, Any]] = []
    active_count = 0
    for row in rows:
        payload = json.loads(row["payload_json"])
        scope = calibration_release_scope(payload)
        release = store.latest_calibration_release(scope)
        active = bool(
            release
            and release["artifact_id"] == row["artifact_id"]
            and release["artifact_hash"] == canonical_hash(payload)
        )
        if active:
            active_count += 1
        failures = production_gate_failures(payload)
        artifacts.append(
            {
                "artifact_id": row["artifact_id"],
                "artifact_type": payload.get("artifact_type"),
                "module_id": payload.get("module_id") or "base",
                "compatibility": dict(payload.get("compatibility") or {}),
                "sample_size": int(payload.get("sample_size") or 0),
                "reliability": payload.get("reliability"),
                "release_eligible": not failures,
                "production_gate_failures": failures,
                "active": active,
                "release": release if active else None,
            }
        )
    return {
        "schema_version": "calibration-status/v1",
        "generated_at": datetime.now(UTC),
        "status": "production" if active_count else "not_released",
        "active_releases": active_count,
        "artifact_count": len(artifacts),
        "artifacts": artifacts,
    }


def audit_collection_gaps(
    database: str | Path,
    *,
    source_id: str | None = None,
    symbol: str | None = None,
) -> dict[str, Any]:
    store = EvidenceStore(database, migrate=False)
    health = list(store.list_source_health())
    if source_id:
        health = [
            item for item in health
            if str(item.get("source_id") or "") == source_id
        ]
    clauses: list[str] = []
    values: list[Any] = []
    if source_id:
        clauses.append("source_id = ?")
        values.append(source_id)
    if symbol:
        clauses.append("symbol = ?")
        values.append(symbol)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with store.connection(read_only=True) as connection:
        rows = connection.execute(
            """
            SELECT dataset, source_id, symbol, COUNT(*) AS row_count,
                   MIN(event_at_ms) AS first_event_at_ms,
                   MAX(event_at_ms) AS last_event_at_ms,
                   MAX(available_at_ms) AS last_available_at_ms
            FROM evidence_market_rows
            """
            + where
            + " GROUP BY dataset, source_id, symbol ORDER BY dataset, source_id, symbol",
            tuple(values),
        ).fetchall()
    coverage = [
        {
            "dataset": row["dataset"],
            "source_id": row["source_id"],
            "symbol": row["symbol"],
            "row_count": int(row["row_count"]),
            "first_event_at": _from_ms(row["first_event_at_ms"]),
            "last_event_at": _from_ms(row["last_event_at_ms"]),
            "last_available_at": _from_ms(row["last_available_at_ms"]),
        }
        for row in rows
    ]
    unhealthy = [
        item
        for item in health
        if str(item.get("status") or "") not in {"healthy", "available"}
    ]
    return {
        "schema_version": "evidence-gap-audit/v1",
        "generated_at": datetime.now(UTC),
        "source_filter": source_id,
        "symbol_filter": symbol,
        "status": "degraded" if unhealthy else "healthy",
        "unhealthy_sources": unhealthy,
        "coverage": coverage,
    }


def _from_ms(value: Any) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(int(value) / 1000, tz=UTC)


__all__ = [
    "BASE_RATE_ALIASES",
    "audit_collection_gaps",
    "build_candidate_calibration",
    "build_target_before_stop_dataset",
    "calibration_status",
    "publish_candidate",
    "rollback_release",
]
