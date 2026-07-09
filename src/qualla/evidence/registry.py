from __future__ import annotations

import hashlib
import importlib
import math
from collections.abc import Iterator, Mapping as MappingABC, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping

from .contracts import (
    CalibrationStatus,
    EVIDENCE_FINDING_SCHEMA_VERSION,
    EvidenceContext,
    EvidenceFinding,
    EvidenceVerdict,
    FindingStatus,
)
from .policies import finalize_finding


REGISTRY_VERSION = "registry-v1"


class RegistryConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class ModuleDescriptor:
    module_id: str
    module_name: str
    import_path: str
    factory_name: str
    correlation_group: str
    required_capabilities: frozenset[str]
    optional_capabilities: frozenset[str]
    default_enabled: bool
    module_cap: float
    priority: int
    applicable_sides: frozenset[str]
    applicable_venues: frozenset[str]

    def __post_init__(self) -> None:
        for field_name in (
            "module_id",
            "module_name",
            "import_path",
            "factory_name",
            "correlation_group",
        ):
            if not getattr(self, field_name):
                raise ValueError(f"{field_name} is required")
        object.__setattr__(
            self,
            "required_capabilities",
            frozenset(str(item) for item in self.required_capabilities),
        )
        object.__setattr__(
            self,
            "optional_capabilities",
            frozenset(str(item) for item in self.optional_capabilities),
        )
        if self.required_capabilities & self.optional_capabilities:
            raise ValueError("required and optional capabilities must not overlap")
        if isinstance(self.module_cap, bool) or not isinstance(self.module_cap, (int, float)):
            raise TypeError("module_cap must be numeric")
        module_cap = float(self.module_cap)
        if not math.isfinite(module_cap) or module_cap < 0:
            raise ValueError("module_cap must be finite and non-negative")
        object.__setattr__(self, "module_cap", module_cap)
        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise TypeError("priority must be an integer")
        sides = frozenset(str(item) for item in self.applicable_sides)
        if not sides.issubset({"long", "short"}):
            raise ValueError("applicable_sides may contain only 'long' and 'short'")
        object.__setattr__(self, "applicable_sides", sides)
        object.__setattr__(
            self,
            "applicable_venues",
            frozenset(str(item) for item in self.applicable_venues),
        )


@dataclass(frozen=True)
class RegistryDiagnostic:
    module_id: str
    code: str
    detail: str


@dataclass(frozen=True)
class RegistryExecution(Sequence[EvidenceFinding]):
    findings: tuple[EvidenceFinding, ...]
    eligible_descriptors: tuple[ModuleDescriptor, ...]
    diagnostics: tuple[RegistryDiagnostic, ...] = ()

    def __iter__(self) -> Iterator[EvidenceFinding]:
        return iter(self.findings)

    def __len__(self) -> int:
        return len(self.findings)

    def __getitem__(self, index: int | slice) -> EvidenceFinding | tuple[EvidenceFinding, ...]:
        return self.findings[index]


Factory = Callable[..., Any]


