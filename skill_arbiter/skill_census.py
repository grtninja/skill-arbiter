"""Canonical historical skill-census receipts and analytics.

A census receipt is corroborated execution evidence: it proves that Codex
commands successfully opened installed ``SKILL.md`` entrypoints. It is not
silently promoted to a first-class Codex ``skill_invocation`` event, and it does
not count connector actions such as ``GitHub.search``. Those layers remain in
the capability ledger.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
import hashlib
import json
import os
import re
import time
import uuid

SCHEMA = "starframe.skill-census.receipt.v1"
EVENT_SCHEMA = "starframe.skill-census.event.v1"
ANALYTICS_SCHEMA = "starframe.skill-census.analytics.v1"
ALLOWED_TOP_LEVEL_FIELDS = {
    "schema",
    "receipt_id",
    "machine",
    "coverage",
    "scan",
    "outside_current_root",
    "current_root",
    "first_class_skill_invocation_events",
    "explicit_named_owner_activation_requests",
}
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/+@-]{0,159}$")
PRIVATE_PATH_RE = re.compile(r"(?:[A-Za-z]:[\\/]|\\\\|/(?:home|Users)/)", re.I)
SECRET_RE = re.compile(
    r"(?i)(?:api[_-]?key|access[_-]?token|refresh[_-]?token|secret|password|authorization|cookie)\s*[:=]"
)
FIRST_CLASS_STATUSES = {
    "observed",
    "not_available_in_scanned_history",
    "not_observed_with_complete_capture",
}
EVENT_PROVENANCE_FIELDS = {
    "event_id",
    "recorded_at",
    "receipt_id",
    "receipt_sha256",
    "evidence_sha256",
}


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value)).hexdigest()


def _event_evidence_sha256(event: Mapping[str, Any]) -> str:
    """Identify counted evidence independently of receipt/import identity."""

    return _sha256(
        {
            str(key): value
            for key, value in event.items()
            if str(key) not in EVENT_PROVENANCE_FIELDS
        }
    )


def _coverage_interval(
    event: Mapping[str, Any],
) -> tuple[str, datetime, datetime] | None:
    machine = str(event.get("machine") or "")
    coverage = _mapping(event.get("coverage"))
    try:
        started_at = datetime.fromisoformat(
            str(coverage.get("started_at") or "").replace("Z", "+00:00")
        )
        ended_at = datetime.fromisoformat(
            str(coverage.get("ended_at") or "").replace("Z", "+00:00")
        )
    except ValueError:
        return None
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    else:
        started_at = started_at.astimezone(timezone.utc)
    if ended_at.tzinfo is None:
        ended_at = ended_at.replace(tzinfo=timezone.utc)
    else:
        ended_at = ended_at.astimezone(timezone.utc)
    if not machine or ended_at < started_at:
        return None
    return machine, started_at, ended_at


def _coverage_overlaps(
    first: tuple[str, datetime, datetime],
    second: tuple[str, datetime, datetime],
) -> bool:
    """Use half-open coverage windows so adjacent scans remain composable."""

    first_machine, first_start, first_end = first
    second_machine, second_start, second_end = second
    return (
        first_machine == second_machine
        and first_start < second_end
        and second_start < first_end
    )


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _nonnegative_int(value: Any, field: str, errors: list[str]) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        errors.append(f"invalid_nonnegative_integer:{field}")
        return 0
    return value


def _safe_name(value: Any, field: str, errors: list[str]) -> str:
    text = str(value or "").strip()
    if not text or not SAFE_NAME_RE.fullmatch(text):
        errors.append(f"invalid_identifier:{field}")
        return "invalid"
    return text


def _parse_time(value: Any, field: str, errors: list[str]) -> str:
    text = str(value or "").strip()
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"invalid_timestamp:{field}")
        return ""
    return text


def _contains_disallowed_content(value: Any) -> bool:
    if isinstance(value, str):
        return bool(PRIVATE_PATH_RE.search(value) or SECRET_RE.search(value))
    if isinstance(value, Mapping):
        return any(
            _contains_disallowed_content(str(key)) or _contains_disallowed_content(item)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple, set)):
        return any(_contains_disallowed_content(item) for item in value)
    return False


def _command_counts(value: Any, prefix: str, errors: list[str]) -> dict[str, int]:
    record = _mapping(value)
    if not record:
        errors.append(f"missing_object:{prefix}")
    total = _nonnegative_int(record.get("total"), f"{prefix}.total", errors)
    success = _nonnegative_int(record.get("success"), f"{prefix}.success", errors)
    failed = _nonnegative_int(record.get("failed"), f"{prefix}.failed", errors)
    if success + failed != total:
        errors.append(f"command_count_mismatch:{prefix}")
    return {"total": total, "success": success, "failed": failed}


def _frequency_map(value: Any, prefix: str, errors: list[str]) -> dict[str, int]:
    record = _mapping(value)
    if value is not None and not isinstance(value, Mapping):
        errors.append(f"invalid_frequency_map:{prefix}")
        return {}
    result: dict[str, int] = {}
    for raw_name, raw_count in record.items():
        name = _safe_name(raw_name, f"{prefix}.name", errors)
        count = _nonnegative_int(raw_count, f"{prefix}.{name}", errors)
        if name in result:
            errors.append(f"duplicate_frequency_name:{prefix}:{name}")
        result[name] = count
    return dict(sorted(result.items()))


def _validate_frequency(
    counts: Mapping[str, int],
    *,
    declared_total: int,
    declared_names: int,
    prefix: str,
    errors: list[str],
) -> None:
    if counts:
        if sum(counts.values()) != declared_total:
            errors.append(f"{prefix}_frequency_sum_mismatch")
        if len(counts) != declared_names:
            errors.append(f"{prefix}_frequency_name_count_mismatch")
    elif declared_total or declared_names:
        errors.append(f"{prefix}_frequency_map_missing")


def validate_skill_census_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one receipt without echoing raw paths, commands, or secrets."""

    errors: list[str] = []
    if not isinstance(receipt, Mapping):
        return {
            "schema": "starframe.skill-census.validation.v1",
            "ok": False,
            "status": "reconciliation_required",
            "errors": ["receipt_not_object"],
        }
    for field in sorted(set(receipt) - ALLOWED_TOP_LEVEL_FIELDS):
        errors.append(f"unsupported_top_level_field:{field}")
    if _contains_disallowed_content(receipt):
        errors.append("receipt_contains_private_path_or_secret_like_content")
    if receipt.get("schema") != SCHEMA:
        errors.append("schema_invalid")

    receipt_id = _safe_name(receipt.get("receipt_id"), "receipt_id", errors)
    machine = _safe_name(receipt.get("machine"), "machine", errors)
    coverage = _mapping(receipt.get("coverage"))
    started_at = _parse_time(coverage.get("started_at"), "coverage.started_at", errors)
    ended_at = _parse_time(coverage.get("ended_at"), "coverage.ended_at", errors)
    if started_at and ended_at:
        try:
            if datetime.fromisoformat(ended_at.replace("Z", "+00:00")) < datetime.fromisoformat(started_at.replace("Z", "+00:00")):
                errors.append("coverage_interval_reversed")
        except ValueError:
            pass

    scan = _mapping(receipt.get("scan"))
    jsonl_files = _nonnegative_int(scan.get("jsonl_files"), "scan.jsonl_files", errors)
    unique_sessions = _nonnegative_int(scan.get("unique_sessions"), "scan.unique_sessions", errors)
    parse_errors = _nonnegative_int(scan.get("parse_errors"), "scan.parse_errors", errors)
    duplicates = _nonnegative_int(
        scan.get("duplicate_command_identities"),
        "scan.duplicate_command_identities",
        errors,
    )
    non_root_sessions = _nonnegative_int(
        scan.get("non_root_sessions_with_skill_reads"),
        "scan.non_root_sessions_with_skill_reads",
        errors,
    )
    if unique_sessions > jsonl_files:
        errors.append("unique_sessions_exceed_files")
    if non_root_sessions > unique_sessions:
        errors.append("non_root_skill_sessions_exceed_sessions")

    outside = _mapping(receipt.get("outside_current_root"))
    outside_commands = _command_counts(
        outside.get("skill_md_commands"),
        "outside_current_root.skill_md_commands",
        errors,
    )
    outside_groups = _command_counts(
        outside.get("raw_canonical_groups"),
        "outside_current_root.raw_canonical_groups",
        errors,
    )
    outside_raw_refs = _nonnegative_int(
        outside.get("raw_successful_installed_path_references"),
        "outside_current_root.raw_successful_installed_path_references",
        errors,
    )
    outside_raw_names = _nonnegative_int(
        outside.get("raw_unique_labels"),
        "outside_current_root.raw_unique_labels",
        errors,
    )
    outside_raw_frequency = _frequency_map(
        outside.get("raw_per_skill_counts"),
        "outside_current_root.raw_per_skill_counts",
        errors,
    )
    _validate_frequency(
        outside_raw_frequency,
        declared_total=outside_raw_refs,
        declared_names=outside_raw_names,
        prefix="raw",
        errors=errors,
    )
    strict_groups = _command_counts(
        outside.get("strict_currently_resolvable_groups"),
        "outside_current_root.strict_currently_resolvable_groups",
        errors,
    )
    strict_refs = _nonnegative_int(
        outside.get("strict_successful_references"),
        "outside_current_root.strict_successful_references",
        errors,
    )
    strict_names = _nonnegative_int(
        outside.get("strict_unique_skill_names"),
        "outside_current_root.strict_unique_skill_names",
        errors,
    )
    strict_frequency = _frequency_map(
        outside.get("strict_per_skill_counts"),
        "outside_current_root.strict_per_skill_counts",
        errors,
    )
    _validate_frequency(
        strict_frequency,
        declared_total=strict_refs,
        declared_names=strict_names,
        prefix="strict",
        errors=errors,
    )
    unresolved = outside.get("unresolved_historical_labels") or []
    if not isinstance(unresolved, list):
        errors.append("unresolved_historical_labels_not_list")
        unresolved = []
    unresolved_names = sorted(
        {
            _safe_name(name, "outside_current_root.unresolved_historical_labels", errors)
            for name in unresolved
        }
    )

    current = _mapping(receipt.get("current_root"))
    current_commands = _command_counts(
        current.get("skill_md_commands"),
        "current_root.skill_md_commands",
        errors,
    )
    current_groups = _command_counts(
        current.get("raw_canonical_groups"),
        "current_root.raw_canonical_groups",
        errors,
    )
    current_raw_refs = _nonnegative_int(
        current.get("raw_successful_installed_path_references"),
        "current_root.raw_successful_installed_path_references",
        errors,
    )
    current_raw_names = _nonnegative_int(
        current.get("raw_unique_labels"),
        "current_root.raw_unique_labels",
        errors,
    )
    current_frequency = _frequency_map(
        current.get("raw_per_skill_counts"),
        "current_root.raw_per_skill_counts",
        errors,
    )
    _validate_frequency(
        current_frequency,
        declared_total=current_raw_refs,
        declared_names=current_raw_names,
        prefix="current_root_raw",
        errors=errors,
    )

    first_class = _mapping(receipt.get("first_class_skill_invocation_events"))
    first_class_status = str(first_class.get("status") or "").strip()
    if first_class_status not in FIRST_CLASS_STATUSES:
        errors.append("first_class_skill_invocation_status_invalid")
    observed_value = first_class.get("observed_count")
    first_class_exact: int | None
    if first_class_status == "observed":
        first_class_exact = _nonnegative_int(
            observed_value,
            "first_class_skill_invocation_events.observed_count",
            errors,
        )
    else:
        first_class_exact = None
        if observed_value is not None:
            errors.append("first_class_observed_count_must_be_null_when_unavailable")

    owner_activations = _nonnegative_int(
        receipt.get("explicit_named_owner_activation_requests"),
        "explicit_named_owner_activation_requests",
        errors,
    )

    normalized = {
        "schema": SCHEMA,
        "receipt_id": receipt_id,
        "machine": machine,
        "coverage": {"started_at": started_at, "ended_at": ended_at},
        "scan": {
            "jsonl_files": jsonl_files,
            "unique_sessions": unique_sessions,
            "parse_errors": parse_errors,
            "duplicate_command_identities": duplicates,
            "non_root_sessions_with_skill_reads": non_root_sessions,
        },
        "outside_current_root": {
            "skill_md_commands": outside_commands,
            "raw_canonical_groups": outside_groups,
            "raw_successful_installed_path_references": outside_raw_refs,
            "raw_unique_labels": outside_raw_names,
            "raw_per_skill_counts": outside_raw_frequency,
            "strict_currently_resolvable_groups": strict_groups,
            "strict_successful_references": strict_refs,
            "strict_unique_skill_names": strict_names,
            "strict_per_skill_counts": strict_frequency,
            "unresolved_historical_labels": unresolved_names,
        },
        "current_root": {
            "skill_md_commands": current_commands,
            "raw_canonical_groups": current_groups,
            "raw_successful_installed_path_references": current_raw_refs,
            "raw_unique_labels": current_raw_names,
            "raw_per_skill_counts": current_frequency,
        },
        "first_class_skill_invocation_events": {
            "status": first_class_status,
            "observed_count": first_class_exact,
        },
        "explicit_named_owner_activation_requests": owner_activations,
    }
    status = "canonical" if not errors else "reconciliation_required"
    return {
        "schema": "starframe.skill-census.validation.v1",
        "ok": not errors,
        "status": status,
        "errors": sorted(set(errors)),
        "receipt_sha256": _sha256(normalized),
        "receipt_id": receipt_id,
        "machine": machine,
        "coverage": normalized["coverage"],
        "jsonl_files": jsonl_files,
        "unique_sessions": unique_sessions,
        "parse_errors": parse_errors,
        "duplicate_command_identities": duplicates,
        "non_root_sessions_with_skill_reads": non_root_sessions,
        "skill_md_commands": outside_commands,
        "current_root_skill_md_commands": current_commands,
        "outside_raw_successful_references": outside_raw_refs,
        "outside_raw_unique_labels": outside_raw_names,
        "outside_raw_per_skill_counts": outside_raw_frequency,
        "strict_successful_references": strict_refs,
        "strict_unique_skill_names": strict_names,
        "strict_per_skill_counts": strict_frequency,
        "strict_currently_resolvable_groups": strict_groups,
        "unresolved_historical_labels": unresolved_names,
        "current_root_raw_successful_references": current_raw_refs,
        "current_root_raw_unique_labels": current_raw_names,
        "current_root_raw_per_skill_counts": current_frequency,
        "first_class_skill_invocations_exact": first_class_exact,
        "first_class_skill_invocation_evidence_status": first_class_status,
        "explicit_named_owner_activation_requests": owner_activations,
    }


