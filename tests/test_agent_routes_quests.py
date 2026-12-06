from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
import sqlite3
import tempfile
import unittest
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import skill_arbiter.capability_packs as capability_packs

from skill_arbiter.agent_routes import handle_get, handle_post
from skill_arbiter.capability_packs import (
    adjudicate_capability_execution,
    issue_capability_lease,
    load_private_capability_pack,
    preview_capability_lease,
    normalize_capability_pack,
)


def _capability_pack() -> dict[str, object]:
    return {
        "apiVersion": "skill-arbiter.dev/v1alpha1",
        "kind": "GovernedCapabilityPack",
        "metadata": {
            "id": "pack.test.route-private",
            "version": "1.0.0",
            "owner": "eddie",
            "visibility": "private_instance",
            "templateRef": "template.test",
            "provenance": {"source": "test"},
        },
        "spec": {
            "roleRef": "role.test",
            "companyPackRef": "company.test",
            "skills": {"required": [{"ref": "skill-hub", "digest": "sha256:" + ("a" * 64)}], "optional": []},
            "toolBindings": {
                "filesystem": {
                    "required": True,
                    "actions": {"allow": ["read", "scoped_write"], "deny": []},
                    "resources": ["<repo-root>"],
                }
            },
            "context": {"allow": ["repository_content"], "deny": []},
            "runtimeProfileRef": "runtime.test",
            "invocation": {"mode": "router_only"},
            "activation": {"default": "deny", "taskEnvelopeRequired": True, "leaseRequired": True, "failOnUnresolvedBindings": True},
        },
    }


def _write_private_pack(repo_root: Path, pack: dict[str, object]) -> None:
    path = repo_root / "skill_arbiter" / "private" / "capability-packs" / "route-pack.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(pack), encoding="utf-8")


def _capability_module(repo_root: Path):
    return SimpleNamespace(
        REPO_ROOT=repo_root,
        load_private_capability_pack=load_private_capability_pack,
        issue_capability_lease=issue_capability_lease,
        preview_capability_lease=preview_capability_lease,
    )


def _capability_issue_payload(pack: dict[str, object] | None = None, *, pack_id: str | None = None) -> dict[str, object]:
    payload: dict[str, object] = {
        "host_policy": {"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        "task_envelope": {
            "id": "task-route-live",
            "expires_at": "2099-01-01T00:00:00Z",
            "actor": "eddie",
            "tools": {"filesystem": ["read", "scoped_write"]},
            "write_scopes": ["<repo-root>"],
        },
    }
    if pack is not None:
        payload["pack"] = pack
    if pack_id is not None:
        payload["pack_id"] = pack_id
    return payload


