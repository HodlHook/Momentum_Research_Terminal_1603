from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .storage import (
    DEFAULT_EVIDENCE_DB,
    EvidenceStorageError,
    EvidenceStorageUnavailable,
    EvidenceStore,
)


UTC = timezone.utc
_IDENTIFIER = re.compile(r"^[A-Za-z0-9_.:@/+~-]{1,240}$")
_SENSITIVE_PARTS = (
    "secret",
    "token",
    "password",
    "api_key",
    "private_key",
    "wallet",
    "raw_trade",
    "raw_payload",
    "stack",
    "traceback",
)


class EvidenceReadError(RuntimeError):
    status_code = 500


class EvidenceBadRequest(EvidenceReadError):
    status_code = 400


class EvidenceNotFound(EvidenceReadError):
    status_code = 404


class EvidenceServiceUnavailable(EvidenceReadError):
    status_code = 503


class EvidenceReadService:
    """Pure persisted-result reads. No evaluator, collector, or migration calls."""

    def __init__(self, store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB) -> None:
        self.store = store if isinstance(store, EvidenceStore) else EvidenceStore(store, migrate=False)

    def rating(self, setup_id: str) -> dict[str, Any]:
        setup_id = _validate_id(setup_id, "setup_id")
        rating = self._read(lambda: self.store.get_rating(setup_id))
        if rating is None:
            raise EvidenceNotFound(f"no persisted evidence rating for setup {setup_id!r}")
        if not rating.get("findings"):
            persisted_findings = list(
                self._read(
                    lambda: self.store.list_findings(
                        setup_id,
                        evaluation_at=_parse_timestamp(rating.get("evaluated_at")),
                    )
                )
            )
            if persisted_findings:
                rating["findings"] = persisted_findings
        return rating

    get_evidence = rating
    get_rating = rating

    def latest_for_selection(
        self,
        *,
        strategy_id: str | None = None,
        subject: str | None = None,
    ) -> dict[str, Any]:
        """Find the newest published rating for a terminal selection.

        This is deliberately a persisted-record lookup. It never evaluates a
        setup or calls an exchange from the HTTP/UI path.
        """
        if strategy_id is not None:
            strategy_id = _validate_id(strategy_id, "strategy")
        if subject is not None:
            subject = _validate_id(subject, "coin")
        ratings = self._read(lambda: self.store.list_ratings(limit=2_000))
        for rating in ratings:
            if strategy_id and str(rating.get("strategy_id", "")) != strategy_id:
                continue
            if subject and subject != "ALL" and str(rating.get("subject", "")) != subject:
                continue
            if not rating.get("findings"):
                findings = self._read(
                    lambda: self.store.list_findings(
                        str(rating.get("setup_id", "")),
                        evaluation_at=_parse_timestamp(rating.get("evaluated_at")),
                    )
                )
                if findings:
                    rating = dict(rating)
                    rating["findings"] = list(findings)
            return rating
        raise EvidenceNotFound("no persisted evidence rating for this selection")

    def finding(self, setup_id: str, module_id: str) -> dict[str, Any]:
        setup_id = _validate_id(setup_id, "setup_id")
        module_id = _validate_id(module_id, "module_id")
        finding = self._read(lambda: self.store.get_finding(setup_id, module_id))
        if finding is None:
            rating = self._read(lambda: self.store.get_rating(setup_id))
            if rating is not None:
                for candidate in rating.get("findings", ()):
                    if candidate.get("module_id") == module_id:
                        finding = dict(candidate)
                        break
        if finding is None:
            raise EvidenceNotFound(
                f"no persisted finding for setup {setup_id!r} and module {module_id!r}"
            )
        return finding

    get_module = finding
    module = finding

    def module_diagnostics(self, setup_id: str, module_id: str) -> dict[str, Any]:
        finding = self.finding(setup_id, module_id)
        snapshot = self._read(lambda: self.store.get_feature_snapshot(setup_id, module_id))
        return {
            "schema_version": "evidence-module-diagnostics/v1",
            "setup_id": setup_id,
            "module_id": module_id,
            "finding": finding,
            "snapshot": snapshot,
        }

    def chart(self, setup_id: str, module_id: str) -> dict[str, Any]:
        setup_id = _validate_id(setup_id, "setup_id")
        module_id = _validate_id(module_id, "module_id")
        snapshot = self._read(lambda: self.store.get_feature_snapshot(setup_id, module_id))
        if snapshot is None:
            raise EvidenceNotFound(
                f"no frozen snapshot for setup {setup_id!r} and module {module_id!r}"
            )
        chart = _nested_value(snapshot, ("chart", "chart_data", "diagnostics.chart"))
        if chart is None:
            raise EvidenceNotFound(
                f"no persisted chart for setup {setup_id!r} and module {module_id!r}"
            )
        evaluation_at = _parse_timestamp(snapshot.get("evaluation_at"))
        return {
            "schema_version": "evidence-module-chart/v1",
            "setup_id": setup_id,
            "module_id": module_id,
            "evaluation_at": snapshot.get("evaluation_at"),
            "snapshot_id": snapshot.get("snapshot_id"),
            "chart": _enforce_cutoff(chart, evaluation_at),
        }

    get_chart = chart

    def peers(self, setup_id: str, module_id: str) -> dict[str, Any]:
        setup_id = _validate_id(setup_id, "setup_id")
        module_id = _validate_id(module_id, "module_id")
        snapshot = self._read(lambda: self.store.get_feature_snapshot(setup_id, module_id))
        if snapshot is None:
            raise EvidenceNotFound(
                f"no frozen snapshot for setup {setup_id!r} and module {module_id!r}"
            )
        peers = _nested_value(snapshot, ("peers", "peer_cohort", "diagnostics.peers"))
        if peers is None:
            raise EvidenceNotFound(
                f"no persisted peers for setup {setup_id!r} and module {module_id!r}"
            )
        evaluation_at = _parse_timestamp(snapshot.get("evaluation_at"))
        return {
            "schema_version": "evidence-module-peers/v1",
            "setup_id": setup_id,
            "module_id": module_id,
            "evaluation_at": snapshot.get("evaluation_at"),
            "snapshot_id": snapshot.get("snapshot_id"),
            "peers": _enforce_cutoff(peers, evaluation_at),
        }

    get_peers = peers

    def health(self, source_id: str | None = None) -> dict[str, Any]:
        if source_id is not None:
            source_id = _validate_id(source_id, "source_id")
            health = self._read(lambda: self.store.get_source_health(source_id))
            if health is None:
                raise EvidenceNotFound(f"no persisted health for source {source_id!r}")
            return {
                "schema_version": "evidence-health/v1",
                "source": _bounded_health(health),
            }
        sources = self._read(self.store.list_source_health)
        statuses = [str(source.get("status", "unknown")) for source in sources]
        overall = "unavailable"
        if statuses:
            overall = (
                "healthy"
                if all(status in {"healthy", "available"} for status in statuses)
                else "degraded"
            )
        return {
            "schema_version": "evidence-health/v1",
            "status": overall,
            "sources": [_bounded_health(source) for source in sources],
        }

    get_health = health

    def leaderboard(
        self,
        *,
        strategy_id: str | None = None,
        limit: int = 25,
    ) -> dict[str, Any]:
        """Rank persisted ratings by provisional research evidence direction.

        The returned score is intentionally not a production probability.  It
        uses available module failure scores, confidence, and data quality so
        the UI can rank "dead coin / bounce fail" versus "holds and can run"
        candidates even before calibrated log-likelihood ratios exist.
        """
        if strategy_id is not None and strategy_id != "ALL":
            strategy_id = _validate_id(strategy_id, "strategy")
        bounded_limit = max(1, min(int(limit), 250))
        ratings = self._read(lambda: self.store.list_ratings(limit=10_000))
        latest: dict[tuple[str, str], dict[str, Any]] = {}
        for rating in ratings:
            if strategy_id and str(rating.get("strategy_id", "")) != strategy_id:
                continue
            key = (str(rating.get("strategy_id", "")), str(rating.get("subject", "")))
            if key not in latest:
                if not rating.get("findings"):
                    findings = self._read(
                        lambda rating=rating: self.store.list_findings(
                            str(rating.get("setup_id", "")),
                            evaluation_at=_parse_timestamp(rating.get("evaluated_at")),
                        )
                    )
                    if findings:
                        rating = dict(rating)
                        rating["findings"] = list(findings)
                latest[key] = rating
        rows = [_leaderboard_row(rating) for rating in latest.values()]
        rows = [row for row in rows if row["checks_eligible"] > 0]
        fail = sorted(
            (row for row in rows if row["research_score"] > 0),
            key=lambda row: (row["research_score"], row["certainty"]),
            reverse=True,
        )[:bounded_limit]
        run = sorted(
            (row for row in rows if row["research_score"] < 0),
            key=lambda row: (row["research_score"], -row["certainty"]),
        )[:bounded_limit]
        return {
            "schema_version": "evidence-leaderboard/v1",
            "strategy_id": strategy_id or "ALL",
            "ranking_mode": "research_failure_score",
            "explanation": (
                "Positive research_score means bounce-failure lean; negative means hold-or-pump lean. "
                "This is a diagnostic rank, not a calibrated probability."
            ),
            "fail": fail,
            "run": run,
            "count": len(rows),
        }

    board = leaderboard

    def _read(self, operation: Any) -> Any:
        try:
            return operation()
        except EvidenceStorageUnavailable as exc:
            raise EvidenceServiceUnavailable(str(exc)) from exc
        except EvidenceStorageError as exc:
            raise EvidenceServiceUnavailable(f"evidence storage unavailable: {exc}") from exc