def _lock(path: Path, timeout_seconds: float = 5.0) -> Path:
    lock = path.with_suffix(path.suffix + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(descriptor)
            return lock
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError("skill census ledger lock timed out")
            time.sleep(0.03)


def _read_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict) and value.get("schema") == EVENT_SCHEMA:
                events.append(value)
    return events


def import_skill_census_receipt(path: Path, receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Preserve unique evidence once; only checksum-valid receipts affect counts."""

    validation = validate_skill_census_receipt(receipt)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = _lock(path)
    try:
        existing = _read_events(path)
        event = {
            "schema": EVENT_SCHEMA,
            "event_id": str(uuid.uuid4()),
            "recorded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "status": validation["status"],
            "receipt_sha256": validation["receipt_sha256"],
            "receipt_id": validation.get("receipt_id"),
            "machine": validation.get("machine"),
            "coverage": validation.get("coverage"),
            "validation_errors": validation.get("errors", []),
            "evidence_class": "CORROBORATED_EXECUTION",
            "first_class_skill_invocations_exact": validation.get(
                "first_class_skill_invocations_exact"
            ),
            "first_class_skill_invocation_evidence_status": validation.get(
                "first_class_skill_invocation_evidence_status"
            ),
            "counts": {
                "jsonl_files": validation.get("jsonl_files", 0),
                "unique_sessions": validation.get("unique_sessions", 0),
                "parse_errors": validation.get("parse_errors", 0),
                "duplicate_command_identities": validation.get(
                    "duplicate_command_identities", 0
                ),
                "non_root_sessions_with_skill_reads": validation.get(
                    "non_root_sessions_with_skill_reads", 0
                ),
                "outside_skill_md_commands": validation.get(
                    "skill_md_commands", {"total": 0, "success": 0, "failed": 0}
                ),
                "current_root_skill_md_commands": validation.get(
                    "current_root_skill_md_commands",
                    {"total": 0, "success": 0, "failed": 0},
                ),
                "outside_raw_successful_references": validation.get(
                    "outside_raw_successful_references", 0
                ),
                "outside_raw_unique_labels": validation.get(
                    "outside_raw_unique_labels", 0
                ),
                "strict_successful_references": validation.get(
                    "strict_successful_references", 0
                ),
                "strict_unique_skill_names": validation.get(
                    "strict_unique_skill_names", 0
                ),
                "current_root_raw_successful_references": validation.get(
                    "current_root_raw_successful_references", 0
                ),
                "current_root_raw_unique_labels": validation.get(
                    "current_root_raw_unique_labels", 0
                ),
                "explicit_named_owner_activation_requests": validation.get(
                    "explicit_named_owner_activation_requests", 0
                ),
            },
            "strict_per_skill_counts": validation.get("strict_per_skill_counts", {}),
            "outside_raw_per_skill_counts": validation.get(
                "outside_raw_per_skill_counts", {}
            ),
            "current_root_raw_per_skill_counts": validation.get(
                "current_root_raw_per_skill_counts", {}
            ),
            "unresolved_historical_labels": validation.get(
                "unresolved_historical_labels", []
            ),
            "visibility": "USER_VISIBLE",
        }
        event["evidence_sha256"] = _event_evidence_sha256(event)
        duplicate = next(
            (
                previous
                for previous in existing
                if previous.get("receipt_sha256") == validation.get("receipt_sha256")
                or _event_evidence_sha256(previous) == event["evidence_sha256"]
            ),
            None,
        )
        if duplicate:
            if not duplicate.get("evidence_sha256"):
                duplicate = dict(duplicate)
                duplicate["evidence_sha256"] = _event_evidence_sha256(duplicate)
            return duplicate
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(
                json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n"
            )
            handle.flush()
            os.fsync(handle.fileno())
        return event
    finally:
        try:
            lock.unlink()
        except FileNotFoundError:
            pass


def _merge_counts(target: dict[str, int], source: Mapping[str, Any]) -> None:
    for raw_name, raw_count in source.items():
        name = str(raw_name)
        count = int(raw_count or 0)
        target[name] = target.get(name, 0) + count


def skill_census_analytics(path: Path) -> dict[str, Any]:
    events = _read_events(path)
    canonical = [event for event in events if event.get("status") == "canonical"]
    reconciliation = [
        event for event in events if event.get("status") == "reconciliation_required"
    ]
    accepted_hashes: set[str] = set()
    seen_evidence: dict[str, dict[str, Any]] = {}
    accepted: list[dict[str, Any]] = []
    accepted_intervals: list[tuple[tuple[str, datetime, datetime], dict[str, Any]]] = []
    duplicate_evidence_receipts_ignored = 0
    overlapping_coverage_receipts_ignored = 0
    coverage_conflicts: list[dict[str, Any]] = []
    for event in canonical:
        digest = str(event.get("receipt_sha256") or "")
        if not digest:
            continue
        evidence_digest = _event_evidence_sha256(event)
        if digest in accepted_hashes or evidence_digest in seen_evidence:
            duplicate_evidence_receipts_ignored += 1
            continue
        seen_evidence[evidence_digest] = event
        interval = _coverage_interval(event)
        if interval is None:
            coverage_conflicts.append(
                {
                    "machine": event.get("machine"),
                    "kept_receipt_id": None,
                    "kept_receipt_sha256": None,
                    "ignored_receipt_id": event.get("receipt_id"),
                    "ignored_receipt_sha256": event.get("receipt_sha256"),
                    "reason": "invalid_canonical_coverage",
                }
            )
            continue
        overlapping = next(
            (
                previous
                for previous_interval, previous in accepted_intervals
                if _coverage_overlaps(previous_interval, interval)
            ),
            None,
        )
        if overlapping is not None:
            overlapping_coverage_receipts_ignored += 1
            coverage_conflicts.append(
                {
                    "machine": event.get("machine"),
                    "kept_receipt_id": overlapping.get("receipt_id"),
                    "kept_receipt_sha256": overlapping.get("receipt_sha256"),
                    "ignored_receipt_id": event.get("receipt_id"),
                    "ignored_receipt_sha256": event.get("receipt_sha256"),
                    "reason": "overlapping_coverage",
                }
            )
            continue
        accepted_hashes.add(digest)
        accepted.append(event)
        accepted_intervals.append((interval, event))

    totals = {
        "jsonl_files": 0,
        "unique_sessions": 0,
        "parse_errors": 0,
        "duplicate_command_identities": 0,
        "non_root_sessions_with_skill_reads": 0,
        "skill_md_commands_total": 0,
        "skill_md_commands_success": 0,
        "skill_md_commands_failed": 0,
        "outside_raw_successful_references": 0,
        "strict_successful_references": 0,
        "current_root_raw_successful_references": 0,
        "explicit_named_owner_activation_requests": 0,
    }
    strict_frequency: dict[str, int] = {}
    outside_raw_frequency: dict[str, int] = {}
    current_frequency: dict[str, int] = {}
    first_class_counts: list[int] = []
    first_class_statuses: set[str] = set()
    coverage: list[dict[str, Any]] = []
    unresolved: set[str] = set()

    for event in accepted:
        counts = _mapping(event.get("counts"))
        for field in (
            "jsonl_files",
            "unique_sessions",
            "parse_errors",
            "duplicate_command_identities",
            "non_root_sessions_with_skill_reads",
            "outside_raw_successful_references",
            "strict_successful_references",
            "current_root_raw_successful_references",
            "explicit_named_owner_activation_requests",
        ):
            totals[field] += int(counts.get(field) or 0)
        for bucket in (
            _mapping(counts.get("outside_skill_md_commands")),
            _mapping(counts.get("current_root_skill_md_commands")),
        ):
            totals["skill_md_commands_total"] += int(bucket.get("total") or 0)
            totals["skill_md_commands_success"] += int(bucket.get("success") or 0)
            totals["skill_md_commands_failed"] += int(bucket.get("failed") or 0)
        _merge_counts(strict_frequency, _mapping(event.get("strict_per_skill_counts")))
        _merge_counts(
            outside_raw_frequency,
            _mapping(event.get("outside_raw_per_skill_counts")),
        )
        _merge_counts(
            current_frequency,
            _mapping(event.get("current_root_raw_per_skill_counts")),
        )
        exact = event.get("first_class_skill_invocations_exact")
        if isinstance(exact, int) and not isinstance(exact, bool):
            first_class_counts.append(exact)
        first_class_statuses.add(
            str(event.get("first_class_skill_invocation_evidence_status") or "unknown")
        )
        coverage.append(
            {
                "machine": event.get("machine"),
                "receipt_id": event.get("receipt_id"),
                "receipt_sha256": event.get("receipt_sha256"),
                "evidence_sha256": event.get("evidence_sha256")
                or _event_evidence_sha256(event),
                "coverage": event.get("coverage"),
            }
        )
        unresolved.update(str(name) for name in event.get("unresolved_historical_labels") or [])

    first_class_exact = sum(first_class_counts) if first_class_counts else None
    return {
        "schema": ANALYTICS_SCHEMA,
        "visibility": "USER_VISIBLE",
        "receipts_total": len(events),
        "canonical_receipts_seen": len(canonical),
        "canonical_receipts": len(accepted),
        "reconciliation_required_receipts": len(reconciliation),
        "duplicate_evidence_receipts_ignored": duplicate_evidence_receipts_ignored,
        "overlapping_coverage_receipts_ignored": overlapping_coverage_receipts_ignored,
        "analytics_reconciliation_required": bool(coverage_conflicts),
        "coverage_conflicts": coverage_conflicts,
        "evidence_class": "CORROBORATED_EXECUTION",
        "first_class_skill_invocations_exact": first_class_exact,
        "first_class_skill_invocation_evidence_statuses": sorted(first_class_statuses),
        "jsonl_files_scanned": totals["jsonl_files"],
        "unique_sessions_scanned": totals["unique_sessions"],
        "parse_errors": totals["parse_errors"],
        "duplicate_command_identities": totals["duplicate_command_identities"],
        "non_root_sessions_with_skill_reads": totals[
            "non_root_sessions_with_skill_reads"
        ],
        "skill_md_commands_total": totals["skill_md_commands_total"],
        "skill_md_commands_success": totals["skill_md_commands_success"],
        "skill_md_commands_failed": totals["skill_md_commands_failed"],
        "outside_raw_successful_references": totals[
            "outside_raw_successful_references"
        ],
        "strict_successful_references": totals["strict_successful_references"],
        "current_root_raw_successful_references": totals[
            "current_root_raw_successful_references"
        ],
        "combined_raw_successful_references": totals[
            "outside_raw_successful_references"
        ]
        + totals["current_root_raw_successful_references"],
        "explicit_named_owner_activation_requests": totals[
            "explicit_named_owner_activation_requests"
        ],
        "strict_per_skill_counts": dict(
            sorted(strict_frequency.items(), key=lambda item: (-item[1], item[0]))
        ),
        "outside_raw_per_skill_counts": dict(
            sorted(outside_raw_frequency.items(), key=lambda item: (-item[1], item[0]))
        ),
        "current_root_raw_per_skill_counts": dict(
            sorted(current_frequency.items(), key=lambda item: (-item[1], item[0]))
        ),
        "unresolved_historical_labels": sorted(unresolved),
        "coverage": coverage,
    }
