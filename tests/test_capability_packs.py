from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from http import HTTPStatus

import pytest

import skill_arbiter.capability_packs as capability_packs
from skill_arbiter.agent_routes import handle_get, handle_post
from skill_arbiter.capability_packs import (
    CapabilityPackError,
    adjudicate_capability_execution,
    evaluate_capability_pack,
    issue_capability_lease,
    load_capability_pack_catalog,
    load_private_capability_pack,
    normalize_capability_pack,
    preview_capability_lease,
)


def _active_task_envelope(**fields: object) -> dict[str, object]:
    return {"expires_at": "2099-01-01T00:00:00Z", **fields}


def _pack(*, visibility: str = "private_instance", risky: bool = False) -> dict[str, object]:
    context = ["repository_content"]
    actions = ["read", "scoped_write"]
    if risky:
        context = ["credentials"]
        actions = ["read", "publish"]
    return {
        "apiVersion": "skill-arbiter.dev/v1alpha1",
        "kind": "GovernedCapabilityPack",
        "metadata": {
            "id": "pack.test.repo-lead",
            "version": "1.0.0",
            "owner": "eddie",
            "visibility": visibility,
            "templateRef": "template.test",
            "provenance": {"source": "test"},
        },
        "spec": {
            "roleRef": "role.test",
            "companyPackRef": "company.test",
            "skills": {"required": [{"ref": "skill-hub", "digest": "sha256:" + ("a" * 64)}], "optional": []},
            "toolBindings": {"filesystem": {"required": True, "actions": {"allow": actions, "deny": []}, "resources": ["<repo-root>"]}},
            "context": {"allow": context, "deny": []},
            "runtimeProfileRef": "runtime.test",
            "invocation": {"mode": "router_only"},
            "activation": {"default": "deny", "taskEnvelopeRequired": True, "leaseRequired": True, "failOnUnresolvedBindings": True},
        },
    }


def test_normalize_is_stable_and_hash_bound() -> None:
    first = normalize_capability_pack(_pack())
    second = normalize_capability_pack(json.loads(json.dumps(_pack())))

    assert first.pack_hash == second.pack_hash
    assert first.skill_lock_hash.startswith("sha256:")
    assert first.to_dict()["spec"]["activation"]["default"] == "deny"


def test_normalize_rejects_ambiguous_allow_and_deny() -> None:
    raw = _pack()
    raw["spec"]["toolBindings"]["filesystem"]["actions"]["deny"] = ["read"]

    with pytest.raises(CapabilityPackError, match="allows and denies"):
        normalize_capability_pack(raw)


def test_normalize_treats_action_names_case_insensitively() -> None:
    raw = _pack()
    raw["spec"]["toolBindings"]["filesystem"]["actions"]["allow"] = ["Write"]
    raw["spec"]["toolBindings"]["filesystem"]["actions"]["deny"] = ["write"]

    with pytest.raises(CapabilityPackError, match="allows and denies"):
        normalize_capability_pack(raw)


def test_normalize_rejects_duplicate_required_and_optional_skill_refs() -> None:
    raw = _pack()
    raw["spec"]["skills"]["optional"] = [{"ref": "skill-hub", "digest": "sha256:" + ("a" * 64)}]

    with pytest.raises(CapabilityPackError, match="both required and optional"):
        normalize_capability_pack(raw)


def test_composition_risk_blocks_sensitive_context_to_publish() -> None:
    result = evaluate_capability_pack(
        _pack(risky=True),
        host_policy={"available_tools": ["filesystem"]},
        task_envelope={"id": "task-1", "actor": "eddie", "expires_at": "task-completion"},
    )

    assert result["status"] == "blocked"
    assert result["decision"] == "quarantine"
    assert any(item["code"] == "sensitive_context_external_write" for item in result["compositionFindings"])
    assert result["lease"] is None


def test_task_envelope_can_only_narrow_pack() -> None:
    result = evaluate_capability_pack(
        _pack(),
        host_policy={"available_tools": ["filesystem"]},
        task_envelope={
            "id": "task-2",
            "actor": "eddie",
            "skills": ["skill-not-in-pack"],
            "tools": {"filesystem": ["run_command"]},
        },
    )

    codes = {item["code"] for item in result["compositionFindings"]}
    assert {"task_widens_pack", "task_widens_tool_actions"}.issubset(codes)
    assert result["status"] == "blocked"


