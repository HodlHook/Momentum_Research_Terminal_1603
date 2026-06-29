from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np
import pandas as pd

from ..contracts import CalibrationStatus, EVIDENCE_FINDING_SCHEMA_VERSION, EvidenceContext, EvidenceFinding, EvidenceVerdict, FindingStatus
from ..features.spot_perp import SpotPerpFeatures, compute_spot_perp_features, normalize_price_buckets
from ..hashing import hash_input
from ..queries import CalibrationQuery


class SpotPerpLeadershipModule:
    module_id = "hyperliquid.spot_perp_leadership.v1"
    module_name = "Spot vs Perp Leadership"
    module_version = "1.0.0"
    feature_version = "spot-perp-leadership-v1"
    correlation_group = "venue-flow"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            spot, perp, spot_trades, perp_trades, details = _inputs(context.metadata)
            if perp is not None and spot is None:
                partial = self._perp_only_partial(context, perp, perp_trades, details)
                if partial is not None:
                    return partial
            if spot is None or perp is None:
                return self._unavailable(context, ("spot_or_perp_prices_missing",), "Synchronized spot and perpetual prices were not supplied.")
            features = compute_spot_perp_features(
                spot, perp, evaluation_at=context.evaluation_at, feature_freeze_at=context.feature_freeze_at,
                bounce_start_at=context.bounce_start_at, decline_start_at=context.decline_start_at,
                spot_trades=spot_trades, perp_trades=perp_trades,
            )
            if features.feature_mask == "insufficient-v1":
                return self._unavailable(context, tuple(features.missing or ("spot_perp_feature_coverage",)), "Spot/perpetual leadership inputs do not cover a supported feature mode.", metrics=features.metrics)
            freshness, stale = _freshness(context.evaluation_at, features.last_price_at)
            if stale > 900:
                return self._unavailable(context, tuple(dict.fromkeys((*features.missing, "spot_perp_prices_stale"))), "The latest synchronized spot/perpetual price is stale.", metrics=features.metrics)
            quality = float(np.clip(features.feature_coverage * float(features.metrics.get("price_alignment_coverage") or 0.0), 0.0, 1.0))
            calibration = _resolve_calibration(context, self, features.feature_mask, features.source_mode, features.failure_score)
            status = FindingStatus.PARTIAL if features.missing or features.source_mode == "price_only" else FindingStatus.AVAILABLE
            effective_llr = calibration["raw_llr"] * quality * freshness * calibration["reliability"]
            payload = {"module_id": self.module_id, "metrics": _json_mapping(features.metrics), "evaluation_at": context.evaluation_at.isoformat()}
            return EvidenceFinding(
                schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=self.module_id, module_name=self.module_name,
                correlation_group=self.correlation_group, status=status, evaluated_at=context.evaluation_at, subject=context.symbol,
                verdict=EvidenceVerdict.NEUTRAL, failure_score=features.failure_score, calibration_status=calibration["status"],
                reliability=calibration["reliability"], freshness=freshness,
                confidence=min(0.50, quality * freshness * 0.50) if calibration["status"] == CalibrationStatus.PROVISIONAL else quality * freshness * calibration["reliability"],
                raw_log_likelihood_ratio=calibration["raw_llr"], log_likelihood_ratio=effective_llr, odds_multiplier=1.0,
                sample_size=calibration["sample_size"], effective_sample_size=calibration["effective_sample_size"],
                source={"perp_venue": "hyperliquid", "source_mode": features.source_mode, "network_io_during_evaluation": False, **details},
                window={"decline_start_at": _iso(context.decline_start_at), "bounce_start_at": _iso(context.bounce_start_at), "last_price_at": _iso(features.last_price_at)},
                metrics=_json_mapping(features.metrics), data_quality={"score": quality, "feature_coverage": features.feature_coverage, "price_alignment_coverage": features.metrics.get("price_alignment_coverage"), "stale_seconds": stale},
                summary=_summary(features), drivers=_drivers(features), contradictions=_contradictions(features),
                missing=tuple(dict.fromkeys((*features.missing, *calibration["missing"]))), module_version=self.module_version,
                feature_version=self.feature_version, feature_mask=features.feature_mask, calibration_version=calibration["version"],
                versions={"price_alignment": "exact-utc-grid-v1", "source": "spot-perp-metadata-v1"}, snapshot_id=None,
                input_hash=hash_input(payload), error_code=None, trace_id=None,
            )
        except Exception as exc:
            return self._error(context, exc)

    def _unavailable(self, context: EvidenceContext, missing: tuple[str, ...], summary: str, *, metrics: Mapping[str, Any] | None = None) -> EvidenceFinding:
        return _empty_finding(context, self, FindingStatus.UNAVAILABLE, missing, summary, metrics=metrics)

    def _error(self, context: EvidenceContext, exc: Exception) -> EvidenceFinding:
        return _empty_finding(context, self, FindingStatus.ERROR, ("spot_perp_evaluation_error",), "Spot/perpetual evaluation failed safely and contributed neutral odds.", error_code=f"spot_perp:{type(exc).__name__}")

    def _perp_only_partial(
        self,
        context: EvidenceContext,
        perp_prices: Any,
        perp_trades: Any | None,
        details: Mapping[str, Any],
    ) -> EvidenceFinding | None:
        prices = normalize_price_buckets(
            perp_prices,
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
        )
        if prices.empty:
            return None
        last_price_at = pd.Timestamp(prices["close_time"].iloc[-1])
        freshness, stale = _freshness(context.evaluation_at, last_price_at)
        if stale > 2 * 86_400:
            return self._unavailable(
                context,
                ("stale_perp_prices", "external_spot_prices_missing"),
                "Perpetual prices are stale and no synchronized spot leg is available.",
            )
        metrics = {
            "source_mode": "perp_price_only",
            "perp_price": float(prices["price"].iloc[-1]),
            "perp_return_24h": _return_since(
                prices,
                pd.Timestamp(context.evaluation_at) - pd.Timedelta(hours=24),
            ),
            "perp_return_bounce": (
                _return_since(prices, pd.Timestamp(context.bounce_start_at))
                if context.bounce_start_at is not None
                else None
            ),
            "perp_price_buckets": int(len(prices)),
            "stale_seconds": stale,
            "perp_trades_supplied": perp_trades is not None,
        }
        quality = float(np.clip(min(len(prices) / 30.0, 1.0) * freshness, 0.0, 0.25))
        payload = {"module_id": self.module_id, "metrics": _json_mapping(metrics), "evaluation_at": context.evaluation_at.isoformat()}
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name=self.module_name,
            correlation_group=self.correlation_group,
            status=FindingStatus.PARTIAL,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.NEUTRAL,
            failure_score=0.0,
            calibration_status=CalibrationStatus.PROVISIONAL,
            reliability=0.0,
            freshness=freshness,
            confidence=min(quality, 0.15),
            raw_log_likelihood_ratio=0.0,
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=0,
            effective_sample_size=0.0,
            source={"perp_venue": "hyperliquid", "source_mode": "perp_price_only", "network_io_during_evaluation": False, **details},
            window={"bounce_start_at": _iso(context.bounce_start_at), "evaluation_at": _iso(context.evaluation_at), "last_price_at": _iso(last_price_at)},
            metrics=_json_mapping(metrics),
            data_quality={"score": quality, "feature_coverage": 0.25, "price_alignment_coverage": 0.0, "stale_seconds": stale},
            summary=(
                "Hyperliquid perpetual prices are available, but no synchronized spot leg exists yet. "
                "This is a low-confidence perp-only placeholder, not full spot/perp leadership."
            ),
            drivers=("Perpetual price buckets are frozen for this setup",),
            contradictions=("External or Hyperliquid spot price alignment is still missing",),
            missing=("external_spot_prices_missing", "spot_perp_basis_unavailable", "calibration_missing"),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="perp-price-only-v1",
            calibration_version=None,
            versions={"price_alignment": "perp-only-v1", "source": "local-hl-candles-v1"},
            snapshot_id=None,
            input_hash=hash_input(payload),
            error_code=None,
            trace_id=None,
        )