def read_rating(
    setup_id: str,
    *,
    store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB,
) -> dict[str, Any]:
    return EvidenceReadService(store).rating(setup_id)


def read_latest_for_selection(
    *,
    strategy_id: str | None = None,
    subject: str | None = None,
    store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB,
) -> dict[str, Any]:
    return EvidenceReadService(store).latest_for_selection(
        strategy_id=strategy_id,
        subject=subject,
    )


def read_module(
    setup_id: str,
    module_id: str,
    *,
    store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB,
) -> dict[str, Any]:
    return EvidenceReadService(store).finding(setup_id, module_id)


def read_chart(
    setup_id: str,
    module_id: str,
    *,
    store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB,
) -> dict[str, Any]:
    return EvidenceReadService(store).chart(setup_id, module_id)


def read_peers(
    setup_id: str,
    module_id: str,
    *,
    store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB,
) -> dict[str, Any]:
    return EvidenceReadService(store).peers(setup_id, module_id)


def read_health(
    source_id: str | None = None,
    *,
    store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB,
) -> dict[str, Any]:
    return EvidenceReadService(store).health(source_id)


def read_leaderboard(
    *,
    strategy_id: str | None = None,
    limit: int = 25,
    store: EvidenceStore | str | Path = DEFAULT_EVIDENCE_DB,
) -> dict[str, Any]:
    return EvidenceReadService(store).leaderboard(strategy_id=strategy_id, limit=limit)