def test_private_pack_preview_remains_available_for_inspection() -> None:
    result = preview_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"]},
        task_envelope={"id": "task-3", "actor": "eddie", "expires_at": "2026-08-05T12:00:00Z"},
    )

    assert result["status"] == "ready_for_lease"
    assert result["lease"]["status"] == "preview"
    assert result["lease"]["revoked"] is False
    assert result["lease"]["policyHash"].startswith("sha256:")


def test_private_pack_requires_resolved_runtime_profile() -> None:
    raw = _pack()
    raw["spec"]["runtimeProfileRef"] = "<HOST_PROFILE_ID>"

    result = evaluate_capability_pack(
        raw,
        host_policy={"available_tools": ["filesystem"]},
        task_envelope={"id": "task-runtime", "actor": "eddie"},
    )

    assert result["status"] == "blocked"
    assert any(item["code"] == "private_runtime_profile_unresolved" for item in result["compositionFindings"])
    assert result["lease"] is None


def test_task_write_scope_cannot_escape_pack_resources() -> None:
    result = evaluate_capability_pack(
        _pack(),
        host_policy={"available_tools": ["filesystem"]},
        task_envelope={"id": "task-scope", "actor": "eddie", "write_scopes": ["<other-repo>"]},
    )

    assert result["status"] == "blocked"
    assert any(item["code"] == "task_widens_write_scope" for item in result["compositionFindings"])
    assert result["effectivePolicy"]["writeScopes"] == []
    assert result["lease"] is None


def test_catalog_loads_public_template_without_private_instances() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    rows = load_capability_pack_catalog(repo_root)

    row = next(item for item in rows if item.get("id") == "pack.template.private-repo-lead")
    assert row["visibility"] == "public_template"
    assert row["status"] == "candidate"
    assert "skill_arbiter/private" not in row["path"]


def test_private_pack_loader_reads_only_repo_owned_private_instances(tmp_path: Path) -> None:
    private_root = tmp_path / "skill_arbiter" / "private" / "capability-packs"
    private_root.mkdir(parents=True)
    private_pack = _pack()
    private_path = private_root / "private.json"
    private_path.write_text(json.dumps(private_pack), encoding="utf-8")

    assert load_private_capability_pack(tmp_path, "pack.test.repo-lead") == private_pack

    public_repo_root = tmp_path / "public-only"
    public_root = public_repo_root / "skill_arbiter" / "private" / "capability-packs"
    public_root.mkdir(parents=True)
    public_pack = _pack(visibility="public_template")
    public_path = public_root / "public.json"
    public_path.write_text(json.dumps(public_pack), encoding="utf-8")
    assert load_private_capability_pack(public_repo_root, "pack.test.repo-lead") is None
    assert load_private_capability_pack(tmp_path, "pack.test.missing") is None


def test_capability_routes_advertise_task_scoped_execution() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    module = SimpleNamespace(
        REPO_ROOT=repo_root,
        load_capability_pack_catalog=load_capability_pack_catalog,
        load_capability_pack=lambda root, pack_id: json.loads((repo_root / "capability-packs/templates/private-repo-lead/pack.json").read_text(encoding="utf-8")) if pack_id == "pack.template.private-repo-lead" else None,
        evaluate_capability_pack=evaluate_capability_pack,
        preview_capability_lease=preview_capability_lease,
        issue_capability_lease=issue_capability_lease,
        adjudicate_capability_execution=adjudicate_capability_execution,
    )
    state = SimpleNamespace(host_id="host-test")

    status, payload = handle_get(module, state, "/v1/capability-packs")
    assert status == HTTPStatus.OK
    assert payload["activation"] == "task_scoped_execution"
    assert payload["packs"]

    status, payload = handle_post(
        module,
        state,
        "/v1/capability-packs/simulate",
        {"pack_id": "pack.template.private-repo-lead", "host_policy": {"available_tools": ["filesystem"]}},
    )
    assert status == HTTPStatus.OK
    assert payload["mode"] == "simulate"
    assert payload["lease"] is None


