from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import exp, floor, isfinite, log
from typing import Any, Mapping, Sequence

import pandas as pd


@dataclass(frozen=True)
class PositioningConfig:
    context_cadence_seconds: int = 60
    boundary_tolerance_seconds: int = 300
    maximum_gap_seconds: int = 300
    minimum_context_coverage: float = 0.80
    minimum_cap_status_coverage: float = 0.90
    minimum_funding_coverage: float = 0.80
    oi_deadband_fraction: float = 0.02
    funding_scale: float = 0.0001
    premium_scale: float = 0.001

    @property
    def oi_deadband(self) -> float:
        return log(1.0 + self.oi_deadband_fraction)


@dataclass(frozen=True)
class PositioningFeatures:
    metrics: Mapping[str, float | int | bool | str | None]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    data_quality: float
    failure_score: float


def normalize_positioning_contexts(
    contexts: pd.DataFrame | Sequence[Mapping[str, Any]] | Mapping[str, Any],
    *,
    coin: str | None = None,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    frame = _as_frame(contexts)
    columns = [
        "coin",
        "observed_at",
        "available_at",
        "mark_price",
        "oracle_price",
        "open_interest",
        "day_notional_volume",
        "funding_rate",
        "premium",
        "is_at_oi_cap",
    ]
    if frame.empty:
        return pd.DataFrame(columns=columns)

    aliases = {
        "name": "coin",
        "symbol": "coin",
        "time": "observed_at",
        "timestamp": "observed_at",
        "markPx": "mark_price",
        "oraclePx": "oracle_price",
        "openInterest": "open_interest",
        "open_interest_size": "open_interest",
        "dayNtlVlm": "day_notional_volume",
        "funding": "funding_rate",
        "funding_rate_current": "funding_rate",
        "premium_current": "premium",
        "isAtOiCap": "is_at_oi_cap",
    }
    frame = _apply_aliases(frame, aliases)
    if "observed_at" not in frame.columns:
        raise ValueError("asset contexts require observed_at or time")
    if "available_at" not in frame.columns:
        frame["available_at"] = frame["observed_at"]
    if "coin" not in frame.columns:
        frame["coin"] = coin
    if coin is not None:
        frame = frame.loc[frame["coin"].astype(str) == coin]

    for column in ("observed_at", "available_at"):
        frame[column] = pd.to_datetime(frame[column], utc=True, errors="coerce")
    for column in (
        "mark_price",
        "oracle_price",
        "open_interest",
        "day_notional_volume",
        "funding_rate",
        "premium",
    ):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        else:
            frame[column] = float("nan")
    if "is_at_oi_cap" not in frame.columns:
        frame["is_at_oi_cap"] = pd.NA
    else:
        frame["is_at_oi_cap"] = frame["is_at_oi_cap"].map(_to_nullable_bool)

    frame = frame.dropna(subset=["observed_at"]).copy()
    if evaluation_at is not None:
        frame = frame.loc[frame["observed_at"] <= _utc_timestamp(evaluation_at)]
    if feature_freeze_at is not None:
        frame = frame.loc[frame["available_at"] <= _utc_timestamp(feature_freeze_at)]
    frame = frame.sort_values(["observed_at", "available_at"], kind="mergesort")
    frame = frame.drop_duplicates(subset=["observed_at"], keep="last")
    return frame.reindex(columns=columns).reset_index(drop=True)


def normalize_positioning_funding(
    funding: pd.DataFrame | Sequence[Mapping[str, Any]] | Mapping[str, Any] | None,
    *,
    coin: str | None = None,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    if funding is None:
        return pd.DataFrame(
            columns=["coin", "time", "available_at", "funding_rate", "premium"]
        )
    frame = _as_frame(funding)
    if frame.empty:
        return pd.DataFrame(
            columns=["coin", "time", "available_at", "funding_rate", "premium"]
        )
    frame = _apply_aliases(
        frame,
        {
            "symbol": "coin",
            "observed_at": "time",
            "timestamp": "time",
            "funding_time": "time",
            "fundingRate": "funding_rate",
        },
    )
    if "time" not in frame.columns:
        raise ValueError("funding rows require time")
    if "available_at" not in frame.columns:
        frame["available_at"] = frame["time"]
    if "coin" not in frame.columns:
        frame["coin"] = coin
    if coin is not None:
        frame = frame.loc[frame["coin"].astype(str) == coin]
    for column in ("time", "available_at"):
        frame[column] = pd.to_datetime(frame[column], utc=True, errors="coerce")
    for column in ("funding_rate", "premium"):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        else:
            frame[column] = float("nan")
    frame = frame.dropna(subset=["time"]).copy()
    if evaluation_at is not None:
        frame = frame.loc[frame["time"] <= _utc_timestamp(evaluation_at)]
    if feature_freeze_at is not None:
        frame = frame.loc[frame["available_at"] <= _utc_timestamp(feature_freeze_at)]
    return (
        frame[["coin", "time", "available_at", "funding_rate", "premium"]]
        .sort_values(["time", "available_at"], kind="mergesort")
        .drop_duplicates(subset=["time"], keep="last")
        .reset_index(drop=True)
    )


def select_asof(
    frame: pd.DataFrame,
    boundary: datetime | pd.Timestamp,
    *,
    time_column: str = "observed_at",
    tolerance_seconds: int | None = None,
) -> pd.Series | None:
    if frame.empty or time_column not in frame.columns:
        return None
    cutoff = _utc_timestamp(boundary)
    eligible = frame.loc[frame[time_column] <= cutoff]
    if eligible.empty:
        return None
    row = eligible.iloc[-1]
    age_seconds = (cutoff - row[time_column]).total_seconds()
    if tolerance_seconds is not None and age_seconds > tolerance_seconds:
        return None
    return row


def log_change(start: Any, end: Any) -> float | None:
    try:
        start_value = float(start)
        end_value = float(end)
    except (TypeError, ValueError):
        return None
    if not isfinite(start_value) or not isfinite(end_value) or start_value <= 0 or end_value <= 0:
        return None
    return log(end_value / start_value)


def classify_oi_direction(
    oi_log_change: float | None,
    *,
    deadband: float = log(1.02),
) -> str:
    if oi_log_change is None or not isfinite(oi_log_change):
        return "oi_unknown"
    if oi_log_change > deadband:
        return "oi_up"
    if oi_log_change < -deadband:
        return "oi_down"
    return "oi_flat"


def classify_decline_state(
    price_return: float | None,
    oi_log_change: float | None,
    *,
    cap_censored: bool = False,
    deadband: float = log(1.02),
) -> str:
    if price_return is None or price_return >= 0:
        return "decline_path_mismatch"
    if cap_censored:
        return "decline_oi_censored"
    direction = classify_oi_direction(oi_log_change, deadband=deadband)
    return {
        "oi_down": "long_liquidation",
        "oi_up": "short_build",
        "oi_flat": "oi_stable_decline",
    }.get(direction, "decline_oi_unknown")


def classify_bounce_state(
    price_return: float | None,
    oi_log_change: float | None,
    *,
    cap_censored: bool = False,
    deadband: float = log(1.02),
) -> str:
    if price_return is None or price_return <= 0:
        return "bounce_path_mismatch"
    if cap_censored:
        return "bounce_oi_censored"
    direction = classify_oi_direction(oi_log_change, deadband=deadband)
    return {
        "oi_down": "short_covering",
        "oi_up": "leverage_build",
        "oi_flat": "oi_stable_bounce",
    }.get(direction, "bounce_oi_unknown")


def compute_positioning_features(
    contexts: pd.DataFrame | Sequence[Mapping[str, Any]] | Mapping[str, Any],
    *,
    decline_start_at: datetime | pd.Timestamp,
    bounce_start_at: datetime | pd.Timestamp,
    evaluation_at: datetime | pd.Timestamp,
    funding: pd.DataFrame | Sequence[Mapping[str, Any]] | Mapping[str, Any] | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    coin: str | None = None,
    config: PositioningConfig | None = None,
) -> PositioningFeatures:
    config = config or PositioningConfig()
    evaluation = _utc_timestamp(evaluation_at)
    decline_start = _utc_timestamp(decline_start_at)
    bounce_start = _utc_timestamp(bounce_start_at)
    if not decline_start < bounce_start <= evaluation:
        raise ValueError("decline_start_at < bounce_start_at <= evaluation_at is required")

    frame = normalize_positioning_contexts(
        contexts,
        coin=coin,
        evaluation_at=evaluation,
        feature_freeze_at=feature_freeze_at,
    )
    funding_frame = normalize_positioning_funding(
        funding,
        coin=coin,
        evaluation_at=evaluation,
        feature_freeze_at=feature_freeze_at,
    )
    missing: list[str] = []
    boundaries = {
        "decline_start": select_asof(
            frame,
            decline_start,
            tolerance_seconds=config.boundary_tolerance_seconds,
        ),
        "bounce_start": select_asof(
            frame,
            bounce_start,
            tolerance_seconds=config.boundary_tolerance_seconds,
        ),
        "evaluation": select_asof(
            frame,
            evaluation,
            tolerance_seconds=config.boundary_tolerance_seconds,
        ),
    }
    for name, row in boundaries.items():
        if row is None:
            missing.append(f"{name}_context")
    if missing:
        return PositioningFeatures(
            metrics={"context_rows": len(frame)},
            missing=tuple(missing),
            feature_mask="unavailable_v1",
            feature_coverage=0.0,
            data_quality=0.0,
            failure_score=0.0,
        )

    decline_row = boundaries["decline_start"]
    bounce_row = boundaries["bounce_start"]
    evaluation_row = boundaries["evaluation"]
    assert decline_row is not None and bounce_row is not None and evaluation_row is not None

    decline_price_return = log_change(decline_row["mark_price"], bounce_row["mark_price"])
    bounce_price_return = log_change(bounce_row["mark_price"], evaluation_row["mark_price"])
    decline_oi_change = log_change(decline_row["open_interest"], bounce_row["open_interest"])
    bounce_oi_change = log_change(bounce_row["open_interest"], evaluation_row["open_interest"])
    if decline_price_return is None or bounce_price_return is None:
        missing.append("positive_mark_prices")
    if decline_oi_change is None or bounce_oi_change is None:
        missing.append("positive_open_interest")

    decline_path = frame.loc[
        (frame["observed_at"] >= decline_start) & (frame["observed_at"] <= bounce_start)
    ]
    bounce_path = frame.loc[
        (frame["observed_at"] >= bounce_start) & (frame["observed_at"] <= evaluation)
    ]
    decline_coverage = _path_coverage(
        decline_path,
        decline_start,
        bounce_start,
        config.context_cadence_seconds,
    )
    bounce_coverage = _path_coverage(
        bounce_path,
        bounce_start,
        evaluation,
        config.context_cadence_seconds,
    )
    maximum_gap = max(_maximum_gap_seconds(decline_path), _maximum_gap_seconds(bounce_path))
    if min(decline_coverage, bounce_coverage) < config.minimum_context_coverage:
        missing.append("minimum_context_coverage")
    if maximum_gap > config.maximum_gap_seconds:
        missing.append("maximum_context_gap")

    cap_known = frame["is_at_oi_cap"].notna()
    cap_coverage = float(cap_known.mean()) if len(frame) else 0.0
    cap_censored_decline = bool(
        decline_path["is_at_oi_cap"].dropna().astype(bool).any()
    )
    cap_censored_bounce = bool(
        bounce_path["is_at_oi_cap"].dropna().astype(bool).any()
    )
    if cap_coverage < config.minimum_cap_status_coverage:
        missing.append("complete_oi_cap_history")

    decline_state = classify_decline_state(
        decline_price_return,
        decline_oi_change,
        cap_censored=cap_censored_decline,
        deadband=config.oi_deadband,
    )
    bounce_state = classify_bounce_state(
        bounce_price_return,
        bounce_oi_change,
        cap_censored=cap_censored_bounce,
        deadband=config.oi_deadband,
    )

    funding_metrics, funding_coverage = _funding_metrics(funding_frame, evaluation)
    if funding_frame.empty:
        missing.append("funding_history")
    elif funding_coverage < config.minimum_funding_coverage:
        missing.append("minimum_funding_coverage")
    premium_8h = funding_metrics.get("premium_8h_mean")
    if premium_8h is None:
        premium_8h = _window_mean(frame, "observed_at", "premium", evaluation, hours=8)
    if premium_8h is None:
        missing.append("premium_history")
    funding_8h_mean = funding_metrics.get("funding_8h_mean")
    carry_pressure = _carry_pressure(
        funding_8h_mean,
        premium_8h,
        funding_scale=config.funding_scale,
        premium_scale=config.premium_scale,
    )

    covering_fraction = None
    if decline_oi_change is not None and bounce_oi_change is not None:
        covering_fraction = min(
            max(max(-bounce_oi_change, 0.0) / max(max(decline_oi_change, 0.0), 1e-12), 0.0),
            2.0,
        )
    rebuild_fraction = None
    if decline_oi_change is not None and bounce_oi_change is not None:
        rebuild_fraction = min(
            max(max(bounce_oi_change, 0.0) / max(max(-decline_oi_change, 0.0), 1e-12), 0.0),
            2.0,
        )

    failure_score = _positioning_score(
        decline_state=decline_state,
        bounce_state=bounce_state,
        carry_pressure=carry_pressure,
        covering_fraction=covering_fraction,
        rebuild_fraction=rebuild_fraction,
        decline_oi_change=decline_oi_change,
        bounce_oi_change=bounce_oi_change,
    )
    feature_mask = _feature_mask(
        funding_present=funding_8h_mean is not None,
        premium_present=premium_8h is not None,
        cap_censored=cap_censored_decline or cap_censored_bounce,
        cap_known=cap_coverage >= config.minimum_cap_status_coverage,
    )
    coverage = min(decline_coverage, bounce_coverage)
    quality_parts = [coverage, min(cap_coverage, 1.0)]
    if funding_8h_mean is not None:
        quality_parts.append(min(funding_coverage, 1.0))
    quality = _geometric_mean(quality_parts)
    if "positive_open_interest" in missing or "positive_mark_prices" in missing:
        quality = 0.0
        failure_score = 0.0

    oi_now = _finite_or_none(evaluation_row["open_interest"])
    oracle_now = _finite_or_none(evaluation_row["oracle_price"])
    mark_now = _finite_or_none(evaluation_row["mark_price"])
    metrics: dict[str, float | int | bool | str | None] = {
        "decline_state": decline_state,
        "bounce_state": bounce_state,
        "state_path": f"{decline_state}_to_{bounce_state}",
        "decline_price_return": decline_price_return,
        "bounce_price_return": bounce_price_return,
        "decline_oi_change": decline_oi_change,
        "decline_oi_pct_change": _pct_from_log(decline_oi_change),
        "bounce_oi_change": bounce_oi_change,
        "bounce_oi_pct_change": _pct_from_log(bounce_oi_change),
        "covering_fraction": covering_fraction,
        "rebuild_fraction": rebuild_fraction,
        "carry_pressure": carry_pressure,
        "funding_coverage_24h": funding_coverage,
        "premium_8h_mean": premium_8h,
        "is_at_oi_cap": _bool_or_none(evaluation_row["is_at_oi_cap"]),
        "cap_censored_decline": cap_censored_decline,
        "cap_censored_bounce": cap_censored_bounce,
        "cap_status_coverage": cap_coverage,
        "context_coverage_decline": decline_coverage,
        "context_coverage_bounce": bounce_coverage,
        "maximum_gap_seconds": maximum_gap,
        "context_rows": len(frame),
        "oi_oracle_notional": (
            oi_now * oracle_now if oi_now is not None and oracle_now is not None else None
        ),
        "oi_mark_notional": (
            oi_now * mark_now if oi_now is not None and mark_now is not None else None
        ),
        **funding_metrics,
    }
    return PositioningFeatures(
        metrics=metrics,
        missing=tuple(dict.fromkeys(missing)),
        feature_mask=feature_mask,
        feature_coverage=float(coverage),
        data_quality=float(max(0.0, min(quality, 1.0))),
        failure_score=float(max(-1.0, min(failure_score, 1.0))),
    )


build_positioning_features = compute_positioning_features


def _positioning_score(
    *,
    decline_state: str,
    bounce_state: str,
    carry_pressure: float | None,
    covering_fraction: float | None,
    rebuild_fraction: float | None,
    decline_oi_change: float | None,
    bounce_oi_change: float | None,
) -> float:
    carry = carry_pressure or 0.0
    score = 0.0
    if decline_state == "short_build" and bounce_state == "short_covering":
        score += 0.30 * min((covering_fraction or 0.0), 1.0)
        score -= 0.20 * min(max(-carry, 0.0), 2.0) / 2.0
    if decline_state == "long_liquidation" and bounce_state == "leverage_build":
        rebuild = min((rebuild_fraction or 0.0), 1.5) / 1.5
        score += 0.30 * rebuild * min(max(carry, 0.0), 2.0) / 2.0
        if abs(carry) < 0.5 and rebuild_fraction is not None and rebuild_fraction <= 0.75:
            score -= 0.20
    if bounce_state == "leverage_build":
        score += 0.20 * min(max(carry, 0.0), 2.0) / 2.0
        score -= 0.20 * min(max(-carry, 0.0), 2.0) / 2.0
    if bounce_state == "short_covering" and abs(carry) < 0.5:
        score += 0.10
    if decline_state == "long_liquidation" and bounce_state == "oi_stable_bounce":
        score -= 0.10 if carry <= 0.5 else 0.0
    if carry <= -1.0 and (bounce_oi_change or 0.0) >= -log(1.02):
        score -= 0.25
    if carry >= 1.0 and (bounce_oi_change or 0.0) > log(1.02):
        score += 0.25
    if decline_oi_change is None or bounce_oi_change is None:
        return 0.0
    return max(-1.0, min(score, 1.0))


def _funding_metrics(
    frame: pd.DataFrame,
    evaluation: pd.Timestamp,
) -> tuple[dict[str, float | None], float]:
    metrics: dict[str, float | None] = {}
    for hours in (8, 24, 72):
        window = frame.loc[
            (frame["time"] > evaluation - pd.Timedelta(hours=hours))
            & (frame["time"] <= evaluation)
        ]
        rates = window["funding_rate"].dropna()
        premiums = window["premium"].dropna()
        metrics[f"funding_{hours}h_sum"] = (
            float(rates.sum()) if not rates.empty else None
        )
        metrics[f"funding_{hours}h_mean"] = (
            float(rates.mean()) if not rates.empty else None
        )
        metrics[f"premium_{hours}h_mean"] = (
            float(premiums.mean()) if not premiums.empty else None
        )
        if hours == 24:
            metrics["positive_funding_share_24h"] = (
                float((rates > 0).mean()) if not rates.empty else None
            )
            metrics["negative_funding_share_24h"] = (
                float((rates < 0).mean()) if not rates.empty else None
            )
    observed = frame.loc[
        (frame["time"] > evaluation - pd.Timedelta(hours=24))
        & (frame["time"] <= evaluation)
        & frame["funding_rate"].notna()
    ]
    return metrics, min(len(observed) / 24.0, 1.0)


def _feature_mask(
    *,
    funding_present: bool,
    premium_present: bool,
    cap_censored: bool,
    cap_known: bool,
) -> str:
    if cap_censored:
        return "full_cap_censored_vanilla" if funding_present and premium_present else "diagnostic_unclassified"
    if not cap_known:
        return "diagnostic_unclassified"
    if funding_present and premium_present:
        return "full_uncapped_vanilla"
    if funding_present:
        return "oi_funding_uncapped_vanilla"
    if premium_present:
        return "oi_premium_uncapped_vanilla"
    return "oi_only_uncapped_vanilla"


def _carry_pressure(
    funding: float | None,
    premium: float | None,
    *,
    funding_scale: float,
    premium_scale: float,
) -> float | None:
    if funding is None and premium is None:
        return None
    funding_z = 0.0 if funding is None else max(-3.0, min(funding / funding_scale, 3.0))
    premium_z = 0.0 if premium is None else max(-3.0, min(premium / premium_scale, 3.0))
    return 0.60 * funding_z + 0.40 * premium_z


def _path_coverage(
    frame: pd.DataFrame,
    start: pd.Timestamp,
    end: pd.Timestamp,
    cadence_seconds: int,
) -> float:
    expected = floor(max((end - start).total_seconds(), 0.0) / cadence_seconds) + 1
    return min(len(frame) / max(expected, 1), 1.0)


def _maximum_gap_seconds(frame: pd.DataFrame) -> float:
    if len(frame) < 2:
        return 0.0
    return float(frame["observed_at"].diff().dt.total_seconds().max())


def _window_mean(
    frame: pd.DataFrame,
    time_column: str,
    value_column: str,
    end: pd.Timestamp,
    *,
    hours: int,
) -> float | None:
    values = frame.loc[
        (frame[time_column] > end - pd.Timedelta(hours=hours))
        & (frame[time_column] <= end),
        value_column,
    ].dropna()
    return float(values.mean()) if not values.empty else None


def _geometric_mean(values: Sequence[float]) -> float:
    valid = [max(float(value), 0.0) for value in values if isfinite(float(value))]
    if not valid or any(value == 0 for value in valid):
        return 0.0
    return exp(sum(log(value) for value in valid) / len(valid))


def _pct_from_log(value: float | None) -> float | None:
    return exp(value) - 1.0 if value is not None else None


def _finite_or_none(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if isfinite(result) else None


def _bool_or_none(value: Any) -> bool | None:
    if value is pd.NA or pd.isna(value):
        return None
    return bool(value)


def _to_nullable_bool(value: Any) -> bool | pd._libs.missing.NAType:
    if value is None or value is pd.NA or (isinstance(value, float) and pd.isna(value)):
        return pd.NA
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes"}:
            return True
        if lowered in {"false", "0", "no"}:
            return False
        return pd.NA
    return bool(value)


def _utc_timestamp(value: datetime | pd.Timestamp) -> pd.Timestamp:
    timestamp = pd.Timestamp(value)
    return timestamp.tz_localize("UTC") if timestamp.tzinfo is None else timestamp.tz_convert("UTC")


def _as_frame(
    value: pd.DataFrame | Sequence[Mapping[str, Any]] | Mapping[str, Any],
) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy(deep=True)
    if isinstance(value, Mapping):
        if all(isinstance(item, Mapping) for item in value.values()):
            return pd.DataFrame(list(value.values()))
        return pd.DataFrame([value])
    return pd.DataFrame(list(value))


def _apply_aliases(frame: pd.DataFrame, aliases: Mapping[str, str]) -> pd.DataFrame:
    result = frame.copy(deep=True)
    for source, target in aliases.items():
        if source in result.columns and target not in result.columns:
            result[target] = result[source]
    return result


__all__ = [
    "PositioningConfig",
    "PositioningFeatures",
    "build_positioning_features",
    "classify_bounce_state",
    "classify_decline_state",
    "classify_oi_direction",
    "compute_positioning_features",
    "log_change",
    "normalize_positioning_contexts",
    "normalize_positioning_funding",
    "select_asof",
]
