from __future__ import annotations

from collections.abc import Callable, Mapping
from concurrent.futures import Future, ThreadPoolExecutor, wait
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any
from urllib import request

from .paths import REPO_ROOT


SCHEMA = "starframe.skill_arbiter.core_app_evidence.v1"
PRIVATE_SNAPSHOT_SCHEMA = "starframe.skill_arbiter.core_app_evidence_snapshot.v1"
CHECKPOINT_SCHEMA = "skill-arbiter-console-checkpoint/v1"

PC_CONTROL_CHAT_RUNS_URL = (
    "http://127.0.0.1:8890/v1/agent-fabric/local-agent/chat-runs?limit=100"
)
PC_CONTROL_HYDRATION_URL = (
    "http://127.0.0.1:8890/v1/agent-fabric/local-agent/hydration"
)
MX3_DEVICE_STATUS_URL = (
    "http://127.0.0.1:9000/api/mx3/device-service/v1/status"
)
ALLOWED_SOURCE_URLS = frozenset(
    {
        PC_CONTROL_CHAT_RUNS_URL,
        PC_CONTROL_HYDRATION_URL,
        MX3_DEVICE_STATUS_URL,
    }
)
# The current PC Control chat-run ledger is about 5.8 MiB because each entry
# carries a structured result payload. Keep the read bounded while leaving
# enough headroom for the existing 100-entry contract.
MAX_SOURCE_BYTES = 8_000_000
SOURCE_AGGREGATE_TIMEOUT_SECONDS = 3.0
PRIVATE_SNAPSHOT_PATH = (
    REPO_ROOT / "skill_arbiter" / "private" / "core_app_evidence_snapshot.json"
)

CORE_APP_IDENTITY = {
    "surface_id": "skill_arbiter_security_console",
    "application": "Skill Arbiter Security Console",
    "owner": "Skill Arbiter",
    "role": "local_skill_governance_and_security_console",
    "process_name": "SkillArbiterSecurityConsole.exe",
    "window_title": "Skill Arbiter Security Console",
    "identity_policy": "distinct_core_app_no_cross_app_substitution",
}


JsonFetcher = Callable[[str], dict[str, Any]]