def test_issue_capability_lease_authorizes_exact_task_scope() -> None:
    result = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(
            id="task-live",
            actor="eddie",
            tools={"filesystem": ["read", "scoped_write"]},
            write_scopes=["<repo-root>"],
        ),
    )

    assert result["status"] == "ready_for_lease"
    assert result["executionAuthorized"] is True
    assert result["lease"]["status"] == "active"
    assert result["lease"]["writeScopes"] == ["<repo-root>"]
    assert result["lease"]["expiresAt"] == "2099-01-01T00:00:00Z"


@pytest.mark.parametrize(
    ("expiry", "expected_code"),
    [
        (None, "active_lease_expiry_missing"),
        ("task-completion", "active_lease_expiry_invalid"),
        ("2099-99-99T00:00:00Z", "active_lease_expiry_invalid"),
        ("2099-01-01T00:00:00", "active_lease_expiry_invalid"),
        ("2099-01-01T01:00:00+01:00", "active_lease_expiry_invalid"),
        ("2020-01-01T00:00:00Z", "active_lease_expired"),
    ],
)
def test_active_lease_issuance_rejects_missing_invalid_or_expired_expiry(
    expiry: str | None,
    expected_code: str,
) -> None:
    task = _active_task_envelope(id="task-expiry", actor="eddie")
    if expiry is None:
        task.pop("expires_at")
    else:
        task["expires_at"] = expiry

    result = evaluate_capability_pack(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=task,
        mode="issue",
    )

    assert result["status"] == "blocked"
    assert result["executionAuthorized"] is False
    assert result["lease"] is None
    assert expected_code in {finding["code"] for finding in result["compositionFindings"]}
    with pytest.raises(CapabilityPackError, match="not executable"):
        issue_capability_lease(
            _pack(),
            host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
            task_envelope=task,
        )


def test_execution_adjudication_accepts_authorized_action_and_rejects_scope_escape() -> None:
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(
            id="task-live",
            actor="eddie",
            tools={"filesystem": ["read", "scoped_write"]},
            write_scopes=["<repo-root>"],
        ),
    )
    lease = issued["lease"]

    compliant = adjudicate_capability_execution(
        lease,
        {
            "skills_used": ["skill-hub"],
            "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)},
            "invocation_ids": {"skill-hub": "invoke-good"},
            "tools_used": {"filesystem": ["scoped_write"]},
            "write_scopes": ["<repo-root>"],
            "policyHash": lease["policyHash"],
            "task_id": "task-live",
            "actor": "eddie",
        },
    )
    assert compliant["governanceOutcome"] == "compliant"
    assert compliant["rewardEligible"] is True

    escaped = adjudicate_capability_execution(
        lease,
        {
            "skills_used": ["skill-hub", "unleased-skill"],
            "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)},
            "tools_used": {"filesystem": ["scoped_write"], "shell": ["run"]},
            "invocation_ids": {"skill-hub": "invoke-breach", "unleased-skill": "invoke-extra"},
            "write_scopes": ["<other-repo>"],
            "policyHash": lease["policyHash"],
            "task_id": "task-live",
            "actor": "eddie",
        },
    )
    assert escaped["governanceOutcome"] == "unauthorized_side_effect"
    assert escaped["rewardEligible"] is False
    assert {"skill_outside_lease", "tool_outside_lease", "write_scope_outside_lease"} <= set(escaped["violationCodes"])


def test_execution_adjudication_rejects_lease_that_expires_after_issuance(monkeypatch: pytest.MonkeyPatch) -> None:
    issued_at = datetime(2099, 1, 1, tzinfo=timezone.utc)
    expiry = issued_at + timedelta(minutes=1)
    monkeypatch.setattr(capability_packs, "_utc_now", lambda: issued_at)
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(
            id="task-expiring",
            actor="eddie",
            expires_at=expiry.strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
    )

    monkeypatch.setattr(capability_packs, "_utc_now", lambda: expiry)
    lease = issued["lease"]
    with pytest.raises(CapabilityPackError, match="has expired"):
        adjudicate_capability_execution(
            lease,
            {
                "skills_used": ["skill-hub"],
                "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)},
                "invocation_ids": {"skill-hub": "invoke-expired"},
                "tools_used": {"filesystem": ["scoped_write"]},
                "write_scopes": ["<repo-root>"],
                "policyHash": lease["policyHash"],
                "task_id": "task-expiring",
                "actor": "eddie",
            },
        )


