from __future__ import annotations

import hashlib
from dataclasses import fields, is_dataclass
from typing import Any, Iterable, Mapping

from .serialization import canonical_bytes, to_jsonable


DEFAULT_AUDIT_FIELDS = frozenset(
    {
        "created_at",
        "trace_id",
        "storage_id",
        "storage_created_at",
        "persisted_at",
        "updated_at",
    }
)


def canonical_hash(value: Any, algorithm: str = "sha256") -> str:
    try:
        digest = hashlib.new(algorithm)
    except ValueError as exc:
        raise ValueError(f"unsupported hash algorithm: {algorithm}") from exc
    digest.update(canonical_bytes(value))
    return digest.hexdigest()


def _remove_fields(value: Any, excluded: frozenset[str]) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: _remove_fields(getattr(value, field.name), excluded)
            for field in fields(value)
            if field.name not in excluded
        }
    if isinstance(value, Mapping):
        return {
            key: _remove_fields(item, excluded)
            for key, item in value.items()
            if key not in excluded
        }
    if isinstance(value, (tuple, list)):
        return tuple(_remove_fields(item, excluded) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_remove_fields(item, excluded) for item in value)
    return value


def decision_hash(
    value: Any,
    *,
    excluded_fields: Iterable[str] = DEFAULT_AUDIT_FIELDS,
    algorithm: str = "sha256",
) -> str:
    excluded = frozenset(excluded_fields)
    return canonical_hash(_remove_fields(value, excluded), algorithm=algorithm)


def hash_input(value: Any) -> str:
    return canonical_hash(value)


def hash_artifact(value: Any) -> str:
    return canonical_hash(value)


def canonical_payload(value: Any) -> Any:
    return to_jsonable(value)


canonical_decision_hash = decision_hash


__all__ = [
    "DEFAULT_AUDIT_FIELDS",
    "canonical_hash",
    "canonical_decision_hash",
    "canonical_payload",
    "decision_hash",
    "hash_artifact",
    "hash_input",
]