def _inputs(metadata: Mapping[str, Any]) -> tuple[Any | None, Any | None, Any | None, Any | None, dict[str, Any]]:
    root = _first(metadata, "hyperliquid_spot_perp", "spot_perp_leadership", "spot_perp")
    source: Mapping[str, Any] = root if isinstance(root, Mapping) else metadata
    spot = _first(source, "spot_prices", "spot_price_buckets", "spot")
    perp = _first(source, "perp_prices", "perp_price_buckets", "perp", "hyperliquid_perp_prices")
    if perp is None:
        perp = _first(metadata, "hyperliquid_perp_prices", "perp_prices")
    if spot is None:
        spot = _first(metadata, "hyperliquid_spot_prices", "spot_prices", "external_spot_prices")
    return spot, perp, _first(source, "spot_trades", "hyperliquid_spot_trades"), _first(source, "perp_trades", "hyperliquid_perp_trades"), {"adapter": "context.metadata"}


def _resolve_calibration(context: EvidenceContext, module: SpotPerpLeadershipModule, mask: str, source_mode: str, score: float) -> dict[str, Any]:
    repository = getattr(context, "calibrations", None)
    if repository is None or not hasattr(repository, "module_artifact"):
        return _provisional()
    try:
        artifact = repository.module_artifact(CalibrationQuery(
            module_id=module.module_id, module_version=module.module_version, feature_version=module.feature_version, feature_mask=mask,
            strategy_id=context.strategy_id, strategy_version=context.strategy_version, setup_side=context.setup_side,
            outcome_version=context.outcome_version, data_mode=context.data_mode, calibration_as_of=context.calibration_as_of,
            analysis_interval="1m", market_regime=context.market_regime, compatibility={"source_mode": source_mode, "common_quote": "USD"},
        ))
    except Exception:
        return _provisional()
    if artifact is None:
        return _provisional()
    status = getattr(getattr(artifact, "calibration_status", getattr(artifact, "status", "")), "value", getattr(artifact, "calibration_status", getattr(artifact, "status", "")))
    llr = _artifact_llr(artifact, score)
    if status != CalibrationStatus.WALK_FORWARD_CALIBRATED.value or llr is None:
        return _provisional()
    return {"status": CalibrationStatus.WALK_FORWARD_CALIBRATED, "reliability": float(np.clip(getattr(artifact, "reliability", 0.0), 0.0, 1.0)), "raw_llr": llr, "sample_size": int(getattr(artifact, "sample_size", 0)), "effective_sample_size": float(getattr(artifact, "effective_sample_size", 0.0)), "version": str(getattr(artifact, "calibration_version", getattr(artifact, "version", ""))) or None, "missing": ()}


