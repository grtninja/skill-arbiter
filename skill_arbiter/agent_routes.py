from __future__ import annotations

from http import HTTPStatus
from pathlib import Path
import sqlite3
from types import ModuleType

from .capability_packs import normalize_capability_pack
from .outcome_semantics import build_outcome_semantics


def _capability_pack_raw(module: ModuleType, payload: dict[str, object]) -> dict[str, object]:
    """Resolve an inline pack or a repo-owned template for governed task execution."""
    inline = payload.get("pack") or payload.get("manifest")
    if isinstance(inline, dict):
        return inline
    pack_id = str(payload.get("pack_id") or payload.get("packId") or "").strip()
    if not pack_id:
        raise ValueError("pack or pack_id is required")
    raw = module.load_capability_pack(module.REPO_ROOT, pack_id)
    if raw is None:
        raise FileNotFoundError(f"capability pack not found: {pack_id}")
    return raw


def _capability_pack_for_issue(module: ModuleType, payload: dict[str, object]) -> dict[str, object]:
    """Resolve active issuance only from a matching repo-owned private instance."""
    inline = payload.get("pack") or payload.get("manifest")
    submitted = normalize_capability_pack(inline) if isinstance(inline, dict) else None
    requested_id = str(payload.get("pack_id") or payload.get("packId") or "").strip()
    if submitted is not None:
        if requested_id and requested_id != submitted.pack_id:
            raise ValueError("pack_id does not match inline capability pack id")
        pack_id = submitted.pack_id
    else:
        pack_id = requested_id
    if not pack_id:
        raise ValueError("pack or pack_id is required")

    loader = getattr(module, "load_private_capability_pack", None)
    repo_root = getattr(module, "REPO_ROOT", None)
    if not callable(loader) or repo_root is None:
        raise ValueError("repo-owned private capability pack loader is unavailable")
    trusted_raw = loader(repo_root, pack_id)
    if not isinstance(trusted_raw, dict):
        raise ValueError(f"repo-owned private capability pack not found: {pack_id}")
    trusted = normalize_capability_pack(trusted_raw)
    if trusted.pack_id != pack_id or trusted.visibility not in {"private", "private_instance"}:
        raise ValueError(f"pack is not an eligible repo-owned private instance: {pack_id}")
    if submitted is not None and submitted.pack_hash != trusted.pack_hash:
        raise ValueError(f"inline capability pack does not match repo-owned private instance: {pack_id}")
    return trusted_raw


def _capability_pack_audit(module: ModuleType, state, *, event_type: str, subject: str, detail: str, evidence_codes: list[str]) -> None:
    append = getattr(module, "append_audit_event", None)
    event_type_cls = getattr(module, "AuditEvent", None)
    if callable(append) and callable(event_type_cls):
        append(
            event_type_cls(
                event_type=event_type,
                subject=subject,
                detail=detail,
                host_id=state.host_id,
                evidence_codes=evidence_codes[:6],
            )
        )


def _parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _process_policy_db_error(exc: sqlite3.OperationalError) -> tuple[HTTPStatus, dict]:
    detail = str(exc)
    if "locked" in detail.lower():
        return HTTPStatus.SERVICE_UNAVAILABLE, {"error": "process_policy_db_locked", "detail": detail}
    return HTTPStatus.BAD_REQUEST, {"error": "process_policy_db_error", "detail": detail}