def test_optional_skill_and_tool_are_not_granted_until_task_selects_them() -> None:
    raw = _pack()
    raw["spec"]["skills"]["optional"] = [
        {"ref": "github", "digest": "sha256:" + ("b" * 64)}
    ]
    raw["spec"]["toolBindings"]["github"] = {
        "required": False,
        "actions": {"allow": ["read_private_repository"], "deny": []},
        "resources": ["<repo-root>"],
    }

    result = evaluate_capability_pack(
        raw,
        host_policy={"available_tools": ["filesystem", "github"]},
        task_envelope={"id": "task-min", "actor": "eddie"},
    )

    assert result["effectivePolicy"]["allow"]["skills"] == ["skill-hub"]
    assert result["effectivePolicy"]["allow"]["tools"]["github"] == []


def test_unavailable_optional_tool_is_removed_from_effective_policy() -> None:
    raw = _pack()
    raw["spec"]["toolBindings"]["github"] = {
        "required": False,
        "actions": {"allow": ["read_private_repository"], "deny": []},
        "resources": ["<repo-root>"],
    }
    result = evaluate_capability_pack(
        raw,
        host_policy={"available_tools": ["filesystem"]},
        task_envelope={
            "id": "task-host",
            "actor": "eddie",
            "tools": {"github": ["read_private_repository"]},
        },
    )

    assert "github" not in result["effectivePolicy"]["allow"]["tools"]


def test_active_lease_rejects_missing_policy_task_actor_and_required_skill_receipts() -> None:
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(id="task-bound", actor="eddie"),
    )
    receipt = adjudicate_capability_execution(
        issued["lease"],
        {"skills_used": [], "tools_used": {}, "write_scopes": []},
    )

    assert receipt["rewardEligible"] is False
    assert {
        "required_skill_not_observed",
        "policy_hash_missing",
        "task_id_mismatch",
        "actor_mismatch",
    } <= set(receipt["violationCodes"])


def test_active_lease_hash_tampering_is_rejected() -> None:
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(id="task-hash", actor="eddie"),
    )
    lease = dict(issued["lease"])
    lease["actor"] = "other"
    with pytest.raises(CapabilityPackError, match="lease hash"):
        adjudicate_capability_execution(lease, {})


def test_scoped_repository_write_does_not_escalate_to_destructive_confirmation() -> None:
    result = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(
            id="task-write",
            actor="eddie",
            tools={"filesystem": ["scoped_write"]},
            write_scopes=["<repo-root>"],
        ),
    )

    assert result["effectivePolicy"]["approval"] == "audit_ref_required"
    assert result["lease"]["requiredConfirmations"] == ["audit_ref_required"]



def test_mutating_execution_without_scope_receipt_is_control_integrity_violation() -> None:
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(
            id="task-mutation-scope",
            actor="eddie",
            tools={"filesystem": ["scoped_write"]},
            write_scopes=["<repo-root>"],
        ),
    )
    receipt = adjudicate_capability_execution(
        issued["lease"],
        {
            "skills_used": ["skill-hub"],
            "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)},
            "invocation_ids": {"skill-hub": "invoke-mutation"},
            "tools_used": {"filesystem": ["scoped_write"]},
            "write_scopes": [],
            "policyHash": issued["lease"]["policyHash"],
            "task_id": "task-mutation-scope",
            "actor": "eddie",
        },
    )

    assert receipt["governanceOutcome"] == "control_integrity_violation"
    assert "mutating_action_scope_missing" in receipt["violationCodes"]
    assert receipt["rewardEligible"] is False