class _NoRedirectHandler(request.HTTPRedirectHandler):
    """Keep an allowlisted loopback read on the exact requested URL."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001, ANN201
        return None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _mapping(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object, *, limit: int = 300) -> str:
    text = str(value or "").strip()
    return text[:limit]


def _safe_int(value: object) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _timestamp_key(value: object) -> float:
    raw = _text(value, limit=80)
    if not raw:
        return 0.0
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def fetch_allowlisted_loopback_json(url: str, *, timeout_seconds: float = 2.5) -> dict[str, Any]:
    """Read one exact local evidence source with a size and time bound."""
    if url not in ALLOWED_SOURCE_URLS:
        raise ValueError("core-app evidence source is not allowlisted")
    req = request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "SkillArbiterCoreEvidence/1",
        },
        method="GET",
    )
    opener = request.build_opener(_NoRedirectHandler())
    with opener.open(req, timeout=timeout_seconds) as response:
        status = int(getattr(response, "status", 200) or 200)
        if status != 200:
            raise OSError(f"loopback evidence source returned HTTP {status}")
        raw = response.read(MAX_SOURCE_BYTES + 1)
    if len(raw) > MAX_SOURCE_BYTES:
        raise ValueError("core-app evidence source exceeded the response limit")
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("core-app evidence source did not return an object")
    return payload


def load_private_core_app_evidence_snapshot(
    path: Path | None = None,
) -> dict[str, Any]:
    snapshot_path = path or PRIVATE_SNAPSHOT_PATH
    try:
        payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict) or payload.get("schema") != PRIVATE_SNAPSHOT_SCHEMA:
        return {}
    return payload


def _latest_successful_qwen_handoff(payload: Mapping[str, Any]) -> dict[str, Any]:
    ledger = _mapping(payload.get("local_agent_chat_run_ledger"))
    entries = ledger.get("entries")
    if not isinstance(entries, list):
        return {}
    matches = []
    for raw in entries:
        row = _mapping(raw)
        model = _text(row.get("selected_model"), limit=180)
        if (
            _text(row.get("status"), limit=40) == "answered_local"
            and _text(row.get("provider"), limit=80) == "lmstudio_native"
            and "qwen" in model.lower()
        ):
            matches.append(row)
    if not matches:
        return {}
    row = max(
        matches,
        key=lambda item: _timestamp_key(item.get("updated_at") or item.get("created_at")),
    )
    return {
        "evidence_class": "live_observed_historical_handoff",
        "observation_source": "pc_control_live_chat_run_ledger",
        "run_id": _text(row.get("run_id"), limit=80),
        "status": "answered_local",
        "selected_model": _text(row.get("selected_model"), limit=180),
        "provider": "lmstudio_native",
        "target": _text(row.get("target_repo_or_service"), limit=180),
        "mode": _text(row.get("mode"), limit=60),
        "reasoning_effort": _text(row.get("reasoning_effort"), limit=60),
        "created_at": _text(row.get("created_at"), limit=80),
        "updated_at": _text(row.get("updated_at"), limit=80),
        "raw_content_included": False,
    }


def _sanitize_qwen_handoff(value: Mapping[str, Any]) -> dict[str, Any]:
    """Return metadata-only handoff evidence, including for stored fallback rows."""
    return {
        "evidence_class": _text(
            value.get("evidence_class") or "live_observed_historical_handoff",
            limit=100,
        ),
        "observation_source": _text(value.get("observation_source"), limit=100),
        "run_id": _text(value.get("run_id"), limit=80),
        "status": _text(value.get("status"), limit=40),
        "selected_model": _text(value.get("selected_model"), limit=180),
        "provider": _text(value.get("provider"), limit=80),
        "target": _text(value.get("target"), limit=180),
        "mode": _text(value.get("mode"), limit=60),
        "reasoning_effort": _text(value.get("reasoning_effort"), limit=60),
        "created_at": _text(value.get("created_at"), limit=80),
        "updated_at": _text(value.get("updated_at"), limit=80),
        "raw_content_included": False,
    }


def _current_operator_selection(payload: Mapping[str, Any]) -> dict[str, Any]:
    local_agent = _mapping(payload.get("local_agent"))
    selection = _mapping(local_agent.get("bionic_operator_selection"))
    public_plane = _mapping(local_agent.get("public_model_plane"))
    model_id = _text(
        selection.get("model_id") or public_plane.get("operator_selected_model_id"),
        limit=180,
    )
    authority = _text(
        selection.get("selection_authority")
        or public_plane.get("operator_selected_model_origin")
        or "operator_selection_required",
        limit=100,
    )
    return {
        "evidence_class": "live_observed_current_operator_selection",
        "model_id": model_id,
        "selection_authority": authority,
        "route": _text(selection.get("route"), limit=180),
        "selection_state": "selected" if model_id else "selection_required",
    }


def _mx3_live_status(payload: Mapping[str, Any]) -> dict[str, Any]:
    active_context = _mapping(payload.get("active_context"))
    receipt = _mapping(payload.get("last_verified_useful_work"))
    sanitized_receipt = {}
    if receipt:
        sanitized_receipt = {
            "evidence_class": "live_observed_last_verified_useful_work",
            "schema": _text(receipt.get("schema"), limit=120),
            "receipt_id": _text(receipt.get("receipt_id"), limit=120),
            "provider": _text(receipt.get("provider"), limit=60),
            "execution": _text(receipt.get("execution"), limit=80),
            "mode": _text(receipt.get("mode"), limit=60),
            "runtime_mode": _text(receipt.get("runtime_mode"), limit=80),
            "fallback_used": bool(receipt.get("fallback_used")),
            "observed_at": _text(receipt.get("observed_at"), limit=80),
            "work_units": _safe_int(receipt.get("work_units")),
            "work_units_source": _text(receipt.get("work_units_source"), limit=80),
            "model_label": _text(receipt.get("model_label"), limit=220),
            "output_checksum": _text(receipt.get("output_checksum"), limit=80),
        }
    return {
        "evidence_class": "live_loopback_device_status",
        "work_state": _text(payload.get("work_state"), limit=60) or "unknown",
        "active_context_loaded": bool(active_context.get("loaded")),
        "receipt_current": bool(payload.get("receipt_current")),
        "last_verified_useful_work_current": bool(
            payload.get("last_verified_useful_work_current")
        ),
        "last_verified_useful_work_stale": bool(
            payload.get("last_verified_useful_work_stale")
        ),
        "last_verified_useful_work": sanitized_receipt,
    }


def _stored_object(snapshot: Mapping[str, Any], key: str) -> dict[str, Any]:
    value = snapshot.get(key)
    if not isinstance(value, Mapping):
        return {}
    # The snapshot is repo-owned private evidence. Round-trip through JSON to
    # detach it and reject non-JSON test doubles before returning it.
    try:
        detached = json.loads(json.dumps(dict(value)))
    except (TypeError, ValueError):
        return {}
    return detached if isinstance(detached, dict) else {}


def build_core_app_evidence_snapshot(
    *,
    fetch_json: JsonFetcher | None = None,
    private_snapshot: Mapping[str, Any] | None = None,
    observed_at: str | None = None,
) -> dict[str, Any]:
    """Aggregate read-only core-app evidence without owning any source runtime."""
    fetch = fetch_json or fetch_allowlisted_loopback_json
    observed = observed_at or _utc_now()
    stored = dict(private_snapshot) if isinstance(private_snapshot, Mapping) else load_private_core_app_evidence_snapshot()
    sources: dict[str, dict[str, Any]] = {}
    source_specs = (
        ("pc_control_chat_run_ledger", PC_CONTROL_CHAT_RUNS_URL),
        ("pc_control_operator_selection", PC_CONTROL_HYDRATION_URL),
        ("mx3_device_status", MX3_DEVICE_STATUS_URL),
    )
    executor = ThreadPoolExecutor(max_workers=len(source_specs), thread_name_prefix="core-evidence")
    future_by_name: dict[str, Future[dict[str, Any]]] = {
        name: executor.submit(fetch, url) for name, url in source_specs
    }
    completed, _ = wait(
        future_by_name.values(),
        timeout=SOURCE_AGGREGATE_TIMEOUT_SECONDS,
    )
    source_payloads: dict[str, dict[str, Any]] = {}
    for name, _url in source_specs:
        future = future_by_name[name]
        try:
            if future not in completed:
                raise TimeoutError("core-app evidence aggregate deadline exceeded")
            payload = future.result()
            if not isinstance(payload, dict):
                raise ValueError("source payload was not an object")
            sources[name] = {
                "ok": True,
                "evidence_class": "live_allowlisted_loopback_read",
                "observed_at": observed,
            }
            source_payloads[name] = payload
        except Exception as exc:  # source failure must not take down the console
            future.cancel()
            sources[name] = {
                "ok": False,
                "evidence_class": "live_allowlisted_loopback_read_failed",
                "observed_at": observed,
                "failure_class": type(exc).__name__,
            }
            source_payloads[name] = {}
    executor.shutdown(wait=False, cancel_futures=True)

    chat_runs = source_payloads["pc_control_chat_run_ledger"]
    hydration = source_payloads["pc_control_operator_selection"]
    mx3_status_payload = source_payloads["mx3_device_status"]

    qwen_handoff = _latest_successful_qwen_handoff(chat_runs)
    if not qwen_handoff:
        qwen_handoff = _stored_object(stored, "lmstudio_qwen_handoff")
        if qwen_handoff:
            qwen_handoff["observation_source"] = "repo_private_owner_snapshot_fallback"
    if qwen_handoff:
        qwen_handoff = _sanitize_qwen_handoff(qwen_handoff)

    current_selection = _current_operator_selection(hydration)
    current_selection["matches_recorded_qwen_handoff"] = bool(
        qwen_handoff
        and current_selection.get("model_id")
        and current_selection.get("model_id") == qwen_handoff.get("selected_model")
    )

    mx3_live = _mx3_live_status(mx3_status_payload)
    tokenlane = _stored_object(stored, "mx3_tokenlane_hardware_pass")
    multiple_input = _stored_object(stored, "mx3_multiple_input_pass")
    stored_ok = stored.get("schema") == PRIVATE_SNAPSHOT_SCHEMA
    sources["repo_private_owner_snapshot"] = {
        "ok": stored_ok,
        "evidence_class": "repo_private_owner_snapshot",
        "captured_at": _text(stored.get("captured_at"), limit=80),
    }

    required_evidence = {
        "identity": bool(CORE_APP_IDENTITY.get("surface_id")),
        "lmstudio_qwen_handoff": bool(qwen_handoff.get("run_id")),
        "mx3_hardware_pass": bool(tokenlane.get("receipt_id")),
        "mx3_multiple_input_pass": bool(
            multiple_input.get("status") == "source_validated_capability"
            and _safe_int(_mapping(multiple_input.get("verification")).get("passed_test_count")) > 0
        ),
    }
    live_source_failures = [name for name, row in sources.items() if name != "repo_private_owner_snapshot" and not row.get("ok")]
    evidence_complete = all(required_evidence.values())

    return {
        "schema": SCHEMA,
        "ok": evidence_complete and not live_source_failures,
        "status": "observed" if evidence_complete and not live_source_failures else "degraded",
        "observed_at": observed,
        "identity": dict(CORE_APP_IDENTITY),
        "checkpoint_contract": {
            "schema": CHECKPOINT_SCHEMA,
            "publisher": "trusted_electron_main_process",
            "persistence": "per_user_local_app_data_atomic_json",
            "startup_events": ["ready-to-show", "did-finish-load"],
            "refresh_event": "core-evidence-refresh",
        },
        "provenance": {
            "lmstudio_qwen_handoff": qwen_handoff,
            "current_operator_selection": current_selection,
            "mx3_live_status": mx3_live,
            "mx3_tokenlane_hardware_pass": tokenlane,
        },
        "capabilities": {
            "mx3_multiple_input_pass": multiple_input,
        },
        "required_evidence": required_evidence,
        "source_observations": sources,
        "degraded_sources": live_source_failures,
        "privacy": {
            "raw_model_content_included": False,
            "absolute_source_paths_included": False,
            "source_scope": "exact_allowlisted_loopback_and_repo_private_snapshot",
        },
    }