def handle_get(module: ModuleType, state, path: str) -> tuple[HTTPStatus, dict]:
    if path == "/v1/health":
        return HTTPStatus.OK, state.health()
    if path == "/v1/ready":
        return HTTPStatus.OK, state.ready()
    if path == "/v1/about":
        return HTTPStatus.OK, module.about_payload(state.host_id)
    if path == "/v1/privacy/status":
        checks = state.load_self_checks() or state.run_self_checks()
        return HTTPStatus.OK, {
            "host_id": state.host_id,
            "privacy_passed": checks.get("privacy_passed", False),
            "privacy_findings": checks.get("privacy_findings", []),
        }
    if path == "/v1/inventory/skills":
        inventory = module.load_cached_inventory()
        return HTTPStatus.OK, {"host_id": state.host_id, "skills": inventory.get("skills", [])}
    if path == "/v1/inventory/sources":
        inventory = module.load_cached_inventory()
        return HTTPStatus.OK, {"host_id": state.host_id, "sources": inventory.get("sources", [])}
    if path == "/v1/incidents":
        inventory = module.load_cached_inventory()
        return HTTPStatus.OK, {"host_id": state.host_id, "incidents": inventory.get("incidents", [])}
    if path == "/v1/audit-log":
        return HTTPStatus.OK, {"host_id": state.host_id, "events": module.read_audit_events()}
    if path == "/v1/skill-game/status":
        inventory = module.load_cached_inventory()
        payload = module.skill_game_status_payload(inventory)
        payload["actual_skill_usage"] = module.skill_usage_status_payload(recent=20)
        return HTTPStatus.OK, {"host_id": state.host_id, **payload}
    if path == "/v1/skill-usage/status":
        return HTTPStatus.OK, {"host_id": state.host_id, **module.skill_usage_status_payload(recent=50)}
    if path == "/v1/quests/status":
        inventory = module.load_cached_inventory()
        return HTTPStatus.OK, {"host_id": state.host_id, **module.quest_status_payload(inventory)}
    if path == "/v1/analytics/skill-usage":
        # Canonical per-skill analytics: the shared taxonomy aggregated from
        # the shared ledger. Every surface reads this — one definition of a
        # "skill run", one identity per skill, no per-surface taxonomies.
        return HTTPStatus.OK, {"host_id": state.host_id, **module.skill_usage_summary()}
    if path == "/v1/collaboration/status":
        inventory = module.load_cached_inventory()
        payload = module.collaboration_status_payload(inventory)
        payload["stack_runtime"] = module.stack_runtime_snapshot(fallback_events=payload.get("recent_events", []))
        return HTTPStatus.OK, {"host_id": state.host_id, **payload}
    if path == "/v1/agent-runtime/status":
        inventory = module.load_cached_inventory()
        payload = module.stack_runtime_snapshot(force_refresh=True, refresh_local_supervision=True)
        return HTTPStatus.OK, {
            "host_id": state.host_id,
            "skill_count": int(inventory.get("skill_count") or 0),
            "incident_count": int(inventory.get("incident_count") or 0),
            "advisor_note": str(inventory.get("advisor_note") or ""),
            "stack_runtime": payload,
        }
    if path == "/v1/core-app/evidence":
        return HTTPStatus.OK, module.build_core_app_evidence_snapshot()
    if path == "/v1/process-policy/status":
        try:
            return HTTPStatus.OK, {"host_id": state.host_id, **module.process_policy_status()}
        except sqlite3.OperationalError as exc:
            status, payload = _process_policy_db_error(exc)
            return status, {"host_id": state.host_id, **payload}
    if path == "/v1/mitigation/cases":
        return HTTPStatus.OK, {"host_id": state.host_id, "cases": module.list_cases()}
    if path == "/v1/public-readiness":
        return HTTPStatus.OK, module.load_cached_public_readiness()
    if path == "/v1/capability-packs":
        return HTTPStatus.OK, {
            "host_id": state.host_id,
            "activation": "task_scoped_execution",
            "packs": module.load_capability_pack_catalog(module.REPO_ROOT),
        }
    if path.startswith("/v1/capability-packs/"):
        suffix = path[len("/v1/capability-packs/") :].strip("/")
        if suffix.endswith("/effective-policy"):
            pack_id = suffix[: -len("/effective-policy")].strip("/")
            if not pack_id:
                return HTTPStatus.NOT_FOUND, {"error": "not_found"}
            raw = module.load_capability_pack(module.REPO_ROOT, pack_id)
            if raw is None:
                raise FileNotFoundError(f"capability pack not found: {pack_id}")
            result = module.evaluate_capability_pack(raw, host_policy={"host_id": state.host_id}, mode="effective_policy_preview")
            return HTTPStatus.OK, {"host_id": state.host_id, **result}
        if suffix:
            raw = module.load_capability_pack(module.REPO_ROOT, suffix)
            if raw is None:
                raise FileNotFoundError(f"capability pack not found: {suffix}")
            return HTTPStatus.OK, {"host_id": state.host_id, "activation": "task_scoped_execution", "pack": raw}
    if path == "/v1/capability-leases":
        return HTTPStatus.OK, {
            "host_id": state.host_id,
            "leases": [],
            "status": "task_scoped_issue_supported",
            "issue_route": "/v1/capability-leases/issue",
            "adjudicate_route": "/v1/capability-leases/adjudicate",
        }
    return HTTPStatus.NOT_FOUND, {"error": "not_found"}