class EvidenceRegistry:
    def __init__(
        self,
        descriptors: Iterable[ModuleDescriptor] = (),
        *,
        version: str = REGISTRY_VERSION,
        factories: Mapping[str, Factory | Any] | None = None,
    ) -> None:
        self.version = version
        self._descriptors: dict[str, ModuleDescriptor] = {}
        self._factories: dict[str, Factory | Any] = dict(factories or {})
        for descriptor in descriptors:
            self.register(descriptor)
        unknown_factories = set(self._factories) - set(self._descriptors)
        if unknown_factories:
            unknown = ", ".join(sorted(unknown_factories))
            raise RegistryConfigurationError(f"factory overrides reference unknown modules: {unknown}")

    @property
    def descriptors(self) -> tuple[ModuleDescriptor, ...]:
        return tuple(sorted(self._descriptors.values(), key=lambda item: (item.priority, item.module_id)))

    @property
    def module_caps(self) -> Mapping[str, float]:
        return MappingProxyType(
            {descriptor.module_id: descriptor.module_cap for descriptor in self.descriptors}
        )

    def descriptor(self, module_id: str) -> ModuleDescriptor:
        try:
            return self._descriptors[module_id]
        except KeyError as exc:
            raise RegistryConfigurationError(f"unknown module_id: {module_id}") from exc

    def register(
        self,
        descriptor: ModuleDescriptor | None = None,
        *,
        factory: Factory | Any | None = None,
        module_id: str | None = None,
        module_name: str | None = None,
        import_path: str | None = None,
        factory_name: str | None = None,
        correlation_group: str = "uncorrelated",
        required_capabilities: Iterable[str] = (),
        optional_capabilities: Iterable[str] = (),
        default_enabled: bool = True,
        module_cap: float = 0.70,
        priority: int = 100,
        applicable_sides: Iterable[str] = ("long", "short"),
        applicable_venues: Iterable[str] = (),
    ) -> ModuleDescriptor:
        if descriptor is None:
            if module_id is None:
                raise TypeError("module_id is required")
            if factory is not None:
                inferred_import_path = getattr(factory, "__module__", "")
                inferred_factory_name = getattr(factory, "__name__", factory.__class__.__name__)
            else:
                inferred_import_path = ""
                inferred_factory_name = ""
            descriptor = ModuleDescriptor(
                module_id=module_id,
                module_name=module_name or module_id,
                import_path=import_path or inferred_import_path,
                factory_name=factory_name or inferred_factory_name,
                correlation_group=correlation_group,
                required_capabilities=frozenset(required_capabilities),
                optional_capabilities=frozenset(optional_capabilities),
                default_enabled=default_enabled,
                module_cap=module_cap,
                priority=priority,
                applicable_sides=frozenset(applicable_sides),
                applicable_venues=frozenset(applicable_venues),
            )
        elif any(
            value is not None
            for value in (module_id, module_name, import_path, factory_name)
        ):
            raise TypeError("descriptor cannot be combined with descriptor field overrides")

        if descriptor.module_id in self._descriptors:
            raise RegistryConfigurationError(f"duplicate module_id: {descriptor.module_id}")
        self._descriptors[descriptor.module_id] = descriptor
        if factory is not None:
            self._factories[descriptor.module_id] = factory
        return descriptor

    def execute(
        self,
        context: EvidenceContext,
        *,
        enabled: Mapping[str, bool] | Iterable[str] | None = None,
        factory_kwargs: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> RegistryExecution:
        enabled_ids = self._resolve_enabled(enabled)
        kwargs_by_module = factory_kwargs or {}
        unknown_kwargs = set(kwargs_by_module) - set(self._descriptors)
        if unknown_kwargs:
            unknown = ", ".join(sorted(unknown_kwargs))
            raise RegistryConfigurationError(f"factory kwargs reference unknown modules: {unknown}")

        findings: list[EvidenceFinding] = []
        eligible: list[ModuleDescriptor] = []
        diagnostics: list[RegistryDiagnostic] = []

        for descriptor in self.descriptors:
            if descriptor.module_id not in enabled_ids:
                diagnostics.append(
                    RegistryDiagnostic(descriptor.module_id, "disabled", "module is disabled")
                )
                continue
            if not self._is_applicable(descriptor, context):
                diagnostics.append(
                    RegistryDiagnostic(
                        descriptor.module_id,
                        "inapplicable",
                        "module does not apply to the setup side or venue",
                    )
                )
                continue

            eligible.append(descriptor)
            missing_capabilities = descriptor.required_capabilities - context.capabilities
            if missing_capabilities:
                findings.append(
                    _synthetic_unavailable(
                        descriptor,
                        context,
                        missing_capabilities,
                    )
                )
                continue

            try:
                factory = self._load_factory(descriptor)
            except Exception as exc:
                findings.append(
                    _synthetic_error(descriptor, context, "import", exc)
                )
                continue

            try:
                if callable(factory):
                    module = factory(**dict(kwargs_by_module.get(descriptor.module_id, {})))
                else:
                    module = factory
                if not hasattr(module, "evaluate"):
                    raise TypeError("module factory did not produce an evaluator")
            except Exception as exc:
                findings.append(
                    _synthetic_error(descriptor, context, "construction", exc)
                )
                continue

            try:
                finding = module.evaluate(context)
                if not isinstance(finding, EvidenceFinding):
                    raise TypeError("evaluate() must return EvidenceFinding")
                if finding.module_id != descriptor.module_id:
                    raise ValueError("finding module_id does not match its descriptor")
                finding = replace(
                    finding,
                    module_name=descriptor.module_name,
                    correlation_group=descriptor.correlation_group,
                )
                findings.append(
                    finalize_finding(
                        finding,
                        descriptor.module_cap,
                        artifact_released=(
                            finding.calibration_status
                            == CalibrationStatus.WALK_FORWARD_CALIBRATED
                        ),
                    )
                )
            except Exception as exc:
                findings.append(
                    _synthetic_error(descriptor, context, "evaluation", exc)
                )

        return RegistryExecution(
            findings=tuple(findings),
            eligible_descriptors=tuple(eligible),
            diagnostics=tuple(diagnostics),
        )

    run = execute
    evaluate = execute

    def _resolve_enabled(
        self,
        enabled: Mapping[str, bool] | Iterable[str] | None,
    ) -> frozenset[str]:
        known = set(self._descriptors)
        if enabled is None:
            return frozenset(
                descriptor.module_id
                for descriptor in self._descriptors.values()
                if descriptor.default_enabled
            )
        if isinstance(enabled, MappingABC):
            unknown = set(enabled) - known
            if unknown:
                names = ", ".join(sorted(unknown))
                raise RegistryConfigurationError(f"unknown configured module IDs: {names}")
            return frozenset(
                descriptor.module_id
                for descriptor in self._descriptors.values()
                if bool(enabled.get(descriptor.module_id, descriptor.default_enabled))
            )
        explicit = frozenset(str(item) for item in enabled)
        unknown = explicit - known
        if unknown:
            names = ", ".join(sorted(unknown))
            raise RegistryConfigurationError(f"unknown configured module IDs: {names}")
        return explicit

    def _load_factory(self, descriptor: ModuleDescriptor) -> Factory | Any:
        if descriptor.module_id in self._factories:
            return self._factories[descriptor.module_id]
        module = importlib.import_module(descriptor.import_path)
        return getattr(module, descriptor.factory_name)

    @staticmethod
    def _is_applicable(descriptor: ModuleDescriptor, context: EvidenceContext) -> bool:
        side_applies = (
            not descriptor.applicable_sides
            or context.setup_side in descriptor.applicable_sides
        )
        venue_applies = (
            not descriptor.applicable_venues
            or context.venue in descriptor.applicable_venues
        )
        return side_applies and venue_applies


def _synthetic_unavailable(
    descriptor: ModuleDescriptor,
    context: EvidenceContext,
    missing_capabilities: Iterable[str],
) -> EvidenceFinding:
    reasons = tuple(
        f"capability:{capability}" for capability in sorted(missing_capabilities)
    )
    finding = _synthetic_finding(
        descriptor,
        context,
        status=FindingStatus.UNAVAILABLE,
        calibration_status=CalibrationStatus.UNSUPPORTED_FEATURE_MASK,
        summary="Required evidence capabilities are unavailable.",
        missing=reasons,
        error_code=None,
        trace_id=None,
    )
    return finalize_finding(finding, descriptor.module_cap)


def _synthetic_error(
    descriptor: ModuleDescriptor,
    context: EvidenceContext,
    phase: str,
    exc: Exception,
) -> EvidenceFinding:
    error_code = f"module_{phase}_error"
    trace_material = f"{descriptor.module_id}|{phase}|{type(exc).__module__}.{type(exc).__qualname__}"
    trace_id = hashlib.sha256(trace_material.encode("utf-8")).hexdigest()[:24]
    finding = _synthetic_finding(
        descriptor,
        context,
        status=FindingStatus.ERROR,
        calibration_status=CalibrationStatus.NOT_APPLICABLE,
        summary=f"Evidence module {phase} failed; the finding is neutral.",
        missing=(f"module:{phase}",),
        error_code=error_code,
        trace_id=trace_id,
    )
    return finalize_finding(finding, descriptor.module_cap)


def _synthetic_finding(
    descriptor: ModuleDescriptor,
    context: EvidenceContext,
    *,
    status: FindingStatus,
    calibration_status: CalibrationStatus,
    summary: str,
    missing: tuple[str, ...],
    error_code: str | None,
    trace_id: str | None,
) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
        module_id=descriptor.module_id,
        module_name=descriptor.module_name,
        correlation_group=descriptor.correlation_group,
        status=status,
        evaluated_at=context.evaluation_at,
        subject=context.symbol,
        verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE,
        failure_score=0.0,
        calibration_status=calibration_status,
        reliability=0.0,
        freshness=0.0,
        confidence=0.0,
        raw_log_likelihood_ratio=0.0,
        log_likelihood_ratio=0.0,
        odds_multiplier=1.0,
        sample_size=0,
        effective_sample_size=0.0,
        source={},
        window={},
        metrics={},
        data_quality={"score": 0.0},
        summary=summary,
        drivers=(),
        contradictions=(),
        missing=missing,
        module_version="unknown",
        feature_version="unknown",
        feature_mask="none",
        calibration_version=None,
        versions={},
        snapshot_id=None,
        input_hash=None,
        error_code=error_code,
        trace_id=trace_id,
    )


