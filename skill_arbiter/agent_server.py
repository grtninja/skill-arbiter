from __future__ import annotations

# ruff: noqa: F401

from collections.abc import Callable
import json
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import time
from typing import Any

from .about import about_payload
from .accepted_risk import accept_subject, revoke_subject
from .analytics import skill_usage_summary
from .agent_auth import ensure_agent_token, mutation_authorized
from .agent_http import _json_response, _origin_allowed, _requested_origin, _resolve_allowed_origin, _write_cors_headers
from .agent_routes import handle_get, handle_post
from .agent_state import NullClawStateBase
from .audit_log import append_audit_event, read_audit_events
from .collaboration import (
    read_collaboration_events,
    record_payload as record_collaboration_payload,
    status_payload as collaboration_status_payload,
)
from .capability_packs import (
    adjudicate_capability_execution,
    evaluate_capability_pack,
    issue_capability_lease,
    load_capability_pack,
    load_capability_pack_catalog,
    load_private_capability_pack,
    preview_capability_lease,
)
from .contracts import AuditEvent, IncidentRecord, PolicyDecision
from .core_app_evidence import build_core_app_evidence_snapshot
from .inventory import build_inventory_snapshot, load_cached_inventory
from .llm_advisor import advisor_base_url, advisor_model, advisor_status, enabled as advisor_enabled
from .mitigation import execute_case_action, list_cases, plan_case, reconcile_cases
from .paths import DEFAULT_AGENT_HOST, DEFAULT_AGENT_PORT, DEFAULT_CANDIDATES_ROOT, DEFAULT_SKILLS_ROOT, REPO_ROOT, collaboration_log_path, host_id, inventory_cache_path, quest_log_path, self_check_cache_path
from .privacy_policy import scan_repo
from .process_policy_db import deny_executable, enforce_denied_processes, set_executable_limit, status as process_policy_status
from .public_readiness import load_cached_public_readiness, run_public_readiness_scan
from .quest_runtime import record_payload as record_quest_payload, status_payload as quest_status_payload
from .quarantine import apply_quarantine, confirm_delete_skill, confirm_kill_process, release_quarantine
from .self_governance import run_self_governance_scan
from .skill_game_runtime import record_payload as record_skill_game_payload, status_payload as skill_game_status_payload
from .skill_usage import record_usage as record_skill_usage, status_payload as skill_usage_status_payload, verify_execution_receipt
from .stack_runtime import load_poll_profile, stack_runtime_snapshot
from supply_chain_guard import scan_skill_dir_content, scan_skill_tree, summarize_findings


class NullClawState(NullClawStateBase):
    def __init__(self, skills_root: Path | None = None, candidate_root: Path | None = None) -> None:
        super().__init__(sys.modules[__name__], skills_root=skills_root, candidate_root=candidate_root)


MAX_REQUEST_BODY_BYTES = 1024 * 1024
REQUEST_SOCKET_TIMEOUT_SECONDS = 5.0
REQUEST_DRAIN_TIMEOUT_SECONDS = 5.0


class ActiveRequestTracker:
    """Close admission and prove a bounded drain before child termination."""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._accepting = True
        self._active = 0
        self.shutdown_requested = threading.Event()

    def try_enter(self, continue_running: Callable[[], bool] | None) -> bool:
        if continue_running is not None and not continue_running():
            return False
        with self._condition:
            if not self._accepting:
                return False
            self._active += 1
            return True

    def leave(self) -> None:
        with self._condition:
            self._active = max(0, self._active - 1)
            self._condition.notify_all()

    def close_admission(self) -> None:
        with self._condition:
            self._accepting = False
            self.shutdown_requested.set()
            self._condition.notify_all()

    def wait_for_drain(self, timeout: float) -> bool:
        deadline = time.monotonic() + max(0.0, timeout)
        with self._condition:
            while self._active:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._condition.wait(remaining)
            return True

    @property
    def active_count(self) -> int:
        with self._condition:
            return self._active


