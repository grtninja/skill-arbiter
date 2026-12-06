from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
from types import SimpleNamespace
from unittest import mock

import pytest

from skill_arbiter.agent_routes import handle_get
from skill_arbiter.core_app_evidence import (
    MX3_DEVICE_STATUS_URL,
    PC_CONTROL_CHAT_RUNS_URL,
    PC_CONTROL_HYDRATION_URL,
    PRIVATE_SNAPSHOT_SCHEMA,
    build_core_app_evidence_snapshot,
    fetch_allowlisted_loopback_json,
    load_private_core_app_evidence_snapshot,
)


OBSERVED_AT = "2026-08-05T19:20:00Z"


def _private_snapshot() -> dict:
    return {
        "schema": PRIVATE_SNAPSHOT_SCHEMA,
        "captured_at": "2026-08-05T19:08:39Z",
        "lmstudio_qwen_handoff": {
            "evidence_class": "live_observed_historical_handoff",
            "run_id": "stored-qwen-run",
            "selected_model": "huihui-qwen3.5-9b-abliterated",
            "provider": "lmstudio_native",
            "status": "answered_local",
        },
        "mx3_tokenlane_hardware_pass": {
            "evidence_class": "owner_verified_live_hardware_pass",
            "receipt_id": "mx3-tokenlane-proof",
            "execution": "mx3-hardware",
            "fallback_used": False,
        },
        "mx3_multiple_input_pass": {
            "evidence_class": "source_validated_capability",
            "status": "source_validated_capability",
            "contract": "strict_named_multi_input_parser_order_no_flattening_no_cpu_fallback",
            "verification": {"passed_test_count": 13, "failed_test_count": 0},
            "hardware_execution_proven_by_this_check": False,
        },
    }


def _chat_payload() -> dict:
    return {
        "local_agent_chat_run_ledger": {
            "entries": [
                {
                    "run_id": "newer-failed-run",
                    "status": "failed",
                    "selected_model": None,
                    "provider": None,
                    "updated_at": "2026-08-05T14:00:00-04:00",
                },
                {
                    "run_id": "live-qwen-run",
                    "status": "answered_local",
                    "selected_model": "huihui-qwen3.5-9b-abliterated",
                    "provider": "lmstudio_native",
                    "target_repo_or_service": "starframe_agent_fabric_hub",
                    "mode": "retrieval",
                    "reasoning_effort": "high",
                    "created_at": "2026-08-05T13:18:10-04:00",
                    "updated_at": "2026-08-05T13:20:18-04:00",
                    "response_text": "private response must not cross the evidence boundary",
                    "reasoning_text": "private reasoning must not cross the evidence boundary",
                },
            ]
        }
    }


def _hydration_payload() -> dict:
    return {
        "local_agent": {
            "bionic_operator_selection": {
                "model_id": "huihui-gpt-oss-20b-abliterated-v2",
                "selection_authority": "native_operator_ui",
                "route": "http://127.0.0.1:1234/v1",
            }
        }
    }


def _mx3_payload() -> dict:
    return {
        "active_context": {"loaded": False},
        "receipt_current": False,
        "last_verified_useful_work_current": False,
        "last_verified_useful_work_stale": False,
        "work_state": "unproven",
        "last_verified_useful_work": {
            "schema": "starframe.mx3.native-inference-receipt.v1",
            "receipt_id": "mx3-live-last-work",
            "provider": "mx3",
            "execution": "mx3-hardware",
            "mode": "hardware",
            "runtime_mode": "mx3-hardware",
            "fallback_used": False,
            "observed_at": "2026-08-05T18:07:19Z",
            "work_units": 32768,
            "work_units_source": "output.size",
            "model_label": "tokenlane-source.dfp",
            "output_checksum": "a" * 64,
        },
    }


def test_core_app_evidence_keeps_identity_and_provenance_distinct() -> None:
    responses = {
        PC_CONTROL_CHAT_RUNS_URL: _chat_payload(),
        PC_CONTROL_HYDRATION_URL: _hydration_payload(),
        MX3_DEVICE_STATUS_URL: _mx3_payload(),
    }

    payload = build_core_app_evidence_snapshot(
        fetch_json=lambda url: responses[url],
        private_snapshot=_private_snapshot(),
        observed_at=OBSERVED_AT,
    )

    assert payload["ok"] is True
    assert payload["status"] == "observed"
    assert payload["identity"]["surface_id"] == "skill_arbiter_security_console"
    assert payload["identity"]["process_name"] == "SkillArbiterSecurityConsole.exe"
    qwen = payload["provenance"]["lmstudio_qwen_handoff"]
    assert qwen["run_id"] == "live-qwen-run"
    assert qwen["selected_model"] == "huihui-qwen3.5-9b-abliterated"
    assert qwen["provider"] == "lmstudio_native"
    assert qwen["raw_content_included"] is False
    selection = payload["provenance"]["current_operator_selection"]
    assert selection["model_id"] == "huihui-gpt-oss-20b-abliterated-v2"
    assert selection["matches_recorded_qwen_handoff"] is False
    assert payload["capabilities"]["mx3_multiple_input_pass"]["verification"]["passed_test_count"] == 13
    assert payload["provenance"]["mx3_tokenlane_hardware_pass"]["receipt_id"] == "mx3-tokenlane-proof"
    assert payload["provenance"]["mx3_live_status"]["active_context_loaded"] is False
    serialized = json.dumps(payload)
    assert "private response must not cross" not in serialized
    assert "private reasoning must not cross" not in serialized
    assert "response_sha256" not in serialized
    assert "reasoning_sha256" not in serialized
    assert "response_length" not in serialized
    assert "reasoning_length" not in serialized


