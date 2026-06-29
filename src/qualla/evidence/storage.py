from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from contextlib import contextmanager
from dataclasses import fields, is_dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence


UTC = timezone.utc
DEFAULT_EVIDENCE_DB = Path("data/evidence/evidence.sqlite3")
_AUDIT_HASH_EXCLUSIONS = frozenset(
    {
        "created_at",
        "persisted_at",
        "storage_created_at",
        "storage_id",
        "trace_id",
        "updated_at",
    }
)
_CONTEXT_REPOSITORY_FIELDS = frozenset(
    {"market_data", "instruments", "taxonomy", "calibrations", "collector_health"}
)


class EvidenceStorageError(RuntimeError):
    pass


class EvidenceStorageUnavailable(EvidenceStorageError):
    pass


class ImmutableEnvelopeConflict(EvidenceStorageError):
    pass


class EvidenceIntegrityError(EvidenceStorageError):
    pass


def utc_epoch_ms(value: datetime) -> int:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    if value.utcoffset() != UTC.utcoffset(value):
        raise ValueError("timestamp must be UTC")
    return int(round(value.astimezone(UTC).timestamp() * 1000))


def datetime_from_epoch_ms(value: int) -> datetime:
    return datetime.fromtimestamp(value / 1000, tz=UTC)