class AgentRoutesQuestTests(unittest.TestCase):
    def test_handle_get_returns_quest_status(self) -> None:
        module = SimpleNamespace(
            load_cached_inventory=lambda: {"skills": []},
            quest_status_payload=lambda inventory: {"quest_count": 4, "completed_count": 3},
        )
        state = SimpleNamespace(host_id="host-test")

        status, payload = handle_get(module, state, "/v1/quests/status")

        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(payload["host_id"], "host-test")
        self.assertEqual(payload["quest_count"], 4)

    def test_handle_post_records_quest(self) -> None:
        audit_events: list[object] = []

        class FakeAuditEvent:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        module = SimpleNamespace(
            load_cached_inventory=lambda: {"skills": []},
            record_quest_payload=lambda **kwargs: {
                "quest": {
                    "quest_id": "meta-harness:demo123",
                    "skill_xp_awards": [{"skill": "skill-hub", "xp": 90}],
                },
                "quest_written": True,
            },
            append_audit_event=lambda event: audit_events.append(event),
            AuditEvent=FakeAuditEvent,
        )
        state = SimpleNamespace(host_id="host-test")

        status, payload = handle_post(
            module,
            state,
            "/v1/quests/record",
            {
                "request": "recover the meta-harness stack",
                "outcome": "success",
                "skills_used": ["skill-hub"],
                "final_outcome": "Recovered",
                "deliverables": ["snapshot"],
                "evidence": ["health proof"],
            },
        )

        self.assertEqual(status, HTTPStatus.OK)
        self.assertTrue(payload["quest_written"])
        self.assertEqual(payload["quest"]["quest_id"], "meta-harness:demo123")
        self.assertEqual(len(audit_events), 1)
        self.assertEqual(audit_events[0].kwargs["event_type"], "quest_record")


    def test_skill_game_route_uses_verified_observed_skills_not_caller_claims(self) -> None:
        captured: dict[str, object] = {}

        class FakeAuditEvent:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        def _record_skill_game(**kwargs):
            captured.update(kwargs)
            return {
                "clear_run": True,
                "xp_delta": 100,
                "breakdown": [],
            }

        module = SimpleNamespace(
            load_cached_inventory=lambda: {"skills": []},
            verify_execution_receipt=lambda receipt: {
                **receipt,
                "receiptVerified": True,
                "rewardEligible": True,
                "governanceOutcome": "compliant",
                "observedSkills": ["skill-hub"],
                "violationCodes": [],
            },
            record_skill_game_payload=_record_skill_game,
            append_audit_event=lambda event: None,
            AuditEvent=FakeAuditEvent,
        )
        state = SimpleNamespace(host_id="host-test")

        status, payload = handle_post(
            module,
            state,
            "/v1/skill-game/record",
            {
                "task": "verified work",
                "required_skills": ["skill-hub"],
                "used_skills": ["fake-claimed-skill"],
                "enforcer_pass": True,
                "execution_receipt": {
                    "observedSkills": ["skill-hub"],
                    "rewardEligible": True,
                    "governanceOutcome": "compliant",
                },
            },
        )

        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(captured["used_skills"], ["skill-hub"])
        self.assertTrue(captured["context"]["reward_eligible"])
        self.assertEqual(captured["context"]["declared_skills_used"], ["fake-claimed-skill"])
        self.assertEqual(payload["xp_delta"], 100)

    def test_issue_route_requires_a_repo_owned_private_pack(self) -> None:
        state = SimpleNamespace(host_id="host-test")
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            module = _capability_module(repo_root)
            with self.assertRaisesRegex(ValueError, "repo-owned private capability pack not found"):
                handle_post(
                    module,
                    state,
                    "/v1/capability-leases/issue",
                    _capability_issue_payload(_capability_pack()),
                )

    def test_issue_route_accepts_matching_repo_owned_inline_pack_and_pack_id(self) -> None:
        state = SimpleNamespace(host_id="host-test")
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            pack = _capability_pack()
            _write_private_pack(repo_root, pack)
            module = _capability_module(repo_root)

            for payload in (
                _capability_issue_payload(pack),
                _capability_issue_payload(pack_id="pack.test.route-private"),
            ):
                with self.subTest(payload=payload):
                    status, result = handle_post(module, state, "/v1/capability-leases/issue", payload)
                    self.assertEqual(status, HTTPStatus.OK)
                    self.assertEqual(result["status"], "ready_for_lease")
                    self.assertIs(result["executionAuthorized"], True)
                    self.assertEqual(result["packHash"], normalize_capability_pack(pack).pack_hash)
                    self.assertEqual(result["lease"]["status"], "active")

    def test_issue_route_requires_future_utc_expiry_after_private_provenance(self) -> None:
        state = SimpleNamespace(host_id="host-test")
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            _write_private_pack(repo_root, _capability_pack())
            module = _capability_module(repo_root)
            for expiry in (None, "task-completion", "2020-01-01T00:00:00Z"):
                with self.subTest(expiry=expiry):
                    payload = _capability_issue_payload(pack_id="pack.test.route-private")
                    task = payload["task_envelope"]
                    if expiry is None:
                        task.pop("expires_at")
                    else:
                        task["expires_at"] = expiry
                    with self.assertRaisesRegex(ValueError, "not executable"):
                        handle_post(module, state, "/v1/capability-leases/issue", payload)

    def test_expired_adjudication_route_records_no_usage_or_audit(self) -> None:
        now = datetime(2098, 12, 31, tzinfo=timezone.utc)
        expiry = now + timedelta(minutes=1)
        state = SimpleNamespace(host_id="host-test")
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            _write_private_pack(repo_root, _capability_pack())
            module = _capability_module(repo_root)
            payload = _capability_issue_payload(pack_id="pack.test.route-private")
            payload["task_envelope"]["expires_at"] = expiry.isoformat()
            with patch.object(capability_packs, "_utc_now", return_value=now):
                _, issued = handle_post(module, state, "/v1/capability-leases/issue", payload)

            module.adjudicate_capability_execution = adjudicate_capability_execution
            module.record_skill_usage = Mock()
            module.append_audit_event = Mock()
            module.AuditEvent = Mock()
            lease = issued["lease"]
            receipt = {
                "skills_used": ["skill-hub"],
                "skill_digests": {"skill-hub": "sha256:" + "a" * 64},
                "invocation_ids": {"skill-hub": "synthetic-expired-route"},
                "tools_used": {"filesystem": ["read"]},
                "policyHash": lease["policyHash"],
                "task_id": "task-route-live",
                "actor": "eddie",
            }
            with patch.object(capability_packs, "_utc_now", return_value=expiry):
                with self.assertRaisesRegex(ValueError, "expired"):
                    handle_post(module, state, "/v1/capability-leases/adjudicate", {
                        "lease": lease, "execution_receipt": receipt,
                    })
            module.record_skill_usage.assert_not_called()
            module.append_audit_event.assert_not_called()

    def test_issue_route_rejects_mismatching_inline_contents(self) -> None:
        state = SimpleNamespace(host_id="host-test")
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            trusted_pack = _capability_pack()
            _write_private_pack(repo_root, trusted_pack)
            mismatching_pack = json.loads(json.dumps(trusted_pack))
            mismatching_pack["spec"]["toolBindings"]["filesystem"]["actions"]["allow"].append("delete")
            module = _capability_module(repo_root)

            with self.assertRaisesRegex(ValueError, "does not match repo-owned private instance"):
                handle_post(
                    module,
                    state,
                    "/v1/capability-leases/issue",
                    _capability_issue_payload(mismatching_pack),
                )

    def test_lease_preview_keeps_inline_pack_inspection_behavior(self) -> None:
        state = SimpleNamespace(host_id="host-test")
        with tempfile.TemporaryDirectory() as temp_dir:
            pack = _capability_pack()
            module = _capability_module(Path(temp_dir))
            status, result = handle_post(
                module,
                state,
                "/v1/capability-leases/preview",
                {
                    "pack": pack,
                    "host_policy": {"available_tools": ["filesystem"]},
                    "task_envelope": {"id": "task-route-preview", "actor": "eddie"},
                },
            )

        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(result["lease"]["status"], "preview")
        self.assertIs(result["executionAuthorized"], False)

    def test_process_policy_enforce_parses_string_false_as_false(self) -> None:
        module = SimpleNamespace(enforce_denied_processes=lambda dry_run: {"dry_run": dry_run})
        state = SimpleNamespace(host_id="host-test")

        status, payload = handle_post(module, state, "/v1/process-policy/enforce", {"dry_run": "false"})

        self.assertEqual(status, HTTPStatus.OK)
        self.assertFalse(payload["dry_run"])

    def test_process_policy_status_returns_structured_locked_response(self) -> None:
        def locked_status():
            raise sqlite3.OperationalError("database is locked")

        module = SimpleNamespace(process_policy_status=locked_status)
        state = SimpleNamespace(host_id="host-test")

        status, payload = handle_get(module, state, "/v1/process-policy/status")

        self.assertEqual(status, HTTPStatus.SERVICE_UNAVAILABLE)
        self.assertEqual(payload["host_id"], "host-test")
        self.assertEqual(payload["error"], "process_policy_db_locked")

    def test_process_policy_enforce_returns_structured_locked_response(self) -> None:
        def locked_enforce(*args, **kwargs):
            raise sqlite3.OperationalError("database is locked")

        module = SimpleNamespace(enforce_denied_processes=locked_enforce)
        state = SimpleNamespace(host_id="host-test")

        status, payload = handle_post(module, state, "/v1/process-policy/enforce", {"dry_run": False})

        self.assertEqual(status, HTTPStatus.SERVICE_UNAVAILABLE)
        self.assertEqual(payload["error"], "process_policy_db_locked")

    def test_process_policy_write_routes_return_structured_locked_response(self) -> None:
        def locked_limit(*args, **kwargs):
            raise sqlite3.OperationalError("database is locked")

        def locked_deny(*args, **kwargs):
            raise sqlite3.OperationalError("database is locked")

        module = SimpleNamespace(set_executable_limit=locked_limit, deny_executable=locked_deny)
        state = SimpleNamespace(host_id="host-test")

        limit_status, limit_payload = handle_post(
            module,
            state,
            "/v1/process-policy/limit",
            {"executable": "python.exe"},
        )
        deny_status, deny_payload = handle_post(
            module,
            state,
            "/v1/process-policy/deny",
            {"executable": "python.exe"},
        )

        self.assertEqual(limit_status, HTTPStatus.SERVICE_UNAVAILABLE)
        self.assertEqual(limit_payload["error"], "process_policy_db_locked")
        self.assertEqual(deny_status, HTTPStatus.SERVICE_UNAVAILABLE)
        self.assertEqual(deny_payload["error"], "process_policy_db_locked")


if __name__ == "__main__":
    unittest.main()