def test_core_app_evidence_degrades_one_source_without_losing_recorded_handoff() -> None:
    def fetch(url: str) -> dict:
        if url == PC_CONTROL_CHAT_RUNS_URL:
            raise TimeoutError("bounded source timeout")
        if url == PC_CONTROL_HYDRATION_URL:
            return _hydration_payload()
        return _mx3_payload()

    payload = build_core_app_evidence_snapshot(
        fetch_json=fetch,
        private_snapshot=_private_snapshot(),
        observed_at=OBSERVED_AT,
    )

    assert payload["ok"] is False
    assert payload["status"] == "degraded"
    assert payload["degraded_sources"] == ["pc_control_chat_run_ledger"]
    assert payload["provenance"]["lmstudio_qwen_handoff"]["run_id"] == "stored-qwen-run"
    assert payload["provenance"]["lmstudio_qwen_handoff"]["observation_source"] == "repo_private_owner_snapshot_fallback"
    assert "response_sha256" not in payload["provenance"]["lmstudio_qwen_handoff"]
    assert "reasoning_sha256" not in payload["provenance"]["lmstudio_qwen_handoff"]
    assert payload["source_observations"]["mx3_device_status"]["ok"] is True


def test_loopback_reader_rejects_unlisted_sources_before_network_access() -> None:
    with mock.patch("skill_arbiter.core_app_evidence.request.build_opener") as build_opener:
        with pytest.raises(ValueError, match="not allowlisted"):
            fetch_allowlisted_loopback_json("http://127.0.0.1:9999/private")
    build_opener.assert_not_called()


def test_loopback_reader_rejects_redirect_without_requesting_target(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests_seen: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            requests_seen.append(self.path)
            if self.path == "/source":
                self.send_response(302)
                self.send_header("Location", "/target")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"unexpected":true}')

        def log_message(self, _format: str, *_args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    source_url = f"http://127.0.0.1:{server.server_port}/source"
    monkeypatch.setattr(
        "skill_arbiter.core_app_evidence.ALLOWED_SOURCE_URLS",
        frozenset({source_url}),
    )
    try:
        with pytest.raises(OSError):
            fetch_allowlisted_loopback_json(source_url)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)

    assert requests_seen == ["/source"]


def test_core_app_sources_share_one_aggregate_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gate = threading.Event()
    monkeypatch.setattr(
        "skill_arbiter.core_app_evidence.SOURCE_AGGREGATE_TIMEOUT_SECONDS",
        0.1,
    )

    def stalled(_url: str) -> dict:
        gate.wait(timeout=1.0)
        return {}

    started = time.monotonic()
    try:
        payload = build_core_app_evidence_snapshot(
            fetch_json=stalled,
            private_snapshot=_private_snapshot(),
            observed_at=OBSERVED_AT,
        )
    finally:
        gate.set()
    elapsed = time.monotonic() - started

    assert elapsed < 0.5
    assert payload["status"] == "degraded"
    assert sorted(payload["degraded_sources"]) == [
        "mx3_device_status",
        "pc_control_chat_run_ledger",
        "pc_control_operator_selection",
    ]


def test_private_snapshot_loader_fails_closed_on_wrong_schema(tmp_path: Path) -> None:
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text('{"schema":"wrong","secret":"nope"}\n', encoding="utf-8")
    assert load_private_core_app_evidence_snapshot(snapshot) == {}


def test_core_app_evidence_route_is_read_only_and_returns_degraded_evidence() -> None:
    expected = {"schema": "test", "ok": False, "status": "degraded"}
    module = SimpleNamespace(build_core_app_evidence_snapshot=lambda: expected)
    state = SimpleNamespace(host_id="host-test")

    status, payload = handle_get(module, state, "/v1/core-app/evidence")

    assert status == HTTPStatus.OK
    assert payload == expected