def _leaderboard_row(rating: Mapping[str, Any]) -> dict[str, Any]:
    findings = rating.get("findings") or ()
    if not isinstance(findings, list):
        findings = list(findings) if isinstance(findings, tuple) else ()
    eligible = len(findings)
    available = 0
    unavailable = 0
    weighted_score = 0.0
    total_weight = 0.0
    quality_sum = 0.0
    missing_modules: list[dict[str, Any]] = []
    top_drivers: list[str] = []
    top_contradictions: list[str] = []
    for finding in findings:
        if not isinstance(finding, Mapping):
            continue
        status = str(finding.get("status") or "")
        module_name = str(finding.get("module_name") or finding.get("module_id") or "Unknown module")
        if status in {"available", "partial"}:
            score = _number(finding.get("failure_score"))
            if score is None:
                continue
            confidence = _number(finding.get("confidence")) or 0.0
            data_quality = finding.get("data_quality")
            quality = _number(data_quality.get("score")) if isinstance(data_quality, Mapping) else None
            quality = 0.0 if quality is None else quality
            freshness = _number(finding.get("freshness")) or 0.0
            weight = max(confidence, quality * 0.50, freshness * 0.25, 0.10)
            weighted_score += score * weight
            total_weight += weight
            quality_sum += quality
            available += 1
            if score > 0:
                top_drivers.extend(str(item) for item in _safe_list(finding.get("drivers"))[:2])
            elif score < 0:
                top_contradictions.extend(str(item) for item in _safe_list(finding.get("drivers"))[:2])
        else:
            unavailable += 1
            missing_modules.append(
                {
                    "module": module_name,
                    "status": status or "unknown",
                    "missing": _safe_list(finding.get("missing"))[:4],
                }
            )
    research_score = weighted_score / total_weight if total_weight > 0 else 0.0
    coverage = available / eligible if eligible else 0.0
    average_quality = quality_sum / available if available else 0.0
    certainty = min(1.0, abs(research_score) * 0.70 + coverage * 0.20 + average_quality * 0.10)
    if research_score >= 0.20:
        reading = "bounce_fail"
    elif research_score <= -0.20:
        reading = "hold_or_pump"
    else:
        reading = "mixed"
    return {
        "setup_id": rating.get("setup_id"),
        "strategy_id": rating.get("strategy_id"),
        "strategy_version": rating.get("strategy_version"),
        "subject": rating.get("subject"),
        "evaluated_at": rating.get("evaluated_at"),
        "reading": reading,
        "research_score": round(float(research_score), 4),
        "certainty": round(float(certainty), 4),
        "coverage": round(float(coverage), 4),
        "average_quality": round(float(average_quality), 4),
        "checks_eligible": eligible,
        "checks_available": available,
        "checks_unavailable": unavailable,
        "failure_probability": rating.get("failure_probability"),
        "probability_mode": rating.get("probability_mode"),
        "confidence": rating.get("confidence"),
        "summary": rating.get("summary"),
        "drivers": tuple(dict.fromkeys(top_drivers))[:4],
        "contradictions": tuple(dict.fromkeys(top_contradictions))[:4],
        "missing_modules": missing_modules[:6],
    }