def _artifact_llr(artifact: Any, score: float) -> float | None:
    for name in ("log_likelihood_ratio", "score_to_llr", "predict_llr"):
        method = getattr(artifact, name, None)
        if callable(method):
            value = float(method(score))
            return value if math.isfinite(value) else None
    value = getattr(artifact, "raw_log_likelihood_ratio", None)
    return float(value) if value is not None and math.isfinite(float(value)) else None


def _provisional() -> dict[str, Any]:
    return {"status": CalibrationStatus.PROVISIONAL, "reliability": 0.0, "raw_llr": 0.0, "sample_size": 0, "effective_sample_size": 0.0, "version": None, "missing": ("calibration_missing",)}


def _drivers(features: SpotPerpFeatures) -> tuple[str, ...]:
    metrics = features.metrics
    choices = [(metrics.get("return_gap_bounce"), "Perpetual returns led spot through the bounce"), (metrics.get("cvd_gap_bounce"), "Perpetual taker flow was more buy-dominant than spot"), (metrics.get("basis_change_bounce"), "Perpetual basis widened during the bounce")]
    if features.failure_score < 0:
        return tuple(text for value, text in choices if value is not None and float(value) < 0)[:3]
    return tuple(text for value, text in choices if value is not None and ((text.startswith("Perpetual") and float(value) < 0) or (text.startswith("Perpetual basis") and float(value) > 0)))[:3]