BUILTIN_DESCRIPTORS = (
    ModuleDescriptor(
        module_id="nansen.smart_money_perp_flow.v1",
        module_name="Smart Money Perp Flow",
        import_path="qualla.evidence.modules.nansen_smart_money_flow",
        factory_name="NansenSmartMoneyFlowModule",
        correlation_group="smart-money",
        required_capabilities=frozenset({"nansen_smart_money_perp_trades"}),
        optional_capabilities=frozenset(),
        default_enabled=True,
        module_cap=0.55,
        priority=5,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.relative_strength.v1",
        module_name="Hyperliquid Relative Strength",
        import_path="qualla.evidence.modules.hyperliquid_relative_strength",
        factory_name="HyperliquidRelativeStrengthModule",
        correlation_group="market-relative",
        required_capabilities=frozenset({"hyperliquid_finalized_candles"}),
        optional_capabilities=frozenset({"cross_sectional_universe", "eth_benchmark"}),
        default_enabled=True,
        module_cap=0.70,
        priority=10,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.trade_flow_cvd.v1",
        module_name="Hyperliquid Trade Flow, CVD, and Absorption",
        import_path="qualla.evidence.modules.hyperliquid_trade_flow_cvd",
        factory_name="HyperliquidTradeFlowCvdModule",
        correlation_group="venue-flow",
        required_capabilities=frozenset({"hyperliquid_trades"}),
        optional_capabilities=frozenset({"hyperliquid_trade_aggregates_1m"}),
        default_enabled=True,
        module_cap=0.70,
        priority=20,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.positioning.v1",
        module_name="Hyperliquid Positioning",
        import_path="qualla.evidence.modules.hyperliquid_positioning",
        factory_name="HyperliquidPositioningModule",
        correlation_group="derivatives-positioning",
        required_capabilities=frozenset({"hyperliquid_asset_contexts"}),
        optional_capabilities=frozenset({"hyperliquid_funding", "hyperliquid_oi_caps"}),
        default_enabled=True,
        module_cap=0.70,
        priority=30,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.spot_perp_leadership.v1",
        module_name="Hyperliquid Spot-Perp Leadership",
        import_path="qualla.evidence.modules.hyperliquid_spot_perp_leadership",
        factory_name="SpotPerpLeadershipModule",
        correlation_group="venue-flow",
        required_capabilities=frozenset({"hyperliquid_perp_prices"}),
        optional_capabilities=frozenset(
            {
                "hyperliquid_spot_prices",
                "hyperliquid_spot_trades",
                "hyperliquid_perp_trades",
                "external_spot_prices",
                "external_spot_trades",
            }
        ),
        default_enabled=True,
        module_cap=0.60,
        priority=40,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.bounce_quality.v1",
        module_name="Hyperliquid Bounce Quality",
        import_path="qualla.evidence.modules.hyperliquid_bounce_quality",
        factory_name="HyperliquidBounceQualityModule",
        correlation_group="price-structure",
        required_capabilities=frozenset(
            {"hyperliquid_finalized_candles", "setup_bounce_anchor"}
        ),
        optional_capabilities=frozenset(
            {"candle_volume", "long_ma_history", "decline_boundary"}
        ),
        default_enabled=True,
        module_cap=0.60,
        priority=50,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.overhead_supply.v1",
        module_name="Hyperliquid Overhead Supply",
        import_path="qualla.evidence.modules.hyperliquid_overhead_supply",
        factory_name="HyperliquidOverheadSupplyModule",
        correlation_group="price-structure",
        required_capabilities=frozenset(
            {"hyperliquid_finalized_candles", "setup_evaluation_context"}
        ),
        optional_capabilities=frozenset(
            {
                "hyperliquid_trades",
                "persisted_setup_anchors",
                "persisted_price_structure_levels",
                "lower_interval_candles",
            }
        ),
        default_enabled=True,
        module_cap=0.70,
        priority=60,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.sector_breadth.v1",
        module_name="Hyperliquid Sector Breadth",
        import_path="qualla.evidence.modules.hyperliquid_sector_breadth",
        factory_name="HyperliquidSectorBreadthModule",
        correlation_group="market-relative",
        required_capabilities=frozenset(
            {
                "hyperliquid_finalized_candles",
                "hyperliquid_instrument_snapshots",
                "point_in_time_sector_taxonomy",
            }
        ),
        optional_capabilities=frozenset(
            {"setup_bounce_anchor", "taxonomy_hierarchy", "lagged_notional_weights"}
        ),
        default_enabled=True,
        module_cap=0.60,
        priority=70,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.participation_health.v1",
        module_name="Hyperliquid Participation Health",
        import_path="qualla.evidence.modules.hyperliquid_participation_health",
        factory_name="HyperliquidParticipationHealthModule",
        correlation_group="participation",
        required_capabilities=frozenset(
            {"hyperliquid_finalized_candles", "setup_evaluation_context"}
        ),
        optional_capabilities=frozenset(
            {
                "hyperliquid_trades",
                "hyperliquid_trade_aggregates_1m",
                "hyperliquid_asset_context_snapshots",
                "setup_bounce_anchor",
            }
        ),
        default_enabled=False,
        module_cap=0.60,
        priority=80,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
    ModuleDescriptor(
        module_id="token.supply_pressure.v1",
        module_name="Token Supply Pressure",
        import_path="qualla.evidence.modules.token_supply_pressure",
        factory_name="TokenSupplyPressureModule",
        correlation_group="supply",
        required_capabilities=frozenset({"setup_evaluation_context"}),
        optional_capabilities=frozenset(
            {
                "token_identity_mapping",
                "circulating_supply_snapshots",
                "token_supply_events",
                "token_emission_observations",
                "exchange_flow_buckets",
            }
        ),
        default_enabled=False,
        module_cap=0.50,
        priority=90,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset(),
    ),
    ModuleDescriptor(
        module_id="hyperliquid.orderbook_liquidity.v1",
        module_name="Hyperliquid Order-book Liquidity",
        import_path="qualla.evidence.modules.hyperliquid_orderbook_liquidity",
        factory_name="HyperliquidOrderbookLiquidityModule",
        correlation_group="microstructure",
        required_capabilities=frozenset(
            {
                "hyperliquid_l2_snapshots",
                "hyperliquid_book_coverage",
                "point_in_time_instrument_metadata",
            }
        ),
        optional_capabilities=frozenset(
            {
                "hyperliquid_bbo_updates",
                "hyperliquid_trades",
                "setup_bounce_anchor",
                "strategy_order_notional",
                "hyperliquid_l2_archive",
            }
        ),
        default_enabled=False,
        module_cap=0.50,
        priority=100,
        applicable_sides=frozenset({"long", "short"}),
        applicable_venues=frozenset({"hyperliquid"}),
    ),
)


def default_registry(
    *,
    factories: Mapping[str, Factory | Any] | None = None,
) -> EvidenceRegistry:
    return EvidenceRegistry(
        BUILTIN_DESCRIPTORS,
        version=REGISTRY_VERSION,
        factories=factories,
    )


ModuleRegistry = EvidenceRegistry
RegistryExecutionResult = RegistryExecution


__all__ = [
    "BUILTIN_DESCRIPTORS",
    "EvidenceRegistry",
    "ModuleDescriptor",
    "ModuleRegistry",
    "REGISTRY_VERSION",
    "RegistryConfigurationError",
    "RegistryDiagnostic",
    "RegistryExecution",
    "RegistryExecutionResult",
    "default_registry",
]