def build_handler(
    state: NullClawState,
    continue_running: Callable[[], bool] | None = None,
    request_tracker: ActiveRequestTracker | None = None,
):
    class Handler(BaseHTTPRequestHandler):
        def setup(self) -> None:
            super().setup()
            self.request.settimeout(REQUEST_SOCKET_TIMEOUT_SECONDS)
            self._lifecycle_admitted = (
                request_tracker is None or request_tracker.try_enter(continue_running)
            )

        def finish(self) -> None:
            try:
                super().finish()
            finally:
                if request_tracker is not None and getattr(self, "_lifecycle_admitted", False):
                    request_tracker.leave()

        def log_message(self, format: str, *args: object) -> None:
            return

        def _lifetime_active(self) -> bool:
            return bool(
                getattr(self, "_lifecycle_admitted", True)
                and (continue_running is None or bool(continue_running()))
            )

        def _reject_expired_lifetime(self) -> bool:
            if self._lifetime_active():
                return False
            _json_response(self, HTTPStatus.SERVICE_UNAVAILABLE, {"error": "agent_lifetime_expired"})
            return True

        def do_OPTIONS(self) -> None:
            if not _origin_allowed(self):
                _json_response(self, HTTPStatus.FORBIDDEN, {"error": "origin_not_allowed"})
                return
            self.send_response(HTTPStatus.NO_CONTENT)
            _write_cors_headers(self)
            self.send_header("Cache-Control", "no-store, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _read_json(self) -> dict[str, object]:
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError as exc:
                raise ValueError("invalid Content-Length") from exc
            if length <= 0:
                return {}
            if length > MAX_REQUEST_BODY_BYTES:
                raise ValueError("request body exceeds the bounded local-agent limit")
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError("request body ended before Content-Length")
            return json.loads(body.decode("utf-8"))

        def do_GET(self) -> None:
            if self._reject_expired_lifetime():
                return
            if not _origin_allowed(self):
                _json_response(self, HTTPStatus.FORBIDDEN, {"error": "origin_not_allowed"})
                return
            status, payload = handle_get(sys.modules[__name__], state, self.path)
            _json_response(self, status, payload)

        def do_POST(self) -> None:
            if self._reject_expired_lifetime():
                return
            if not _origin_allowed(self):
                _json_response(self, HTTPStatus.FORBIDDEN, {"error": "origin_not_allowed"})
                return
            if not mutation_authorized(self):
                _json_response(self, HTTPStatus.UNAUTHORIZED, {"error": "auth_required"})
                return
            try:
                payload = self._read_json()
            except (json.JSONDecodeError, UnicodeDecodeError, ValueError, OSError) as exc:
                _json_response(self, HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            if self._reject_expired_lifetime():
                return
            try:
                status, body = handle_post(sys.modules[__name__], state, self.path, payload)
                _json_response(self, status, body)
            except (ValueError, FileNotFoundError, OSError) as exc:
                _json_response(self, HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    return Handler


def run_agent(
    host: str = DEFAULT_AGENT_HOST,
    port: int = DEFAULT_AGENT_PORT,
    skills_root: Path | None = None,
    candidate_root: Path | None = None,
    continue_running: Callable[[], bool] | None = None,
) -> None:
    ensure_agent_token()
    state = NullClawState(skills_root=skills_root, candidate_root=candidate_root)
    request_tracker = ActiveRequestTracker()
    state.shutdown_requested = request_tracker.shutdown_requested
    server = ThreadingHTTPServer(
        (host, port),
        build_handler(state, continue_running, request_tracker),
    )
    # A stalled or long-running request must never extend the child beyond its
    # hard process shelf. The process owns these daemon threads and exits them
    # when the bounded main loop reaches its terminal event.
    server.daemon_threads = True
    server.block_on_close = False
    try:
        if continue_running is None:
            server.serve_forever()
        else:
            # A finite timeout makes the main loop re-evaluate its renewable
            # lease even when no requests arrive. Request sockets and bodies
            # are separately bounded; daemon request threads cannot extend the
            # owning process beyond its hard shelf life.
            server.timeout = 1.0
            while continue_running():
                server.handle_request()
    finally:
        request_tracker.close_admission()
        server.server_close()
        if not request_tracker.wait_for_drain(REQUEST_DRAIN_TIMEOUT_SECONDS):
            raise RuntimeError(
                f"active request drain timed out with {request_tracker.active_count} handler(s)"
            )