def _contradictions(features: SpotPerpFeatures) -> tuple[str, ...]:
    metrics = features.metrics
    result: list[str] = []
    if metrics.get("return_gap_bounce") is not None and metrics.get("cvd_gap_bounce") is not None and float(metrics["return_gap_bounce"]) * float(metrics["cvd_gap_bounce"]) < 0:
        result.append("Price and differential taker flow imply opposing leadership")
    if metrics.get("basis_change_bounce") is not None and metrics.get("return_gap_bounce") is not None and float(metrics["basis_change_bounce"]) > 0 and float(metrics["return_gap_bounce"]) > 0:
        result.append("Spot led returns while perpetual basis widened")
    return tuple(result[:2])


def _summary(features: SpotPerpFeatures) -> str:
    if features.failure_score >= 0.20:
        return "Price and flow show provisional perpetual-led bounce risk, but odds remain neutral without compatible calibration."
    if features.failure_score <= -0.20:
        return "Spot confirmation is provisionally constructive, but odds remain neutral without compatible calibration."
    return "Spot and perpetual leadership is mixed or price-only, so odds remain neutral without compatible calibration."


def _return_since(prices: pd.DataFrame, start: pd.Timestamp) -> float | None:
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    else:
        start = start.tz_convert("UTC")
    prior = prices.loc[prices["close_time"] <= start]
    if prior.empty:
        prior = prices.head(1)
    if prior.empty:
        return None
    first = float(prior["price"].iloc[-1])
    last = float(prices["price"].iloc[-1])
    return float(last / first - 1.0) if first > 0 else None


def _empty_finding(context: EvidenceContext, module: SpotPerpLeadershipModule, status: FindingStatus, missing: tuple[str, ...], summary: str, *, metrics: Mapping[str, Any] | None = None, error_code: str | None = None) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=module.module_id, module_name=module.module_name,
        correlation_group=module.correlation_group, status=status, evaluated_at=context.evaluation_at, subject=context.symbol,
        verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE, failure_score=0.0, calibration_status=CalibrationStatus.NOT_APPLICABLE,
        reliability=0.0, freshness=0.0, confidence=0.0, raw_log_likelihood_ratio=0.0, log_likelihood_ratio=0.0,
        odds_multiplier=1.0, sample_size=0, effective_sample_size=0.0, source={"network_io_during_evaluation": False},
        window={"evaluation_at": _iso(context.evaluation_at)}, metrics=_json_mapping(metrics or {}), data_quality={"score": 0.0},
        summary=summary, drivers=(), contradictions=(), missing=missing, module_version=module.module_version,
        feature_version=module.feature_version, feature_mask="error-v1" if status == FindingStatus.ERROR else "insufficient-v1",
        calibration_version=None, versions={"feature": module.feature_version}, snapshot_id=None, input_hash=None, error_code=error_code, trace_id=None,
    )


def _freshness(evaluation_at: Any, last: pd.Timestamp | None) -> tuple[float, float]:
    if last is None:
        return 0.0, float("inf")
    seconds = max(0.0, (pd.Timestamp(evaluation_at) - last).total_seconds())
    return float(math.exp(-math.log(2.0) * seconds / 86_400.0)), seconds


def _first(mapping: Mapping[str, Any], *keys: str) -> Any | None:
    return next((mapping[key] for key in keys if key in mapping and mapping[key] is not None), None)


def _json_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key): _json_value(value) for key, value in mapping.items()}


def _json_value(value: Any) -> Any:
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Mapping):
        return _json_mapping(value)
    if isinstance(value, (tuple, list)):
        return tuple(_json_value(item) for item in value)
    return value


def _iso(value: Any) -> str | None:
    return None if value is None else pd.Timestamp(value).isoformat()


HyperliquidSpotPerpLeadershipModule = SpotPerpLeadershipModule