def handle_post(module: ModuleType, state, path: str, payload: dict[str, object]) -> tuple[HTTPStatus, dict]:
    if path == "/v1/self-checks/run":
        return HTTPStatus.OK, state.run_self_checks()
    if path == "/v1/inventory/refresh":
        return HTTPStatus.OK, state.inventory_refresh(force=True)
    if path == "/v1/public-readiness/run":
        return HTTPStatus.OK, state.public_readiness()
    if path == "/v1/skill-usage/record":
        result = module.record_skill_usage(
            skill_id=str(payload.get("skill_id") or ""),
            operation=str(payload.get("operation") or ""),
            source=str(payload.get("source") or ""),
            invocation_id=str(payload.get("invocation_id") or ""),
            instruction_sha256=str(payload.get("instruction_sha256") or ""),
            actor=str(payload.get("actor") or ""),
            task_id=str(payload.get("task_id") or ""),
            phase=str(payload.get("phase") or "invoked"),
            governance_outcome=str(payload.get("governance_outcome") or "unverified"),
            evidence=[str(item) for item in (payload.get("evidence") or [])],
            dry_run=_parse_bool(payload.get("dry_run")),
        )
        event = result.get("event") if isinstance(result.get("event"), dict) else {}
        module.append_audit_event(
            module.AuditEvent(
                event_type="skill_invocation",
                subject=str(event.get("skill_id") or "unknown"),
                detail=f"recorded real skill invocation operation={event.get('operation', 'unknown')}",
                host_id=state.host_id,
                evidence_codes=[
                    str(event.get("governance_outcome") or "unverified"),
                    str(event.get("source") or "unknown"),
                ],
            )
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/skill-game/record":
        inventory = module.load_cached_inventory()
        task = str(payload.get("task") or "").strip()
        if not task:
            raise ValueError("task is required")
        required_skills = [str(item).strip() for item in (payload.get("required_skills") or []) if str(item).strip()]
        declared_used_skills = [str(item).strip() for item in (payload.get("used_skills") or []) if str(item).strip()]
        enforcer_pass = payload.get("enforcer_pass")
        if enforcer_pass not in {None, True, False}:
            raise ValueError("enforcer_pass must be true, false, or null")
        raw_execution_receipt = payload.get("execution_receipt") if isinstance(payload.get("execution_receipt"), dict) else {}
        verified_execution_receipt = module.verify_execution_receipt(raw_execution_receipt) if raw_execution_receipt else {}
        observed_used_skills = [
            str(item).strip()
            for item in (verified_execution_receipt.get("observedSkills") or [])
            if str(item).strip()
        ]
        governance_outcome = str(
            verified_execution_receipt.get("governanceOutcome") or "unverified"
        ).strip().lower()
        reward_eligible = bool(
            verified_execution_receipt.get("receiptVerified") is True
            and verified_execution_receipt.get("rewardEligible") is True
            and governance_outcome == "compliant"
            and enforcer_pass is True
        )
        result = module.record_skill_game_payload(
            inventory=inventory,
            task=task,
            required_skills=required_skills,
            used_skills=observed_used_skills,
            arbiter_report=str(payload.get("arbiter_report") or ""),
            audit_report=str(payload.get("audit_report") or ""),
            enforcer_pass=enforcer_pass,
            dry_run=_parse_bool(payload.get("dry_run")),
            context={
                "governance_outcome": governance_outcome,
                "reward_eligible": reward_eligible,
                "violation_codes": list(verified_execution_receipt.get("violationCodes") or []),
                "execution_receipt_id": str(
                    verified_execution_receipt.get("execution_receipt_id")
                    or verified_execution_receipt.get("receipt_id")
                    or ""
                ),
                "declared_skills_used": declared_used_skills,
            },
        )
        module.append_audit_event(
            module.AuditEvent(
                event_type="skill_game_record",
                subject=task,
                detail=f"recorded skill-game event clear_run={str(result.get('clear_run', False)).lower()}",
                host_id=state.host_id,
                evidence_codes=[str(item.get("category") or "") for item in result.get("breakdown", [])[:6]],
            )
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/quests/record":
        inventory = module.load_cached_inventory()
        request_text = str(payload.get("request") or "").strip()
        outcome = str(payload.get("outcome") or "success").strip().lower()
        if not request_text:
            raise ValueError("request is required")
        deliverables = [str(item).strip() for item in (payload.get("deliverables") or []) if str(item).strip()]
        evidence = [str(item).strip() for item in (payload.get("evidence") or []) if str(item).strip()]
        final_outcome = str(payload.get("final_outcome") or "")
        critic_raw = payload.get("critic_pass")
        if critic_raw not in {None, True, False}:
            raise ValueError("critic_pass must be true, false, or null")
        raw_execution_receipt = payload.get("execution_receipt") if isinstance(payload.get("execution_receipt"), dict) else {}
        verified_execution_receipt = module.verify_execution_receipt(raw_execution_receipt) if raw_execution_receipt else {}
        result = module.record_quest_payload(
            inventory=inventory,
            host_id=state.host_id,
            request=request_text,
            outcome=outcome,
            skills_used=[str(item).strip() for item in (payload.get("skills_used") or []) if str(item).strip()],
            required_skills=[str(item).strip() for item in (payload.get("required_skills") or []) if str(item).strip()],
            repo_scope=[str(item).strip() for item in (payload.get("repo_scope") or []) if str(item).strip()],
            checkpoints=[item for item in (payload.get("checkpoints") or []) if isinstance(item, dict)],
            steps=[item for item in (payload.get("steps") or []) if isinstance(item, dict)],
            quest_id=str(payload.get("quest_id") or ""),
            chain_id=str(payload.get("chain_id") or ""),
            title=str(payload.get("title") or ""),
            final_outcome=final_outcome,
            deliverables=deliverables,
            evidence=evidence,
            meta_harness=bool(payload.get("meta_harness")),
            enforcer_pass=payload.get("enforcer_pass") if payload.get("enforcer_pass") in {None, True, False} else None,
            governance_outcome=str(payload.get("governance_outcome") or "unverified"),
            execution_receipt=verified_execution_receipt or None,
            dry_run=_parse_bool(payload.get("dry_run")),
            critic_pass=critic_raw,
            agent_id=str(payload.get("agent_id") or "")[:64],
        )
        quest_payload = result.get("quest")
        if isinstance(quest_payload, dict):
            quest_payload["outcome_semantics"] = build_outcome_semantics(
                str(quest_payload.get("outcome") or outcome),
                scope="quest",
                final_outcome=str(quest_payload.get("final_outcome") or ""),
                deliverables=[str(item).strip() for item in (quest_payload.get("deliverables") or []) if str(item).strip()],
                evidence=[str(item).strip() for item in (quest_payload.get("evidence") or []) if str(item).strip()],
            )
        module.append_audit_event(
            module.AuditEvent(
                event_type="quest_record",
                subject=str(result.get("quest", {}).get("quest_id") or request_text),
                detail=f"recorded quest outcome={outcome}",
                host_id=state.host_id,
                evidence_codes=[str(item.get("skill") or "") for item in result.get("quest", {}).get("skill_xp_awards", [])[:6]],
            )
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/collaboration/record":
        inventory = module.load_cached_inventory()
        task = str(payload.get("task") or "").strip()
        outcome = str(payload.get("outcome") or "success").strip()
        if not task:
            raise ValueError("task is required")
        proposed_skill_work = [item for item in (payload.get("proposed_skill_work") or []) if isinstance(item, dict)]
        result = module.record_collaboration_payload(
            inventory=inventory,
            host_id=state.host_id,
            task=task,
            outcome=outcome,
            collaborators=[str(item).strip() for item in (payload.get("collaborators") or []) if str(item).strip()],
            repo_scope=[str(item).strip() for item in (payload.get("repo_scope") or []) if str(item).strip()],
            skills_used=[str(item).strip() for item in (payload.get("skills_used") or []) if str(item).strip()],
            proposed_skill_work=proposed_skill_work,
            note=str(payload.get("note") or ""),
            stability=str(payload.get("stability") or "emerging"),
            dry_run=_parse_bool(payload.get("dry_run")),
        )
        event_payload = result.get("event")
        if isinstance(event_payload, dict):
            normalized_work = [item for item in (event_payload.get("proposed_skill_work") or []) if isinstance(item, dict)]
            event_payload["outcome_semantics"] = build_outcome_semantics(
                str(event_payload.get("outcome") or outcome),
                scope="collaboration",
                final_outcome=str(event_payload.get("note") or ""),
                deliverables=[str(item.get("name") or "").strip() for item in normalized_work if str(item.get("name") or "").strip()],
                evidence=[str(item).strip() for item in (event_payload.get("skills_used") or []) if str(item).strip()],
            )
        module.append_audit_event(
            module.AuditEvent(
                event_type="collaboration_record",
                subject=task,
                detail=f"recorded collaboration outcome={outcome}",
                host_id=state.host_id,
                evidence_codes=[str(item.get("action") or "") for item in result.get("recommended_skill_work", [])[:6]],
            )
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/mitigation/plan":
        subject = str(payload.get("subject") or "").strip()
        if not subject:
            raise ValueError("subject is required")
        return HTTPStatus.OK, {"host_id": state.host_id, "case": module.plan_case(subject)}
    if path == "/v1/process-policy/enforce":
        try:
            result = module.enforce_denied_processes(dry_run=_parse_bool(payload.get("dry_run")))
        except sqlite3.OperationalError as exc:
            return _process_policy_db_error(exc)
        return HTTPStatus.OK, {
            "host_id": state.host_id,
            **result,
        }
    if path == "/v1/process-policy/limit":
        executable = str(payload.get("executable") or "").strip()
        if not executable:
            raise ValueError("executable is required")
        try:
            result = module.set_executable_limit(
                executable,
                action=str(payload.get("action") or "kill_excess"),
                max_instances=int(payload.get("max_instances") if payload.get("max_instances") is not None else 1),
                max_age_seconds=int(payload.get("max_age_seconds") if payload.get("max_age_seconds") is not None else 45),
                reason=str(payload.get("reason") or ""),
                source="agent_http",
            )
        except sqlite3.OperationalError as exc:
            return _process_policy_db_error(exc)
        return HTTPStatus.OK, {"host_id": state.host_id, "policy": result}
    if path == "/v1/process-policy/deny":
        executable = str(payload.get("executable") or "").strip()
        if not executable:
            raise ValueError("executable is required")
        try:
            result = module.deny_executable(
                executable,
                reason=str(payload.get("reason") or ""),
                source="agent_http",
            )
        except sqlite3.OperationalError as exc:
            return _process_policy_db_error(exc)
        return HTTPStatus.OK, {"host_id": state.host_id, "policy": result}
    if path == "/v1/mitigation/execute":
        case_id = str(payload.get("case_id") or "").strip()
        action = str(payload.get("action") or "").strip()
        if not case_id or not action:
            raise ValueError("case_id and action are required")
        return HTTPStatus.OK, {
            "host_id": state.host_id,
            **module.execute_case_action(case_id, action, skills_root=state.skills_root, candidate_root=state.candidate_root),
        }
    if path == "/v1/admission/evaluate":
        return HTTPStatus.OK, state.evaluate_skill(payload)
    if path in {"/v1/capability-packs/evaluate", "/v1/capability-packs/simulate"}:
        raw = _capability_pack_raw(module, payload)
        result = module.evaluate_capability_pack(
            raw,
            host_policy=payload.get("host_policy") if isinstance(payload.get("host_policy"), dict) else None,
            task_envelope=payload.get("task_envelope") if isinstance(payload.get("task_envelope"), dict) else None,
            mode="evaluate" if path.endswith("/evaluate") else "simulate",
        )
        _capability_pack_audit(
            module,
            state,
            event_type="capability_pack_evaluate",
            subject=str(result.get("pack", {}).get("metadata", {}).get("id") or "capability-pack"),
            detail=f"evaluated capability pack status={result.get('status', 'unknown')}",
            evidence_codes=[str(item.get("code") or "") for item in result.get("compositionFindings", []) if isinstance(item, dict)],
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/capability-leases/preview":
        raw = _capability_pack_raw(module, payload)
        result = module.preview_capability_lease(
            raw,
            host_policy=payload.get("host_policy") if isinstance(payload.get("host_policy"), dict) else None,
            task_envelope=payload.get("task_envelope") if isinstance(payload.get("task_envelope"), dict) else None,
        )
        _capability_pack_audit(
            module,
            state,
            event_type="capability_lease_preview",
            subject=str(result.get("pack", {}).get("metadata", {}).get("id") or "capability-pack"),
            detail=f"previewed capability lease status={result.get('status', 'unknown')}",
            evidence_codes=[str(item.get("code") or "") for item in result.get("compositionFindings", []) if isinstance(item, dict)],
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/capability-leases/issue":
        raw = _capability_pack_for_issue(module, payload)
        result = module.issue_capability_lease(
            raw,
            host_policy=payload.get("host_policy") if isinstance(payload.get("host_policy"), dict) else None,
            task_envelope=payload.get("task_envelope") if isinstance(payload.get("task_envelope"), dict) else None,
        )
        _capability_pack_audit(
            module,
            state,
            event_type="capability_lease_issued",
            subject=str(result.get("pack", {}).get("metadata", {}).get("id") or "capability-pack"),
            detail="issued executable task-scoped capability lease",
            evidence_codes=["execution_authorized"],
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/capability-leases/adjudicate":
        lease_payload = payload.get("lease")
        execution_receipt = payload.get("execution_receipt")
        if not isinstance(lease_payload, dict) or not isinstance(execution_receipt, dict):
            raise ValueError("lease and execution_receipt objects are required")
        result = module.adjudicate_capability_execution(lease_payload, execution_receipt)
        invocation_ids = result.get("invocationIds") if isinstance(result.get("invocationIds"), dict) else {}
        skill_digests = result.get("skillDigests") if isinstance(result.get("skillDigests"), dict) else {}
        governance_outcome = str(result.get("governanceOutcome") or "unverified")
        task_id = str(result.get("taskEnvelopeId") or lease_payload.get("taskEnvelopeId") or "")
        actor = str(result.get("actor") or lease_payload.get("actor") or "")
        receipt_binding_failures: list[str] = []
        for skill_id in result.get("observedSkills", []) if isinstance(result.get("observedSkills"), list) else []:
            invocation_id = str(invocation_ids.get(skill_id) or "").strip()
            instruction_digest = str(skill_digests.get(skill_id) or "").strip()
            if not invocation_id or not instruction_digest.startswith("sha256:"):
                receipt_binding_failures.append(f"usage_receipt_identity_missing:{skill_id}")
                continue
            try:
                module.record_skill_usage(
                    skill_id=str(skill_id),
                    operation="invoke",
                    source="pc_control_skill_frontdoor",
                    invocation_id=invocation_id,
                    instruction_sha256=instruction_digest.split(":", 1)[1],
                    actor=actor,
                    task_id=task_id,
                    phase="adjudicated",
                    governance_outcome=governance_outcome,
                    evidence=[str(item) for item in result.get("violationCodes", [])],
                    trusted_adjudication=True,
                )
            except ValueError:
                receipt_binding_failures.append(f"unbound_invocation_receipt:{skill_id}")
        if receipt_binding_failures:
            existing_codes = [str(item) for item in result.get("violationCodes", [])]
            for code in receipt_binding_failures:
                if code not in existing_codes:
                    existing_codes.append(code)
            result["violationCodes"] = existing_codes
            result["governanceOutcome"] = "control_integrity_violation"
            result["rewardEligible"] = False
            governance_outcome = "control_integrity_violation"
        _capability_pack_audit(
            module,
            state,
            event_type="capability_execution_adjudicated",
            subject=str(lease_payload.get("taskEnvelopeId") or "capability-execution"),
            detail=f"adjudicated capability execution governance={result.get('governanceOutcome', 'unknown')}",
            evidence_codes=[str(item) for item in result.get("violationCodes", [])[:6]],
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    if path == "/v1/quarantine/apply":
        skill_name = str(payload.get("skill_name") or "").strip()
        if not skill_name:
            raise ValueError("skill_name is required")
        decision = module.apply_quarantine(skill_name, state.skills_root)
        incident = module.IncidentRecord(
            incident_id=f"quarantine-{skill_name}",
            category="quarantine",
            severity="high",
            subject=skill_name,
            summary="skill quarantined and blacklisted",
            host_id=state.host_id,
            requires_confirmation=False,
            evidence_codes=decision.evidence_codes,
        )
        return HTTPStatus.OK, {"decision": decision.to_dict(), "incident": incident.to_dict()}
    if path == "/v1/quarantine/release":
        skill_name = str(payload.get("skill_name") or "").strip()
        if not skill_name:
            raise ValueError("skill_name is required")
        return HTTPStatus.OK, {"decision": module.release_quarantine(skill_name, state.skills_root).to_dict()}
    if path == "/v1/review/accept":
        subject = str(payload.get("subject") or "").strip()
        if not subject:
            raise ValueError("subject is required")
        inventory = module.load_cached_inventory()
        row = next((item for item in inventory.get("skills", []) if item.get("name") == subject), None)
        if row is None:
            raise FileNotFoundError(f"skill not found in inventory: {subject}")
        decision = module.accept_subject(
            subject,
            review_fingerprint=str(row.get("review_fingerprint") or "").strip(),
            ownership=str(row.get("ownership") or ""),
            legitimacy_status=str(row.get("legitimacy_status") or ""),
            reason=str(row.get("legitimacy_reason") or "accepted reviewed subject on local host"),
        )
        return HTTPStatus.OK, {"decision": decision.to_dict()}
    if path == "/v1/review/revoke":
        subject = str(payload.get("subject") or "").strip()
        if not subject:
            raise ValueError("subject is required")
        return HTTPStatus.OK, {"decision": module.revoke_subject(subject).to_dict()}
    if path == "/v1/actions/confirm":
        action = str(payload.get("action") or "").strip()
        if action == "delete_skill":
            skill_name = str(payload.get("skill_name") or "").strip()
            return HTTPStatus.OK, {"decision": module.confirm_delete_skill(skill_name, state.skills_root).to_dict()}
        if action == "kill_process":
            pid = int(payload.get("pid") or 0)
            return HTTPStatus.OK, {"decision": module.confirm_kill_process(pid).to_dict()}
        raise ValueError(f"unsupported action: {action}")
    if path == "/v1/private/sealed-skill/run":
        user_text = str(payload.get("user_text") or "").strip()
        if not user_text:
            raise ValueError("user_text is required")
        identity_file = str(payload.get("identity_file") or "").strip()
        if identity_file:
            identity_path = Path(identity_file)
        else:
            from .private import default_sealed_private_identity_path

            identity_path = default_sealed_private_identity_path()
        requested_skill = str(payload.get("requested_skill") or "").strip() or None
        from .private import run_sealed_private_skill

        result = run_sealed_private_skill(
            user_text,
            identity_file=identity_path,
            requested_skill=requested_skill,
        )
        return HTTPStatus.OK, {"host_id": state.host_id, **result}
    return HTTPStatus.NOT_FOUND, {"error": "not_found"}