def canonical_json(value: Any) -> str:
    return json.dumps(
        _jsonable(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def canonical_hash(value: Any) -> str:
    decision_value = _without_audit_fields(_jsonable(value))
    encoded = json.dumps(
        decision_value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("NaN and Infinity are not valid evidence JSON")
        return value
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("non-finite Decimal is not valid evidence JSON")
        normalized = value.normalize()
        return "0" if normalized == 0 else format(normalized, "f")
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("evidence timestamps must be timezone-aware")
        if value.utcoffset() != UTC.utcoffset(value):
            raise ValueError("evidence timestamps must be UTC")
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Enum):
        return _jsonable(value.value)
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        result: dict[str, Any] = {}
        for item in fields(value):
            if item.name in _CONTEXT_REPOSITORY_FIELDS:
                continue
            result[item.name] = _jsonable(getattr(value, item.name))
        return result
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("evidence JSON mapping keys must be strings")
            result[key] = _jsonable(item)
        return result
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    if isinstance(value, (set, frozenset)):
        converted = [_jsonable(item) for item in value]
        return sorted(converted, key=lambda item: canonical_json(item))
    if hasattr(value, "item") and callable(value.item):
        return _jsonable(value.item())
    raise TypeError(f"unsupported evidence JSON value: {type(value).__name__}")


def _without_audit_fields(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _without_audit_fields(item)
            for key, item in value.items()
            if key not in _AUDIT_HASH_EXCLUSIONS
        }
    if isinstance(value, list):
        return [_without_audit_fields(item) for item in value]
    return value


def _payload_mapping(value: Any) -> dict[str, Any]:
    payload = _jsonable(value)
    if not isinstance(payload, dict):
        raise TypeError("immutable evidence envelopes must be JSON objects")
    return payload


def _field(payload: Mapping[str, Any], name: str, default: Any = None) -> Any:
    value = payload.get(name, default)
    if value is None and default is None:
        raise ValueError(f"{name} is required")
    return value


def _timestamp_ms(payload: Mapping[str, Any], name: str) -> int:
    value = _field(payload, name)
    return _coerce_timestamp_ms(value)


def _coerce_timestamp_ms(value: Any) -> int:
    if isinstance(value, datetime):
        return utc_epoch_ms(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value)
    if not isinstance(value, str):
        raise TypeError("value must be a timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return utc_epoch_ms(parsed)


_MIGRATIONS: tuple[tuple[int, str], ...] = (
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS evidence_schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at_ms INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS evidence_contexts (
            setup_id TEXT NOT NULL,
            evaluation_at_ms INTEGER NOT NULL,
            data_mode TEXT NOT NULL,
            revision INTEGER NOT NULL,
            schema_version TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            PRIMARY KEY (setup_id, evaluation_at_ms, data_mode, revision)
        );

        CREATE TABLE IF NOT EXISTS evidence_feature_snapshots (
            setup_id TEXT NOT NULL,
            module_id TEXT NOT NULL,
            module_version TEXT NOT NULL,
            feature_version TEXT NOT NULL,
            feature_mask TEXT NOT NULL,
            evaluation_at_ms INTEGER NOT NULL,
            data_mode TEXT NOT NULL,
            revision INTEGER NOT NULL,
            snapshot_id TEXT,
            input_hash TEXT,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            PRIMARY KEY (
                setup_id, module_id, module_version, feature_version,
                feature_mask, evaluation_at_ms, data_mode, revision
            )
        );

        CREATE TABLE IF NOT EXISTS calibration_artifacts (
            artifact_id TEXT PRIMARY KEY,
            artifact_type TEXT NOT NULL,
            module_id TEXT,
            calibration_version TEXT,
            published_at_ms INTEGER,
            publication_status TEXT NOT NULL,
            revoked_at_ms INTEGER,
            compatibility_json TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS calibration_releases (
            release_scope TEXT NOT NULL,
            artifact_id TEXT NOT NULL,
            released_at_ms INTEGER NOT NULL,
            approver TEXT NOT NULL,
            artifact_hash TEXT NOT NULL,
            action TEXT NOT NULL,
            PRIMARY KEY (release_scope, released_at_ms, artifact_id, action),
            FOREIGN KEY (artifact_id) REFERENCES calibration_artifacts(artifact_id)
        );

        CREATE TABLE IF NOT EXISTS evidence_findings (
            setup_id TEXT NOT NULL,
            module_id TEXT NOT NULL,
            evaluation_at_ms INTEGER NOT NULL,
            module_version TEXT NOT NULL,
            feature_version TEXT NOT NULL,
            feature_mask TEXT NOT NULL,
            revision INTEGER NOT NULL,
            schema_version TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            PRIMARY KEY (
                setup_id, module_id, evaluation_at_ms,
                module_version, feature_version, feature_mask, revision
            )
        );

        CREATE TABLE IF NOT EXISTS evidence_ratings (
            setup_id TEXT NOT NULL,
            evaluation_at_ms INTEGER NOT NULL,
            rating_policy_version TEXT NOT NULL,
            base_calibration_version_key TEXT NOT NULL,
            registry_version TEXT NOT NULL,
            rating_id TEXT NOT NULL,
            schema_version TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            PRIMARY KEY (
                setup_id, evaluation_at_ms, rating_policy_version,
                base_calibration_version_key, registry_version
            ),
            UNIQUE (rating_id)
        );

        CREATE TABLE IF NOT EXISTS evidence_group_adjustments (
            rating_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            adjustment REAL NOT NULL,
            payload_json TEXT NOT NULL,
            PRIMARY KEY (rating_id, group_id),
            FOREIGN KEY (rating_id) REFERENCES evidence_ratings(rating_id)
        );

        CREATE TABLE IF NOT EXISTS evidence_evaluation_runs (
            run_id TEXT PRIMARY KEY,
            setup_id TEXT NOT NULL,
            evaluation_at_ms INTEGER NOT NULL,
            status TEXT NOT NULL,
            registry_version TEXT,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS evidence_source_health (
            source_id TEXT NOT NULL,
            observed_at_ms INTEGER NOT NULL,
            status TEXT NOT NULL,
            capabilities_json TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            PRIMARY KEY (source_id, observed_at_ms)
        );

        CREATE TABLE IF NOT EXISTS evidence_market_rows (
            dataset TEXT NOT NULL,
            source_id TEXT NOT NULL,
            venue TEXT NOT NULL,
            dex TEXT NOT NULL,
            symbol TEXT NOT NULL,
            interval TEXT NOT NULL,
            event_at_ms INTEGER NOT NULL,
            available_at_ms INTEGER NOT NULL,
            row_key TEXT NOT NULL,
            parser_version TEXT,
            source_version TEXT,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            PRIMARY KEY (dataset, source_id, row_key)
        );

        CREATE INDEX IF NOT EXISTS idx_evidence_market_rows_query
        ON evidence_market_rows (
            dataset, venue, dex, symbol, interval, event_at_ms, available_at_ms
        );

        CREATE TABLE IF NOT EXISTS evidence_instrument_snapshots (
            symbol TEXT NOT NULL,
            venue TEXT NOT NULL,
            dex TEXT NOT NULL,
            observed_at_ms INTEGER NOT NULL,
            available_at_ms INTEGER NOT NULL,
            underlying_id TEXT,
            payload_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            created_at_ms INTEGER NOT NULL,
            PRIMARY KEY (symbol, venue, dex, observed_at_ms, available_at_ms)
        );

        CREATE INDEX IF NOT EXISTS idx_evidence_ratings_setup
        ON evidence_ratings (setup_id, evaluation_at_ms DESC, created_at_ms DESC);

        CREATE INDEX IF NOT EXISTS idx_evidence_findings_setup
        ON evidence_findings (setup_id, evaluation_at_ms DESC, module_id);

        CREATE INDEX IF NOT EXISTS idx_evidence_snapshots_setup
        ON evidence_feature_snapshots (setup_id, module_id, evaluation_at_ms DESC);
        """,
    ),
)


class EvidenceStore:
    def __init__(
        self,
        path: str | Path = DEFAULT_EVIDENCE_DB,
        *,
        migrate: bool = True,
        busy_timeout_ms: int = 5_000,
    ) -> None:
        self.path = Path(path) if str(path) != ":memory:" else Path(":memory:")
        self.busy_timeout_ms = int(busy_timeout_ms)
        self._memory_connection: sqlite3.Connection | None = None
        if str(path) == ":memory:":
            self._memory_connection = sqlite3.connect(":memory:")
            self._configure(self._memory_connection, writable=True)
        if migrate:
            self.initialize()

    @contextmanager
    def connection(self, *, read_only: bool = False) -> Iterator[sqlite3.Connection]:
        if self._memory_connection is not None:
            connection = self._memory_connection
            if read_only:
                connection.execute("PRAGMA query_only = ON")
            try:
                yield connection
                if not read_only:
                    connection.commit()
            except sqlite3.Error as exc:
                if not read_only:
                    connection.rollback()
                raise EvidenceStorageError(str(exc)) from exc
            finally:
                if read_only:
                    connection.execute("PRAGMA query_only = OFF")
            return
        if read_only:
            if not self.path.exists():
                raise EvidenceStorageUnavailable(f"evidence storage does not exist: {self.path}")
            connection = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.path)
        try:
            self._configure(connection, writable=not read_only)
            yield connection
            if not read_only:
                connection.commit()
        except sqlite3.Error as exc:
            if not read_only:
                connection.rollback()
            raise EvidenceStorageError(str(exc)) from exc
        finally:
            connection.close()

    def _configure(self, connection: sqlite3.Connection, *, writable: bool) -> None:
        connection.row_factory = sqlite3.Row
        connection.execute(f"PRAGMA busy_timeout = {self.busy_timeout_ms}")
        connection.execute("PRAGMA foreign_keys = ON")
        if writable:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
        else:
            connection.execute("PRAGMA query_only = ON")

    def initialize(self) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS evidence_schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at_ms INTEGER NOT NULL
                )
                """
            )
            applied = {
                int(row["version"])
                for row in connection.execute(
                    "SELECT version FROM evidence_schema_migrations"
                ).fetchall()
            }
            for version, script in _MIGRATIONS:
                if version in applied:
                    continue
                connection.executescript(script)
                connection.execute(
                    "INSERT INTO evidence_schema_migrations(version, applied_at_ms) VALUES (?, ?)",
                    (version, utc_epoch_ms(datetime.now(UTC))),
                )

    def close(self) -> None:
        if self._memory_connection is not None:
            self._memory_connection.close()
            self._memory_connection = None

    def __enter__(self) -> "EvidenceStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def schema_versions(self) -> tuple[int, ...]:
        with self.connection(read_only=True) as connection:
            rows = connection.execute(
                "SELECT version FROM evidence_schema_migrations ORDER BY version"
            ).fetchall()
        return tuple(int(row["version"]) for row in rows)

    def put_context(self, context: Any, *, revision: int = 0) -> str:
        payload = _payload_mapping(context)
        identity = {
            "setup_id": str(_field(payload, "setup_id")),
            "evaluation_at_ms": _timestamp_ms(payload, "evaluation_at"),
            "data_mode": str(getattr(_field(payload, "data_mode"), "value", _field(payload, "data_mode"))),
            "revision": int(revision),
        }
        return self._insert_immutable(
            "evidence_contexts",
            identity,
            payload,
            {"schema_version": str(_field(payload, "schema_version"))},
        )

    persist_context = put_context

    def get_context(
        self,
        setup_id: str,
        *,
        evaluation_at: datetime | None = None,
        data_mode: str | None = None,
        revision: int | None = None,
    ) -> dict[str, Any] | None:
        clauses = ["setup_id = ?"]
        values: list[Any] = [setup_id]
        if evaluation_at is not None:
            clauses.append("evaluation_at_ms = ?")
            values.append(utc_epoch_ms(evaluation_at))
        if data_mode is not None:
            clauses.append("data_mode = ?")
            values.append(data_mode)
        if revision is not None:
            clauses.append("revision = ?")
            values.append(revision)
        query = (
            "SELECT payload_json FROM evidence_contexts WHERE "
            + " AND ".join(clauses)
            + " ORDER BY evaluation_at_ms DESC, revision DESC LIMIT 1"
        )
        return self._one_payload(query, values)

    load_context = get_context

    def put_feature_snapshot(self, snapshot: Any, *, revision: int | None = None) -> str:
        payload = _payload_mapping(snapshot)
        resolved_revision = int(payload.get("revision", 0) if revision is None else revision)
        identity = {
            "setup_id": str(_field(payload, "setup_id")),
            "module_id": str(_field(payload, "module_id")),
            "module_version": str(_field(payload, "module_version")),
            "feature_version": str(_field(payload, "feature_version")),
            "feature_mask": str(_field(payload, "feature_mask")),
            "evaluation_at_ms": _timestamp_ms(payload, "evaluation_at"),
            "data_mode": str(_field(payload, "data_mode")),
            "revision": resolved_revision,
        }
        return self._insert_immutable(
            "evidence_feature_snapshots",
            identity,
            payload,
            {
                "snapshot_id": payload.get("snapshot_id"),
                "input_hash": payload.get("input_hash"),
            },
        )

    persist_feature_snapshot = put_feature_snapshot
    put_snapshot = put_feature_snapshot

    def get_feature_snapshot(
        self,
        setup_id: str,
        module_id: str,
        *,
        evaluation_at: datetime | None = None,
        revision: int | None = None,
    ) -> dict[str, Any] | None:
        clauses = ["setup_id = ?", "module_id = ?"]
        values: list[Any] = [setup_id, module_id]
        if evaluation_at is not None:
            clauses.append("evaluation_at_ms = ?")
            values.append(utc_epoch_ms(evaluation_at))
        if revision is not None:
            clauses.append("revision = ?")
            values.append(revision)
        query = (
            "SELECT payload_json FROM evidence_feature_snapshots WHERE "
            + " AND ".join(clauses)
            + " ORDER BY evaluation_at_ms DESC, revision DESC, created_at_ms DESC LIMIT 1"
        )
        return self._one_payload(query, values)

    load_feature_snapshot = get_feature_snapshot
    get_snapshot = get_feature_snapshot

    def put_finding(self, setup_id: str, finding: Any, *, revision: int = 0) -> str:
        payload = _payload_mapping(finding)
        identity = {
            "setup_id": setup_id,
            "module_id": str(_field(payload, "module_id")),
            "evaluation_at_ms": _timestamp_ms(payload, "evaluated_at"),
            "module_version": str(_field(payload, "module_version")),
            "feature_version": str(_field(payload, "feature_version")),
            "feature_mask": str(_field(payload, "feature_mask")),
            "revision": int(revision),
        }
        return self._insert_immutable(
            "evidence_findings",
            identity,
            payload,
            {"schema_version": str(_field(payload, "schema_version"))},
        )

    persist_finding = put_finding

    def get_finding(
        self,
        setup_id: str,
        module_id: str,
        *,
        evaluation_at: datetime | None = None,
    ) -> dict[str, Any] | None:
        clauses = ["setup_id = ?", "module_id = ?"]
        values: list[Any] = [setup_id, module_id]
        if evaluation_at is not None:
            clauses.append("evaluation_at_ms = ?")
            values.append(utc_epoch_ms(evaluation_at))
        query = (
            "SELECT payload_json FROM evidence_findings WHERE "
            + " AND ".join(clauses)
            + " ORDER BY evaluation_at_ms DESC, revision DESC, created_at_ms DESC LIMIT 1"
        )
        return self._one_payload(query, values)

    load_finding = get_finding

    def list_findings(
        self,
        setup_id: str,
        *,
        evaluation_at: datetime | None = None,
    ) -> tuple[dict[str, Any], ...]:
        if evaluation_at is None:
            with self.connection(read_only=True) as connection:
                row = connection.execute(
                    "SELECT MAX(evaluation_at_ms) AS value FROM evidence_findings WHERE setup_id = ?",
                    (setup_id,),
                ).fetchone()
            if row is None or row["value"] is None:
                return ()
            evaluation_at_ms = int(row["value"])
        else:
            evaluation_at_ms = utc_epoch_ms(evaluation_at)
        with self.connection(read_only=True) as connection:
            rows = connection.execute(
                """
                SELECT payload_json
                FROM evidence_findings
                WHERE setup_id = ? AND evaluation_at_ms = ?
                ORDER BY module_id, revision DESC, created_at_ms DESC
                """,
                (setup_id, evaluation_at_ms),
            ).fetchall()
        latest: dict[str, dict[str, Any]] = {}
        for row in rows:
            payload = json.loads(row["payload_json"])
            latest.setdefault(str(payload["module_id"]), payload)
        return tuple(latest[module_id] for module_id in sorted(latest))

    def put_rating(self, rating: Any) -> str:
        payload = _payload_mapping(rating)
        identity = {
            "setup_id": str(_field(payload, "setup_id")),
            "evaluation_at_ms": _timestamp_ms(payload, "evaluated_at"),
            "rating_policy_version": str(_field(payload, "rating_policy_version")),
            "base_calibration_version_key": str(payload.get("base_calibration_version") or ""),
            "registry_version": str(_field(payload, "registry_version")),
        }
        payload_hash = self._insert_immutable(
            "evidence_ratings",
            identity,
            payload,
            {
                "rating_id": str(_field(payload, "rating_id")),
                "schema_version": str(_field(payload, "schema_version")),
            },
        )
        adjustments = payload.get("group_adjustments")
        if isinstance(adjustments, Mapping):
            with self.connection() as connection:
                for group_id, adjustment in sorted(adjustments.items()):
                    group_payload = {
                        "rating_id": payload["rating_id"],
                        "group_id": group_id,
                        "adjustment": adjustment,
                    }
                    self._insert_immutable_with_connection(
                        connection,
                        "evidence_group_adjustments",
                        {"rating_id": payload["rating_id"], "group_id": str(group_id)},
                        group_payload,
                        {"adjustment": float(adjustment)},
                        payload_column="payload_json",
                        hash_column=None,
                        created_column=None,
                    )
        findings = payload.get("findings")
        if isinstance(findings, Sequence) and not isinstance(findings, (str, bytes)):
            for finding in findings:
                self.put_finding(str(payload["setup_id"]), finding)
        return payload_hash

    persist_rating = put_rating

    def get_rating(
        self,
        setup_id: str,
        *,
        evaluation_at: datetime | None = None,
        rating_id: str | None = None,
    ) -> dict[str, Any] | None:
        clauses = ["setup_id = ?"]
        values: list[Any] = [setup_id]
        if evaluation_at is not None:
            clauses.append("evaluation_at_ms = ?")
            values.append(utc_epoch_ms(evaluation_at))
        if rating_id is not None:
            clauses.append("rating_id = ?")
            values.append(rating_id)
        query = (
            "SELECT payload_json FROM evidence_ratings WHERE "
            + " AND ".join(clauses)
            + " ORDER BY evaluation_at_ms DESC, created_at_ms DESC LIMIT 1"
        )
        return self._one_payload(query, values)

    load_rating = get_rating
    latest_rating = get_rating

    def list_ratings(self, *, limit: int = 500) -> tuple[dict[str, Any], ...]:
        """Return recent persisted rating envelopes for read-only selection UIs.

        Strategy/subject filtering intentionally happens at the service layer:
        those values are part of immutable JSON envelopes and keeping the SQL
        schema minimal avoids coupling storage migrations to presentation keys.
        """
        bounded_limit = max(1, min(int(limit), 10_000))
        with self.connection(read_only=True) as connection:
            rows = connection.execute(
                """
                SELECT payload_json
                FROM evidence_ratings
                ORDER BY evaluation_at_ms DESC, created_at_ms DESC
                LIMIT ?
                """,
                (bounded_limit,),
            ).fetchall()
        return tuple(json.loads(row["payload_json"]) for row in rows)

    def put_source_health(self, health: Any) -> str:
        payload = _payload_mapping(health)
        source_id = str(_field(payload, "source_id"))
        observed_at_ms = _timestamp_ms(payload, "observed_at")
        capabilities = payload.get("capabilities", [])
        return self._insert_immutable(
            "evidence_source_health",
            {"source_id": source_id, "observed_at_ms": observed_at_ms},
            payload,
            {
                "status": str(_field(payload, "status")),
                "capabilities_json": canonical_json(capabilities),
            },
        )

    def put_calibration_artifact(
        self,
        artifact: Any,
        *,
        artifact_type: str | None = None,
    ) -> str:
        payload = _payload_mapping(artifact)
        resolved_type = artifact_type or str(payload.get("artifact_type") or "module")
        artifact_id = str(
            payload.get("artifact_id")
            or payload.get("calibration_version")
            or payload.get("version")
            or ""
        )
        if not artifact_id:
            raise ValueError("artifact_id or calibration_version is required")
        published_at = payload.get("published_at")
        revoked_at = payload.get("revoked_at")
        compatibility = payload.get("compatibility", {})
        status_value = str(payload.get("status") or "")
        publication_status = str(
            payload.get("publication_status")
            or (
                "production"
                if status_value == "walk_forward_calibrated"
                else "candidate"
            )
        )
        return self._insert_immutable(
            "calibration_artifacts",
            {"artifact_id": artifact_id},
            payload,
            {
                "artifact_type": resolved_type,
                "module_id": payload.get("module_id"),
                "calibration_version": payload.get("calibration_version"),
                "published_at_ms": (
                    _coerce_timestamp_ms(published_at) if published_at is not None else None
                ),
                "publication_status": publication_status,
                "revoked_at_ms": (
                    _coerce_timestamp_ms(revoked_at) if revoked_at is not None else None
                ),
                "compatibility_json": canonical_json(compatibility),
            },
        )

    persist_calibration_artifact = put_calibration_artifact

    def get_calibration_artifact(self, artifact_id: str) -> dict[str, Any] | None:
        return self._one_payload(
            "SELECT payload_json FROM calibration_artifacts WHERE artifact_id = ?",
            (artifact_id,),
        )

    def put_calibration_release(
        self,
        *,
        release_scope: str,
        artifact_id: str,
        released_at: datetime,
        approver: str,
        artifact_hash: str,
        action: str = "publish",
    ) -> None:
        if action not in {"publish", "rollback"}:
            raise ValueError("action must be 'publish' or 'rollback'")
        with self.connection() as connection:
            connection.execute(
                """
                INSERT INTO calibration_releases(
                    release_scope, artifact_id, released_at_ms,
                    approver, artifact_hash, action
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    release_scope,
                    artifact_id,
                    utc_epoch_ms(released_at),
                    approver,
                    artifact_hash,
                    action,
                ),
            )

    def latest_calibration_release(
        self,
        release_scope: str,
        *,
        as_of: datetime | None = None,
    ) -> dict[str, Any] | None:
        clauses = ["release_scope = ?"]
        values: list[Any] = [release_scope]
        if as_of is not None:
            clauses.append("released_at_ms <= ?")
            values.append(utc_epoch_ms(as_of))
        with self.connection(read_only=True) as connection:
            row = connection.execute(
                """
                SELECT release_scope, artifact_id, released_at_ms,
                       approver, artifact_hash, action
                FROM calibration_releases
                WHERE """
                + " AND ".join(clauses)
                + " ORDER BY released_at_ms DESC, rowid DESC LIMIT 1",
                tuple(values),
            ).fetchone()
        if row is None:
            return None
        return {
            "release_scope": row["release_scope"],
            "artifact_id": row["artifact_id"],
            "released_at": datetime_from_epoch_ms(int(row["released_at_ms"])),
            "approver": row["approver"],
            "artifact_hash": row["artifact_hash"],
            "action": row["action"],
        }

    def put_evaluation_run(self, run: Any) -> str:
        payload = _payload_mapping(run)
        return self._insert_immutable(
            "evidence_evaluation_runs",
            {"run_id": str(_field(payload, "run_id"))},
            payload,
            {
                "setup_id": str(_field(payload, "setup_id")),
                "evaluation_at_ms": _timestamp_ms(payload, "evaluation_at"),
                "status": str(_field(payload, "status")),
                "registry_version": payload.get("registry_version"),
            },
        )

    def get_evaluation_run(self, run_id: str) -> dict[str, Any] | None:
        return self._one_payload(
            "SELECT payload_json FROM evidence_evaluation_runs WHERE run_id = ?",
            (run_id,),
        )

    def get_source_health(
        self,
        source_id: str,
        *,
        at: datetime | None = None,
    ) -> dict[str, Any] | None:
        clauses = ["source_id = ?"]
        values: list[Any] = [source_id]
        if at is not None:
            clauses.append("observed_at_ms <= ?")
            values.append(utc_epoch_ms(at))
        query = (
            "SELECT payload_json FROM evidence_source_health WHERE "
            + " AND ".join(clauses)
            + " ORDER BY observed_at_ms DESC LIMIT 1"
        )
        return self._one_payload(query, values)

    def list_source_health(self, *, at: datetime | None = None) -> tuple[dict[str, Any], ...]:
        cutoff = utc_epoch_ms(at) if at is not None else 9_223_372_036_854_775_807
        with self.connection(read_only=True) as connection:
            rows = connection.execute(
                """
                SELECT h.payload_json
                FROM evidence_source_health h
                JOIN (
                    SELECT source_id, MAX(observed_at_ms) AS observed_at_ms
                    FROM evidence_source_health
                    WHERE observed_at_ms <= ?
                    GROUP BY source_id
                ) latest
                  ON latest.source_id = h.source_id
                 AND latest.observed_at_ms = h.observed_at_ms
                ORDER BY h.source_id
                """,
                (cutoff,),
            ).fetchall()
        return tuple(json.loads(row["payload_json"]) for row in rows)

    def put_market_row(
        self,
        dataset: str,
        row: Mapping[str, Any],
        *,
        source_id: str,
        row_key: str,
        symbol: str,
        event_at: datetime,
        available_at: datetime | None = None,
        interval: str = "",
        venue: str = "hyperliquid",
        dex: str = "hyperliquid",
        parser_version: str | None = None,
        source_version: str | None = None,
    ) -> str:
        payload = _payload_mapping(row)
        available = available_at or event_at
        identity = {"dataset": dataset, "source_id": source_id, "row_key": row_key}
        return self._insert_immutable(
            "evidence_market_rows",
            identity,
            payload,
            {
                "venue": venue,
                "dex": dex,
                "symbol": symbol,
                "interval": interval,
                "event_at_ms": utc_epoch_ms(event_at),
                "available_at_ms": utc_epoch_ms(available),
                "parser_version": parser_version,
                "source_version": source_version,
            },
        )

    def put_instrument_snapshot(
        self,
        snapshot: Mapping[str, Any],
        *,
        symbol: str,
        observed_at: datetime,
        available_at: datetime | None = None,
        underlying_id: str | None = None,
        venue: str = "hyperliquid",
        dex: str = "hyperliquid",
    ) -> str:
        payload = _payload_mapping(snapshot)
        available = available_at or observed_at
        identity = {
            "symbol": symbol,
            "venue": venue,
            "dex": dex,
            "observed_at_ms": utc_epoch_ms(observed_at),
            "available_at_ms": utc_epoch_ms(available),
        }
        return self._insert_immutable(
            "evidence_instrument_snapshots",
            identity,
            payload,
            {"underlying_id": underlying_id},
        )

    def _one_payload(self, query: str, values: Sequence[Any]) -> dict[str, Any] | None:
        with self.connection(read_only=True) as connection:
            row = connection.execute(query, tuple(values)).fetchone()
        return None if row is None else json.loads(row["payload_json"])

    def _insert_immutable(
        self,
        table: str,
        identity: Mapping[str, Any],
        payload: Mapping[str, Any],
        extra: Mapping[str, Any],
    ) -> str:
        with self.connection() as connection:
            return self._insert_immutable_with_connection(
                connection,
                table,
                identity,
                payload,
                extra,
            )

    def _insert_immutable_with_connection(
        self,
        connection: sqlite3.Connection,
        table: str,
        identity: Mapping[str, Any],
        payload: Mapping[str, Any],
        extra: Mapping[str, Any],
        *,
        payload_column: str = "payload_json",
        hash_column: str | None = "payload_hash",
        created_column: str | None = "created_at_ms",
    ) -> str:
        payload_json = canonical_json(payload)
        payload_hash = canonical_hash(payload)
        columns = list(identity) + list(extra) + [payload_column]
        values = list(identity.values()) + list(extra.values()) + [payload_json]
        if hash_column is not None:
            columns.append(hash_column)
            values.append(payload_hash)
        if created_column is not None:
            columns.append(created_column)
            values.append(utc_epoch_ms(datetime.now(UTC)))
        placeholders = ", ".join("?" for _ in columns)
        try:
            connection.execute(
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                values,
            )
            return payload_hash
        except sqlite3.IntegrityError as exc:
            clauses = " AND ".join(f"{column} = ?" for column in identity)
            selected = hash_column or payload_column
            row = connection.execute(
                f"SELECT {selected} AS existing FROM {table} WHERE {clauses}",
                tuple(identity.values()),
            ).fetchone()
            if row is None:
                raise EvidenceIntegrityError(str(exc)) from exc
            existing = row["existing"]
            if hash_column is None:
                existing_matches = existing == payload_json
            else:
                existing_matches = existing == payload_hash
            if not existing_matches:
                identity_text = ", ".join(f"{key}={value!r}" for key, value in identity.items())
                raise ImmutableEnvelopeConflict(
                    f"immutable {table} envelope already exists with different content: {identity_text}"
                ) from exc
            return payload_hash


SQLiteEvidenceStore = EvidenceStore
EvidenceSQLiteStore = EvidenceStore
ImmutableEvidenceConflict = ImmutableEnvelopeConflict