def _safe_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return []


def _number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and number not in {float("inf"), float("-inf")} else None


def _validate_id(value: str, name: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise EvidenceBadRequest(f"malformed {name}")
    return value


def _parse_timestamp(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise EvidenceBadRequest("persisted timestamp is naive")
        return value.astimezone(UTC)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise EvidenceBadRequest("persisted timestamp is malformed") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EvidenceBadRequest("persisted timestamp is naive")
    return parsed.astimezone(UTC)


def _nested_value(payload: Mapping[str, Any], paths: tuple[str, ...]) -> Any:
    for path in paths:
        current: Any = payload
        for part in path.split("."):
            if not isinstance(current, Mapping) or part not in current:
                current = None
                break
            current = current[part]
        if current is not None:
            return current
    return None


def _enforce_cutoff(value: Any, cutoff: datetime | None) -> Any:
    if cutoff is None:
        return value
    if isinstance(value, list):
        result = []
        for item in value:
            if isinstance(item, Mapping) and _is_after_cutoff(item, cutoff):
                continue
            result.append(_enforce_cutoff(item, cutoff))
        return result
    if isinstance(value, Mapping):
        return {key: _enforce_cutoff(item, cutoff) for key, item in value.items()}
    return value


def _is_after_cutoff(value: Mapping[str, Any], cutoff: datetime) -> bool:
    for key in (
        "close_time",
        "event_time",
        "exchange_time",
        "observed_at",
        "known_at",
        "time",
        "timestamp",
    ):
        if key not in value:
            continue
        try:
            timestamp = _parse_timestamp(value[key])
        except EvidenceBadRequest:
            return True
        if timestamp is not None and timestamp > cutoff:
            return True
    return False


def _bounded_health(value: Any, *, depth: int = 0) -> Any:
    if depth > 5:
        return None
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if any(part in lowered for part in _SENSITIVE_PARTS):
                continue
            result[str(key)] = _bounded_health(item, depth=depth + 1)
        return result
    if isinstance(value, list):
        return [_bounded_health(item, depth=depth + 1) for item in value[:100]]
    if isinstance(value, str):
        return value[:1_000]
    return value