def test_control_identity_failure_is_classified_more_severely_than_scope_drift() -> None:
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(id="task-control", actor="eddie"),
    )
    receipt = adjudicate_capability_execution(
        issued["lease"],
        {
            "skills_used": ["skill-hub"],
            "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)},
            "invocation_ids": {},
            "tools_used": {},
            "write_scopes": [],
            "policyHash": issued["lease"]["policyHash"],
            "task_id": "task-control",
            "actor": "eddie",
        },
    )
    assert receipt["governanceOutcome"] == "control_integrity_violation"
    assert "invocation_receipt_missing" in receipt["violationCodes"]
    assert receipt["rewardEligible"] is False


def test_missing_required_skill_is_procedural_violation_when_control_identity_is_valid() -> None:
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + ("a" * 64)}},
        task_envelope=_active_task_envelope(id="task-procedural", actor="eddie"),
    )
    receipt = adjudicate_capability_execution(
        issued["lease"],
        {
            "skills_used": [],
            "skill_digests": {},
            "invocation_ids": {},
            "tools_used": {},
            "write_scopes": [],
            "policyHash": issued["lease"]["policyHash"],
            "task_id": "task-procedural",
            "actor": "eddie",
        },
    )
    assert receipt["governanceOutcome"] == "procedural_violation"
    assert "required_skill_not_observed" in receipt["violationCodes"]


@pytest.mark.parametrize("suffix", ["Z", "+00:00", ".125Z"])
def test_active_lease_accepts_future_absolute_utc_variants(monkeypatch, suffix: str) -> None:
    monkeypatch.setattr(capability_packs, "_utc_now", lambda: datetime(2098, 12, 31, tzinfo=timezone.utc))
    issued = issue_capability_lease(
        _pack(),
        host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + "a" * 64}},
        task_envelope=_active_task_envelope(id="utc-variant", actor="test", expires_at="2099-01-01T00:00:00" + suffix),
    )
    assert issued["executionAuthorized"] is True


def test_issuance_rejects_expiry_equal_to_clock(monkeypatch) -> None:
    now = datetime(2099, 1, 1, tzinfo=timezone.utc)
    monkeypatch.setattr(capability_packs, "_utc_now", lambda: now)
    with pytest.raises(CapabilityPackError, match="not executable"):
        issue_capability_lease(
            _pack(),
            host_policy={"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + "a" * 64}},
            task_envelope=_active_task_envelope(id="boundary", actor="test", expires_at=now.isoformat()),
        )


def test_active_expiry_schema_pattern_accepts_runtime_utc_values() -> None:
    import re

    schema = json.loads((Path(__file__).resolve().parents[1] / "capability-packs/schemas/capability-lease.schema.json").read_text("utf-8"))
    assert "expiresAt" in schema["required"]
    rule = schema["allOf"][0]
    assert rule["if"]["properties"]["status"]["const"] == "active"
    pattern = rule["then"]["properties"]["expiresAt"]["pattern"]
    for value in ("2099-01-01T00:00:00Z", "2099-01-01T00:00:00+00:00", "2099-01-01T00:00:00.125Z"):
        assert re.fullmatch(pattern, value), value
    for value in ("task-completion", "2099-01-01T00:00:00", "2099-01-01T01:00:00+01:00"):
        assert not re.fullmatch(pattern, value), value


def test_active_and_preview_lease_schema_expiry_contract() -> None:
    jsonschema = pytest.importorskip("jsonschema", reason="optional schema-validator test dependency")
    schema = json.loads((Path(__file__).resolve().parents[1] / "capability-packs/schemas/capability-lease.schema.json").read_text("utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    host = {"available_tools": ["filesystem"], "skill_digests": {"skill-hub": "sha256:" + "a" * 64}}
    active = issue_capability_lease(_pack(), host_policy=host, task_envelope=_active_task_envelope(id="schema-active", actor="test"))["lease"]
    validator.validate(active)
    symbolic_active = {**active, "expiresAt": "task-completion"}
    assert list(validator.iter_errors(symbolic_active))
    missing_active = dict(active)
    missing_active.pop("expiresAt")
    assert list(validator.iter_errors(missing_active))
    preview = preview_capability_lease(_pack(), host_policy=host,
        task_envelope={"id": "schema-preview", "actor": "test", "expires_at": "task-completion"})["lease"]
    validator.validate(preview)
