from __future__ import annotations

"""Point-in-time token supply-pressure calculations.

The feature builder works solely over supplied immutable records.  It filters on
``known_at`` before selecting a mapping, denominator, schedule event, emission,
or exchange-flow bucket, so appending later provider revisions cannot alter a
historical-as-known result.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Mapping

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SupplyPressureConfig:
    minimum_mapping_confidence: float = 0.90
    supply_soft_stale: timedelta = timedelta(hours=24)
    supply_hard_stale: timedelta = timedelta(hours=72)
    minimum_emission_coverage: float = 0.80
    minimum_label_coverage: float = 0.70
    minimum_transfer_coverage: float = 0.90
    maximum_events: int = 5
    provisional_scales: Mapping[str, float] = field(
        default_factory=lambda: {
            "upcoming_unlock_ratio_7d": 0.02,
            "upcoming_unlock_ratio_30d": 0.05,
            "unlock_concentration_7d_30d": 0.25,
            "recent_realized_unlock_ratio_7d": 0.02,
            "net_issuance_ratio_30d": 0.02,
            "annualized_net_inflation_rate": 0.20,
            "issuance_acceleration_7d_vs_30d": 0.01,
            "exchange_netflow_ratio_1d": 0.005,
            "exchange_netflow_ratio_7d": 0.01,
            "netflow_acceleration_1d_vs_7d": 0.01,
        }
    )


@dataclass(frozen=True)
class SupplyPressureFeatures:
    metrics: Mapping[str, float | int | str | bool | None]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float
    data_quality: float
    freshness: float
    asset_id: str | None
    events: tuple[Mapping[str, Any], ...]


def resolve_token_identity(
    mappings: Any,
    *,
    instrument: str,
    dex: str,
    evaluation_at: datetime | pd.Timestamp,
    minimum_confidence: float = 0.90,
) -> Mapping[str, Any] | None:
    """Choose the latest valid, known, high-confidence mapping without guessing."""
    frame = _as_frame(mappings)
    if frame.empty:
        return None
    frame = frame.copy(deep=True)
    aliases = {"symbol": "instrument", "coin": "instrument", "asset": "asset_id", "confidence": "mapping_confidence"}
    frame = frame.rename(columns={source: target for source, target in aliases.items() if source in frame and target not in frame})
    if "instrument" not in frame or "asset_id" not in frame:
        return None
    cutoff = _utc(evaluation_at)
    frame["instrument"] = frame["instrument"].astype(str)
    frame = frame.loc[frame["instrument"].str.upper() == instrument.upper()]
    if "dex" in frame.columns and dex:
        matched = frame.loc[frame["dex"].fillna("").astype(str) == dex]
        if not matched.empty:
            frame = matched
    for name in ("known_at", "valid_from", "valid_to"):
        if name in frame:
            frame[name] = pd.to_datetime(frame[name], utc=True, errors="coerce")
    if "known_at" in frame:
        frame = frame.loc[frame["known_at"].isna() | (frame["known_at"] <= cutoff)]
    if "valid_from" in frame:
        frame = frame.loc[frame["valid_from"].isna() | (frame["valid_from"] <= cutoff)]
    if "valid_to" in frame:
        frame = frame.loc[frame["valid_to"].isna() | (frame["valid_to"] > cutoff)]
    if frame.empty:
        return None
    confidence = pd.to_numeric(_column(frame, "mapping_confidence", 1.0), errors="coerce").fillna(0.0)
    frame = frame.loc[confidence >= minimum_confidence].copy()
    if frame.empty or frame["asset_id"].nunique() != 1:
        return None
    ordering = "known_at" if "known_at" in frame else "asset_id"
    row = frame.sort_values(ordering, kind="mergesort").iloc[-1].to_dict()
    return {str(key): _json_value(value) for key, value in row.items()}


def select_circulating_supply(
    snapshots: Any,
    *,
    asset_id: str,
    evaluation_at: datetime | pd.Timestamp,
    config: SupplyPressureConfig | None = None,
) -> Mapping[str, Any] | None:
    """Select the newest eligible decision-time circulating-supply snapshot."""
    config = config or SupplyPressureConfig()
    frame = _as_frame(snapshots)
    if frame.empty:
        return None
    frame = frame.copy(deep=True)
    aliases = {"asset": "asset_id", "time": "supply_time", "timestamp": "supply_time", "circulating": "circulating_supply", "supply": "circulating_supply", "method": "supply_method"}
    frame = frame.rename(columns={source: target for source, target in aliases.items() if source in frame and target not in frame})
    required = {"asset_id", "supply_time", "circulating_supply"}
    if not required.issubset(frame.columns):
        return None
    cutoff = _utc(evaluation_at)
    for name in ("supply_time", "known_at"):
        if name in frame:
            frame[name] = pd.to_datetime(frame[name], utc=True, errors="coerce")
    frame["circulating_supply"] = pd.to_numeric(frame["circulating_supply"], errors="coerce")
    frame = frame.loc[(frame["asset_id"].astype(str) == str(asset_id)) & (frame["supply_time"] <= cutoff) & (frame["circulating_supply"] > 0)]
    if "known_at" in frame:
        frame = frame.loc[frame["known_at"].isna() | (frame["known_at"] <= cutoff)]
    if "is_final" in frame:
        frame = frame.loc[frame["is_final"].fillna(True).astype(bool)]
    if frame.empty:
        return None
    row = frame.sort_values("supply_time", kind="mergesort").iloc[-1].to_dict()
    age = max(0.0, (cutoff - pd.Timestamp(row["supply_time"])).total_seconds())
    if age > config.supply_hard_stale.total_seconds():
        return None
    row["age_seconds"] = age
    row["freshness"] = _linear_freshness(age, config.supply_soft_stale.total_seconds(), config.supply_hard_stale.total_seconds())
    return {str(key): _json_value(value) for key, value in row.items()}


def allocate_event_to_horizon(
    event: Mapping[str, Any],
    *,
    evaluation_at: datetime | pd.Timestamp,
    horizon: timedelta,
) -> float | None:
    """Allocate an event into the open/closed future horizon ``(t, t + H]``."""
    amount = _number(event.get("amount_tokens", event.get("amount")))
    if amount is None or amount < 0:
        return None
    status = str(event.get("event_status", event.get("status", "unknown"))).lower()
    circulation = str(event.get("circulation_effect", "potentially_adds")).lower()
    if status not in {"confirmed", "in_progress", "scheduled"} or circulation not in {"adds_circulating", "potentially_adds"}:
        return 0.0
    start = _event_time(event, "event_time_start", "time_start", "start_at", "time")
    end = _event_time(event, "event_time_end", "time_end", "end_at")
    if start is None:
        return None
    if end is None or end <= start:
        end = start + pd.Timedelta(seconds=1)
    decision = _utc(evaluation_at)
    horizon_end = decision + horizon
    semantics = str(event.get("time_semantics", "instant")).lower()
    source_at = _event_time(event, "source_event_at", "event_at")
    if semantics in {"instant", "step"} and source_at is not None:
        overlap = 1.0 if decision < source_at <= horizon_end else 0.0
    else:
        overlap_seconds = max(0.0, (min(end, horizon_end) - max(start, decision)).total_seconds())
        duration = max((end - start).total_seconds(), 1.0)
        overlap = overlap_seconds / duration
    return float(amount * overlap)


def aggregate_emissions(
    observations: Any,
    *,
    asset_id: str,
    window_start: datetime | pd.Timestamp,
    window_end: datetime | pd.Timestamp,
) -> Mapping[str, float | None]:
    frame = _as_frame(observations)
    if frame.empty:
        return {"net_issued_tokens": None, "gross_issued_tokens": None, "gross_burned_tokens": None, "coverage": None, "observed_seconds": 0.0}
    frame = _normalize_emissions(frame, asset_id, window_end)
    if frame.empty:
        return {"net_issued_tokens": None, "gross_issued_tokens": None, "gross_burned_tokens": None, "coverage": None, "observed_seconds": 0.0}
    start, end = _utc(window_start), _utc(window_end)
    issued = burned = net = observed = expected = 0.0
    for _, row in frame.iterrows():
        overlap = _overlap_fraction(row["interval_start"], row["interval_end"], start, end)
        if overlap <= 0:
            continue
        gross_issued = _number(row.get("gross_issued_tokens"))
        gross_burned = _number(row.get("gross_burned_tokens"))
        net_issued = _number(row.get("net_issued_tokens"))
        if net_issued is None and gross_issued is not None and gross_burned is not None:
            net_issued = gross_issued - gross_burned
        if gross_issued is not None:
            issued += gross_issued * overlap
        if gross_burned is not None:
            burned += gross_burned * overlap
        if net_issued is not None:
            net += net_issued * overlap
        observed += float(_number(row.get("coverage_seconds")) or (row["interval_end"] - row["interval_start"]).total_seconds()) * overlap
        expected += float(_number(row.get("expected_seconds")) or (row["interval_end"] - row["interval_start"]).total_seconds()) * overlap
    if expected <= 0:
        return {"net_issued_tokens": None, "gross_issued_tokens": None, "gross_burned_tokens": None, "coverage": None, "observed_seconds": 0.0}
    return {"net_issued_tokens": net, "gross_issued_tokens": issued, "gross_burned_tokens": burned, "coverage": min(observed / expected, 1.0), "observed_seconds": observed}


def aggregate_exchange_flows(
    buckets: Any,
    *,
    asset_id: str,
    window_start: datetime | pd.Timestamp,
    window_end: datetime | pd.Timestamp,
) -> Mapping[str, float | None]:
    frame = _as_frame(buckets)
    if frame.empty:
        return {"inflow_tokens": None, "outflow_tokens": None, "netflow_tokens": None, "label_coverage": None, "transfer_coverage": None, "age_seconds": None}
    frame = _normalize_flows(frame, asset_id, window_end)
    if frame.empty:
        return {"inflow_tokens": None, "outflow_tokens": None, "netflow_tokens": None, "label_coverage": None, "transfer_coverage": None, "age_seconds": None}
    start, end = _utc(window_start), _utc(window_end)
    included = frame.loc[(frame["bucket_end"] > start) & (frame["bucket_end"] <= end)]
    if included.empty:
        return {"inflow_tokens": None, "outflow_tokens": None, "netflow_tokens": None, "label_coverage": None, "transfer_coverage": None, "age_seconds": None}
    inflow = float(included["inflow_tokens"].sum())
    outflow = float(included["outflow_tokens"].sum())
    last = included["bucket_end"].max()
    return {
        "inflow_tokens": inflow, "outflow_tokens": outflow, "netflow_tokens": inflow - outflow,
        "label_coverage": float(included["label_coverage"].mean()), "transfer_coverage": float(included["transfer_coverage"].mean()),
        "age_seconds": max(0.0, (end - last).total_seconds()),
    }


def build_supply_pressure_features(
    identity: Mapping[str, Any] | None,
    supply: Any,
    events: Any,
    emissions: Any,
    flows: Any,
    *,
    evaluation_at: datetime | pd.Timestamp,
    config: SupplyPressureConfig | None = None,
) -> SupplyPressureFeatures:
    config = config or SupplyPressureConfig()
    cutoff = _utc(evaluation_at)
    if identity is None or not identity.get("asset_id"):
        return _unavailable("token_mapping_missing")
    asset_id = str(identity["asset_id"])
    selected_supply = select_circulating_supply(supply, asset_id=asset_id, evaluation_at=cutoff, config=config)
    if selected_supply is None:
        return _unavailable("circulating_supply_missing", asset_id=asset_id)
    circulating = float(selected_supply["circulating_supply"])
    event_frame = _normalize_events(_as_frame(events), asset_id, cutoff)
    upcoming = _unlock_metrics(event_frame, cutoff, circulating)
    emission_7 = aggregate_emissions(emissions, asset_id=asset_id, window_start=cutoff - pd.Timedelta(days=7), window_end=cutoff)
    emission_30 = aggregate_emissions(emissions, asset_id=asset_id, window_start=cutoff - pd.Timedelta(days=30), window_end=cutoff)
    flow_1 = aggregate_exchange_flows(flows, asset_id=asset_id, window_start=cutoff - pd.Timedelta(days=1), window_end=cutoff)
    flow_7 = aggregate_exchange_flows(flows, asset_id=asset_id, window_start=cutoff - pd.Timedelta(days=7), window_end=cutoff)
    metrics: dict[str, float | int | str | bool | None] = {
        "asset_id": asset_id, "circulating_supply": circulating,
        "supply_method": selected_supply.get("supply_method"), "supply_age_seconds": selected_supply.get("age_seconds"),
        "mapping_confidence": _number(identity.get("mapping_confidence", 1.0)),
        **upcoming,
        "net_issuance_ratio_7d": _ratio(emission_7["net_issued_tokens"], circulating),
        "net_issuance_ratio_30d": _ratio(emission_30["net_issued_tokens"], circulating),
        "gross_issuance_ratio_7d": _ratio(emission_7["gross_issued_tokens"], circulating),
        "gross_burn_ratio_7d": _ratio(emission_7["gross_burned_tokens"], circulating),
        "emission_coverage": emission_30["coverage"],
        "annualized_net_inflation_rate": _annualized(emission_30["net_issued_tokens"], circulating, emission_30["observed_seconds"]),
        "exchange_inflow_ratio_1d": _ratio(flow_1["inflow_tokens"], circulating),
        "exchange_outflow_ratio_1d": _ratio(flow_1["outflow_tokens"], circulating),
        "exchange_netflow_ratio_1d": _ratio(flow_1["netflow_tokens"], circulating),
        "exchange_netflow_ratio_7d": _ratio(flow_7["netflow_tokens"], circulating),
        "exchange_label_coverage": flow_7["label_coverage"], "transfer_coverage": flow_7["transfer_coverage"],
        "flow_age_seconds": flow_7["age_seconds"],
    }
    metrics["issuance_acceleration_7d_vs_30d"] = None if metrics["net_issuance_ratio_7d"] is None or metrics["net_issuance_ratio_30d"] is None else float(metrics["net_issuance_ratio_7d"] - metrics["net_issuance_ratio_30d"] / 4.2857142857)
    metrics["netflow_acceleration_1d_vs_7d"] = None if metrics["exchange_netflow_ratio_1d"] is None or metrics["exchange_netflow_ratio_7d"] is None else float(metrics["exchange_netflow_ratio_1d"] - metrics["exchange_netflow_ratio_7d"] / 7.0)
    unlock_available = bool(upcoming["unlock_schedule_available"])
    emission_available = metrics["net_issuance_ratio_30d"] is not None and (metrics["emission_coverage"] or 0.0) >= config.minimum_emission_coverage
    flow_available = metrics["exchange_netflow_ratio_7d"] is not None and (metrics["exchange_label_coverage"] or 0.0) >= config.minimum_label_coverage and (metrics["transfer_coverage"] or 0.0) >= config.minimum_transfer_coverage
    family_scores: dict[str, float | None] = {
        "unlock": _family_score(metrics, ("upcoming_unlock_ratio_7d", "upcoming_unlock_ratio_30d", "unlock_concentration_7d_30d", "recent_realized_unlock_ratio_7d"), config),
        "emission": _family_score(metrics, ("net_issuance_ratio_30d", "annualized_net_inflation_rate", "issuance_acceleration_7d_vs_30d"), config),
        "flow": _family_score(metrics, ("exchange_netflow_ratio_1d", "exchange_netflow_ratio_7d", "netflow_acceleration_1d_vs_7d"), config),
    }
    enabled = [(name, family_scores[name]) for name, available in (("unlock", unlock_available), ("emission", emission_available), ("flow", flow_available)) if available and family_scores[name] is not None]
    score = float(np.tanh(np.mean([value for _, value in enabled]))) if enabled else 0.0
    mask = _feature_mask(unlock_available, emission_available, flow_available, metrics.get("flow_method"))
    missing: list[str] = []
    if not unlock_available:
        missing.append("unlock_schedule_missing")
    if not emission_available:
        missing.append("emission_data_missing")
    if not flow_available:
        missing.append("exchange_flow_missing")
    metrics["unlock_pressure"] = family_scores["unlock"]
    metrics["emission_pressure"] = family_scores["emission"]
    metrics["flow_pressure"] = family_scores["flow"]
    metrics["pressure_state"] = _pressure_state(metrics, score, unlock_available, emission_available, flow_available)
    family_quality = [selected_supply["freshness"]]
    if unlock_available:
        family_quality.append(float(upcoming["schedule_quality"] or 0.0))
    if emission_available:
        family_quality.append(float(metrics["emission_coverage"] or 0.0))
    if flow_available:
        family_quality.append(min(float(metrics["exchange_label_coverage"] or 0.0), float(metrics["transfer_coverage"] or 0.0)))
    quality = float(np.prod(family_quality) ** (1 / len(family_quality))) if family_quality else 0.0
    coverage = len(enabled) / 3.0
    event_summaries = tuple(_event_summary(row, circulating) for _, row in event_frame.head(config.maximum_events).iterrows())
    return SupplyPressureFeatures(metrics, tuple(missing), mask, coverage, score, quality, float(selected_supply["freshness"]), asset_id, event_summaries)


def _unlock_metrics(events: pd.DataFrame, cutoff: pd.Timestamp, circulating: float) -> dict[str, float | int | str | bool | None]:
    output: dict[str, float | int | str | bool | None] = {"unlock_schedule_available": not events.empty, "scheduled_event_count_30d": 0, "schedule_quality": None}
    for days in (1, 3, 7, 14, 30, 90):
        allocations = [allocate_event_to_horizon(row, evaluation_at=cutoff, horizon=timedelta(days=days)) for _, row in events.iterrows()]
        total = sum(value for value in allocations if value is not None)
        output[f"upcoming_unlock_ratio_{days}d"] = total / circulating if allocations and circulating > 0 else (0.0 if not events.empty else None)
    in_30 = [allocate_event_to_horizon(row, evaluation_at=cutoff, horizon=timedelta(days=30)) or 0.0 for _, row in events.iterrows()]
    output["scheduled_event_count_30d"] = int(sum(value > 0 for value in in_30))
    total_30 = sum(in_30)
    output["largest_event_share_30d"] = max(in_30) / total_30 if total_30 > 0 else None
    output["unlock_concentration_7d_30d"] = output["upcoming_unlock_ratio_7d"] / max(float(output["upcoming_unlock_ratio_30d"] or 0.0), 1e-12) if output["upcoming_unlock_ratio_7d"] is not None else None
    completed = events.loc[events["event_status"].str.lower() == "completed"] if not events.empty else events
    recent = 0.0
    if not completed.empty:
        for _, row in completed.iterrows():
            event_end = row["event_time_end"]
            if cutoff - pd.Timedelta(days=7) < event_end <= cutoff:
                recent += float(_number(row.get("amount_tokens")) or 0.0)
    output["recent_realized_unlock_ratio_7d"] = recent / circulating if not events.empty else None
    if not events.empty:
        first = events.sort_values("event_time_start", kind="mergesort").iloc[0]
        output["next_unlock_window_start"] = first["event_time_start"].isoformat()
        output["next_unlock_window_end"] = first["event_time_end"].isoformat()
        output["next_unlock_ratio"] = _ratio(_number(first.get("amount_tokens")), circulating)
        output["schedule_quality"] = float(pd.to_numeric(events.get("schedule_confidence", 1.0), errors="coerce").fillna(0.0).mean())
    else:
        output.update({"next_unlock_window_start": None, "next_unlock_window_end": None, "next_unlock_ratio": None})
    return output


def _family_score(metrics: Mapping[str, Any], names: tuple[str, ...], config: SupplyPressureConfig) -> float | None:
    values: list[float] = []
    for name in names:
        value = _number(metrics.get(name))
        if value is not None:
            scale = max(float(config.provisional_scales[name]), 1e-12)
            values.append(float(np.clip(value / scale, -3.0, 3.0)))
    return float(np.mean(values)) if values else None


def _feature_mask(unlock: bool, emission: bool, flow: bool, flow_method: Any) -> str:
    active = (unlock, emission, flow)
    if active == (True, True, True):
        return "unlock_emission_flow_full_v1"
    if active == (True, True, False):
        return "unlock_emission_v1"
    if active == (True, False, True):
        return "unlock_flow_v1"
    if active == (False, True, True):
        return "emission_flow_v1"
    if active == (True, False, False):
        return "unlock_only_v1"
    if active == (False, True, False):
        return "emission_only_v1"
    if active == (False, False, True):
        return "flow_only_provider_aggregate_v1" if str(flow_method) == "provider_aggregate" else "flow_only_transfer_derived_v1"
    return "unavailable_v1"


def _pressure_state(metrics: Mapping[str, Any], score: float, unlock: bool, emission: bool, flow: bool) -> str:
    unlock_7 = float(metrics.get("upcoming_unlock_ratio_7d") or 0.0)
    flow_1 = float(metrics.get("exchange_netflow_ratio_1d") or 0.0)
    issuance = float(metrics.get("net_issuance_ratio_30d") or 0.0)
    if not (unlock or emission or flow):
        return "insufficient_supply_evidence"
    if unlock and flow and unlock_7 >= 0.02 and flow_1 > 0:
        return "acute_supply_pressure"
    if unlock and unlock_7 >= 0.01:
        return "building_supply_pressure"
    if emission and issuance >= 0.02:
        return "persistent_dilution"
    if flow and flow_1 > 0:
        return "exchange_inflow_pressure"
    if score <= -0.20:
        return "supply_supportive"
    if score >= 0.20:
        return "building_supply_pressure"
    return "mixed_supply_evidence"


def _normalize_events(frame: pd.DataFrame, asset_id: str, cutoff: pd.Timestamp) -> pd.DataFrame:
    if frame.empty:
        return frame
    aliases = {"asset": "asset_id", "amount": "amount_tokens", "start_at": "event_time_start", "end_at": "event_time_end", "status": "event_status"}
    frame = frame.rename(columns={source: target for source, target in aliases.items() if source in frame and target not in frame})
    required = {"asset_id", "event_time_start"}
    if not required.issubset(frame.columns):
        return pd.DataFrame()
    for name in ("event_time_start", "event_time_end", "known_at", "valid_from", "valid_to"):
        if name in frame:
            frame[name] = pd.to_datetime(frame[name], utc=True, errors="coerce")
    frame = frame.loc[frame["asset_id"].astype(str) == asset_id]
    if "known_at" in frame:
        frame = frame.loc[frame["known_at"].isna() | (frame["known_at"] <= cutoff)]
    if "valid_from" in frame:
        frame = frame.loc[frame["valid_from"].isna() | (frame["valid_from"] <= cutoff)]
    if "valid_to" in frame:
        frame = frame.loc[frame["valid_to"].isna() | (frame["valid_to"] > cutoff)]
    if "canonical_event_id" in frame:
        sort = "known_at" if "known_at" in frame else "event_time_start"
        frame = frame.sort_values(sort, kind="mergesort").groupby("canonical_event_id", as_index=False, sort=True).last()
    frame["event_time_end"] = _column(frame, "event_time_end", frame["event_time_start"] + pd.Timedelta(seconds=1)).fillna(frame["event_time_start"] + pd.Timedelta(seconds=1))
    frame["event_status"] = _column(frame, "event_status", "scheduled").fillna("unknown").astype(str)
    frame["circulation_effect"] = _column(frame, "circulation_effect", "potentially_adds").fillna("unknown").astype(str)
    frame["amount_tokens"] = pd.to_numeric(_column(frame, "amount_tokens", np.nan), errors="coerce")
    return frame.loc[frame["event_time_start"].notna()].sort_values("event_time_start", kind="mergesort")


def _normalize_emissions(frame: pd.DataFrame, asset_id: str, cutoff: datetime | pd.Timestamp) -> pd.DataFrame:
    aliases = {"asset": "asset_id", "start_at": "interval_start", "end_at": "interval_end", "net_issuance": "net_issued_tokens"}
    frame = frame.rename(columns={source: target for source, target in aliases.items() if source in frame and target not in frame})
    if not {"asset_id", "interval_start", "interval_end"}.issubset(frame.columns):
        return pd.DataFrame()
    for name in ("interval_start", "interval_end", "known_at"):
        if name in frame:
            frame[name] = pd.to_datetime(frame[name], utc=True, errors="coerce")
    frame = frame.loc[(frame["asset_id"].astype(str) == asset_id) & (frame["interval_end"] <= _utc(cutoff))]
    if "known_at" in frame:
        frame = frame.loc[frame["known_at"].isna() | (frame["known_at"] <= _utc(cutoff))]
    if "is_final" in frame:
        frame = frame.loc[frame["is_final"].fillna(True).astype(bool)]
    return frame


def _normalize_flows(frame: pd.DataFrame, asset_id: str, cutoff: datetime | pd.Timestamp) -> pd.DataFrame:
    aliases = {"asset": "asset_id", "start_at": "bucket_start", "end_at": "bucket_end", "inflow": "inflow_tokens", "outflow": "outflow_tokens", "netflow": "netflow_tokens"}
    frame = frame.rename(columns={source: target for source, target in aliases.items() if source in frame and target not in frame})
    if not {"asset_id", "bucket_end"}.issubset(frame.columns):
        return pd.DataFrame()
    for name in ("bucket_start", "bucket_end", "known_at"):
        if name in frame:
            frame[name] = pd.to_datetime(frame[name], utc=True, errors="coerce")
    frame = frame.loc[(frame["asset_id"].astype(str) == asset_id) & (frame["bucket_end"] <= _utc(cutoff))]
    if "known_at" in frame:
        frame = frame.loc[frame["known_at"].isna() | (frame["known_at"] <= _utc(cutoff))]
    if "is_final" in frame:
        frame = frame.loc[frame["is_final"].fillna(True).astype(bool)]
    frame["inflow_tokens"] = pd.to_numeric(_column(frame, "inflow_tokens", 0.0), errors="coerce").fillna(0.0)
    frame["outflow_tokens"] = pd.to_numeric(_column(frame, "outflow_tokens", 0.0), errors="coerce").fillna(0.0)
    frame["label_coverage"] = pd.to_numeric(_column(frame, "label_coverage", 1.0), errors="coerce").fillna(0.0)
    frame["transfer_coverage"] = pd.to_numeric(_column(frame, "transfer_coverage", 1.0), errors="coerce").fillna(0.0)
    return frame


def _unavailable(reason: str, *, asset_id: str | None = None) -> SupplyPressureFeatures:
    return SupplyPressureFeatures({"pressure_state": "insufficient_supply_evidence", "circulating_supply": None}, (reason,), "unavailable_v1", 0.0, 0.0, 0.0, 0.0, asset_id, ())


def _event_time(event: Mapping[str, Any], *names: str) -> pd.Timestamp | None:
    for name in names:
        if event.get(name) is not None:
            return _utc(event[name])
    return None


def _overlap_fraction(left_start: pd.Timestamp, left_end: pd.Timestamp, right_start: pd.Timestamp, right_end: pd.Timestamp) -> float:
    duration = max((left_end - left_start).total_seconds(), 1.0)
    overlap = max(0.0, (min(left_end, right_end) - max(left_start, right_start)).total_seconds())
    return overlap / duration


def _ratio(value: float | None, denominator: float) -> float | None:
    return float(value / denominator) if value is not None and denominator > 0 else None


def _annualized(net: float | None, circulating: float, seconds: float | None) -> float | None:
    if net is None or seconds is None or seconds < 7 * 86400 or circulating <= 0:
        return None
    return float(net / circulating * 31_557_600 / seconds)


def _linear_freshness(age: float, soft: float, hard: float) -> float:
    if age <= soft:
        return 1.0
    if age >= hard:
        return 0.0
    return float((hard - age) / (hard - soft))


def _event_summary(row: pd.Series, circulating: float) -> Mapping[str, Any]:
    return {
        "event_id": _json_value(row.get("canonical_event_id", row.get("event_revision_id"))),
        "window_start": _json_value(row["event_time_start"]), "window_end": _json_value(row["event_time_end"]),
        "amount_tokens": _number(row.get("amount_tokens")), "ratio_of_circulating": _ratio(_number(row.get("amount_tokens")), circulating),
        "status": str(row.get("event_status", "unknown")), "schedule_confidence": _number(row.get("schedule_confidence", 1.0)),
    }


def _as_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy(deep=True)
    if isinstance(value, Mapping):
        return pd.DataFrame([dict(value)])
    if isinstance(value, (tuple, list)):
        return pd.DataFrame(list(value))
    rows = getattr(value, "rows", None)
    return pd.DataFrame(list(rows)) if isinstance(rows, (tuple, list)) else pd.DataFrame()


def _column(frame: pd.DataFrame, name: str, default: Any) -> pd.Series:
    return frame[name] if name in frame else pd.Series(default, index=frame.index)


def _utc(value: datetime | pd.Timestamp) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _number(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if np.isfinite(result) else None


def _json_value(value: Any) -> Any:
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        return value.item()
    return value


compute_supply_pressure = build_supply_pressure_features
