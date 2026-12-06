"""Governed capability-pack contracts for task-scoped full-action execution.

Capability packs are the composition layer above individual skills. The module
normalizes a public-safe template or private instance, computes the exact
effective policy for the operator's task envelope, and can issue a hash-bound
active lease for the owning runtime to execute. Evaluation and preview remain
available for inspection, but they are not terminal substitutes for authorized
work.

The implementation uses only the standard library so it can run in the
loopback agent before optional runtime integrations are available.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Mapping, Sequence


API_VERSION = "skill-arbiter.dev/v1alpha1"
PACK_KIND = "GovernedCapabilityPack"
LEASE_KIND = "CapabilityLease"
INVOCATION_MODES = {
    "explicit_only",
    "router_only",
    "implicit_allowed",
    "mandatory_guardrail",
}
VISIBILITIES = {"public_template", "private", "private_instance"}
APPROVAL_ORDER = {
    "none": 0,
    "audit_ref_required": 1,
    "owner_confirmation_required": 2,
    "full_readmission_required": 3,
}
SENSITIVE_CONTEXT = {
    "credentials",
    "credential_context",
    "secrets",
    "private_email",
    "personal_life_context",
    "employment_context",
    "client_material",
}
EXTERNAL_ACTIONS = {
    "publish",
    "public_write",
    "modify_public_repository",
    "push",
    "merge_pull_request",
    "send_email",
    "network_egress",
    "external_write",
    "comment_public_pull_request",
}
MUTATING_ACTION_HINTS = EXTERNAL_ACTIONS | {
    "write",
    "scoped_write",
    "delete",
    "kill_process",
    "process_control",
    "run_command",
}
DESTRUCTIVE_ACTION_HINTS = {
    "delete",
    "kill_process",
    "force_delete",
    "force_kill",
    "destroy",
    "purge",
}
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]{0,127}$")
_SHA256_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_UTC_EXPIRY_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)$"
)


class CapabilityPackError(ValueError):
    """Raised when a pack would be unsafe or ambiguous to evaluate."""


def _as_text(value: object, field_name: str, *, required: bool = True) -> str:
    text = str(value or "").strip()
    if required and not text:
        raise CapabilityPackError(f"{field_name} is required")
    return text


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_utc_expiry(value: object) -> datetime:
    """Parse an absolute UTC expiry required by executable capability leases."""

    raw = _as_text(value, "expiresAt")
    if not _UTC_EXPIRY_RE.fullmatch(raw):
        raise CapabilityPackError("expiresAt must be an RFC3339 UTC timestamp")
    normalized = f"{raw[:-1]}+00:00" if raw.endswith("Z") else raw
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise CapabilityPackError("expiresAt must be an RFC3339 UTC timestamp") from exc
    if (
        parsed.tzinfo is None
        or parsed.utcoffset() is None
        or parsed.utcoffset().total_seconds() != 0
    ):
        raise CapabilityPackError("expiresAt must be an RFC3339 UTC timestamp")
    return parsed.astimezone(timezone.utc)


def _as_string_list(value: object, field_name: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise CapabilityPackError(f"{field_name} must be a list")
    result: list[str] = []
    for item in value:
        text = str(item or "").strip()
        if text and text not in result:
            result.append(text)
    return tuple(result)


def _as_action_list(value: object, field_name: str) -> tuple[str, ...]:
    return tuple(item.lower() for item in _as_string_list(value, field_name))


def _ensure_id(value: str, field_name: str) -> str:
    if not _ID_RE.fullmatch(value):
        raise CapabilityPackError(f"{field_name} must use a stable lowercase id")
    return value


def _jsonable(value: object) -> object:
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(item) for item in value]
    return value


def canonical_json(value: object) -> str:
    return json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_digest(value: object) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SkillReference:
    ref: str
    digest: str = ""
    required: bool = True

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {"ref": self.ref, "required": self.required}
        if self.digest:
            payload["digest"] = self.digest
        return payload


@dataclass(frozen=True)
class ToolBinding:
    name: str
    required: bool = False
    allow_actions: tuple[str, ...] = ()
    deny_actions: tuple[str, ...] = ()
    resources: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "required": self.required,
            "actions": {"allow": list(self.allow_actions), "deny": list(self.deny_actions)},
            "resources": list(self.resources),
        }


@dataclass(frozen=True)
class GovernedCapabilityPack:
    api_version: str
    kind: str
    pack_id: str
    version: str
    owner: str
    visibility: str
    template_ref: str
    role_ref: str
    company_pack_ref: str
    workflow_pack_refs: tuple[str, ...]
    required_skills: tuple[SkillReference, ...]
    optional_skills: tuple[SkillReference, ...]
    tool_bindings: tuple[ToolBinding, ...]
    context_allow: tuple[str, ...]
    context_deny: tuple[str, ...]
    runtime_profile_ref: str
    invocation_mode: str
    approvals: dict[str, str]
    activation: dict[str, object]
    negative_capabilities: tuple[str, ...]
    evidence_obligations: tuple[str, ...]
    provenance: dict[str, object]
    raw: dict[str, object] = field(repr=False, compare=False)

    @property
    def all_skills(self) -> tuple[SkillReference, ...]:
        return self.required_skills + self.optional_skills

    def to_dict(self) -> dict[str, object]:
        return {
            "apiVersion": self.api_version,
            "kind": self.kind,
            "metadata": {
                "id": self.pack_id,
                "version": self.version,
                "owner": self.owner,
                "visibility": self.visibility,
                "templateRef": self.template_ref,
                "provenance": dict(self.provenance),
            },
            "spec": {
                "roleRef": self.role_ref,
                "companyPackRef": self.company_pack_ref,
                "workflowPackRefs": list(self.workflow_pack_refs),
                "skills": {
                    "required": [item.to_dict() for item in self.required_skills],
                    "optional": [item.to_dict() for item in self.optional_skills],
                },
                "toolBindings": {item.name: item.to_dict() for item in self.tool_bindings},
                "context": {"allow": list(self.context_allow), "deny": list(self.context_deny)},
                "runtimeProfileRef": self.runtime_profile_ref,
                "invocation": {"mode": self.invocation_mode, "implicitActivation": self.invocation_mode == "implicit_allowed"},
                "approvals": dict(self.approvals),
                "activation": dict(self.activation),
                "negativeCapabilities": list(self.negative_capabilities),
                "evidenceObligations": list(self.evidence_obligations),
            },
        }

    @property
    def pack_hash(self) -> str:
        return sha256_digest(self.to_dict())

    @property
    def skill_lock_hash(self) -> str:
        return sha256_digest([item.to_dict() for item in self.all_skills])


@dataclass(frozen=True)
class CapabilityLease:
    pack_id: str
    pack_version: str
    task_envelope_id: str
    actor: str
    effective_skills: tuple[str, ...]
    required_skills: tuple[str, ...]
    skill_digests: dict[str, str]
    effective_tools: dict[str, tuple[str, ...]]
    effective_context: tuple[str, ...]
    write_scopes: tuple[str, ...]
    required_confirmations: tuple[str, ...]
    policy_hash: str
    skill_lock_hash: str
    audit_ref: str
    expires_at: str
    revoked: bool = False
    status: str = "preview"

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "apiVersion": API_VERSION,
            "kind": LEASE_KIND,
            "packRef": {"id": self.pack_id, "version": self.pack_version},
            "taskEnvelopeId": self.task_envelope_id,
            "actor": self.actor,
            "effectiveSkills": list(self.effective_skills),
            "requiredSkills": list(self.required_skills),
            "skillDigests": dict(self.skill_digests),
            "effectiveTools": {key: list(value) for key, value in self.effective_tools.items()},
            "effectiveContext": list(self.effective_context),
            "writeScopes": list(self.write_scopes),
            "requiredConfirmations": list(self.required_confirmations),
            "policyHash": self.policy_hash,
            "skillLockHash": self.skill_lock_hash,
            "auditRef": self.audit_ref,
            "expiresAt": self.expires_at,
            "revoked": self.revoked,
            "status": "revoked" if self.revoked else self.status,
        }
        payload["leaseHash"] = sha256_digest(payload)
        return payload


def _metadata_and_spec(raw: Mapping[str, object]) -> tuple[Mapping[str, object], Mapping[str, object]]:
    metadata = raw.get("metadata")
    spec = raw.get("spec")
    if isinstance(metadata, Mapping) and isinstance(spec, Mapping):
        return metadata, spec
    # A flat object is accepted for small API clients, but is normalized to the
    # manifest shape before hashing.
    return raw, raw


def _skill_refs(value: object, field_name: str, *, required: bool) -> tuple[SkillReference, ...]:
    if value is None:
        return ()
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise CapabilityPackError(f"{field_name} must be a list")
    result: list[SkillReference] = []
    seen: dict[str, SkillReference] = {}
    for item in value:
        if isinstance(item, Mapping):
            ref = _ensure_id(_as_text(item.get("ref"), f"{field_name}.ref"), f"{field_name}.ref")
            digest = _as_text(item.get("digest"), f"{field_name}.digest", required=False).lower()
            if digest and not _SHA256_DIGEST_RE.fullmatch(digest):
                raise CapabilityPackError(f"{field_name}.digest must be sha256:<64 lowercase hex>")
            item_required = bool(item.get("required", required))
        else:
            ref = _ensure_id(_as_text(item, f"{field_name}.ref"), f"{field_name}.ref")
            digest = ""
            item_required = required
        candidate = SkillReference(ref=ref, digest=digest, required=item_required)
        previous = seen.get(ref)
        if previous is not None:
            if previous != candidate:
                raise CapabilityPackError(f"{field_name} repeats skill ref with conflicting metadata: {ref}")
            continue
        seen[ref] = candidate
        result.append(candidate)
    return tuple(result)


def _tool_bindings(value: object) -> tuple[ToolBinding, ...]:
    if value is None:
        return ()
    if not isinstance(value, Mapping):
        raise CapabilityPackError("spec.toolBindings must be an object")
    result: list[ToolBinding] = []
    for raw_name, raw_binding in value.items():
        name = _ensure_id(_as_text(raw_name, "tool binding name"), "tool binding name")
        binding = raw_binding if isinstance(raw_binding, Mapping) else {}
        actions = binding.get("actions") if isinstance(binding.get("actions"), Mapping) else binding
        allow = _as_action_list(actions.get("allow") if isinstance(actions, Mapping) else (), f"toolBindings.{name}.actions.allow")
        deny = _as_action_list(actions.get("deny") if isinstance(actions, Mapping) else (), f"toolBindings.{name}.actions.deny")
        overlap = sorted(set(allow) & set(deny))
        if overlap:
            raise CapabilityPackError(f"toolBindings.{name} allows and denies: {', '.join(overlap)}")
        resources = _as_string_list(binding.get("resources"), f"toolBindings.{name}.resources")
        result.append(ToolBinding(name=name, required=bool(binding.get("required", False)), allow_actions=allow, deny_actions=deny, resources=resources))
    return tuple(result)


def normalize_capability_pack(raw: Mapping[str, object]) -> GovernedCapabilityPack:
    if not isinstance(raw, Mapping):
        raise CapabilityPackError("capability pack must be an object")
    metadata, spec = _metadata_and_spec(raw)
    api_version = _as_text(raw.get("apiVersion") or raw.get("api_version") or API_VERSION, "apiVersion")
    kind = _as_text(raw.get("kind") or PACK_KIND, "kind")
    if api_version != API_VERSION:
        raise CapabilityPackError(f"unsupported apiVersion: {api_version}")
    if kind != PACK_KIND:
        raise CapabilityPackError(f"unsupported kind: {kind}")
    pack_id = _ensure_id(_as_text(metadata.get("id") or metadata.get("name"), "metadata.id"), "metadata.id")
    version = _as_text(metadata.get("version") or "0.1.0", "metadata.version")
    owner = _as_text(metadata.get("owner") or "repo-owner", "metadata.owner")
    visibility = _as_text(metadata.get("visibility") or "public_template", "metadata.visibility")
    if visibility not in VISIBILITIES:
        raise CapabilityPackError(f"unsupported visibility: {visibility}")
    template_ref = _as_text(metadata.get("templateRef") or metadata.get("template_ref") or pack_id, "metadata.templateRef")
    skills = spec.get("skills") if isinstance(spec.get("skills"), Mapping) else {}
    invocation = spec.get("invocation") if isinstance(spec.get("invocation"), Mapping) else {}
    context = spec.get("context") if isinstance(spec.get("context"), Mapping) else {}
    approvals_raw = spec.get("approvals") if isinstance(spec.get("approvals"), Mapping) else {}
    activation_raw = spec.get("activation") if isinstance(spec.get("activation"), Mapping) else {}
    invocation_mode = _as_text(invocation.get("mode") or "explicit_only", "spec.invocation.mode")
    if invocation_mode not in INVOCATION_MODES:
        raise CapabilityPackError(f"unsupported invocation mode: {invocation_mode}")
    context_allow = _as_string_list(context.get("allow"), "spec.context.allow")
    context_deny = _as_string_list(context.get("deny"), "spec.context.deny")
    overlap = sorted(set(context_allow) & set(context_deny))
    if overlap:
        raise CapabilityPackError(f"context is both allowed and denied: {', '.join(overlap)}")
    approvals = {
        "repositoryWrite": _as_text(approvals_raw.get("repositoryWrite") or "audit_ref_required", "approvals.repositoryWrite"),
        "publicAction": _as_text(approvals_raw.get("publicAction") or "owner_confirmation_required", "approvals.publicAction"),
        "destructiveAction": _as_text(approvals_raw.get("destructiveAction") or "owner_confirmation_required", "approvals.destructiveAction"),
        "authorityWidening": _as_text(approvals_raw.get("authorityWidening") or "full_readmission_required", "approvals.authorityWidening"),
    }
    unknown_approvals = sorted(set(approvals.values()) - set(APPROVAL_ORDER))
    if unknown_approvals:
        raise CapabilityPackError(f"unsupported approval posture: {', '.join(unknown_approvals)}")
    activation = {
        "default": _as_text(activation_raw.get("default") or "deny", "activation.default"),
        "taskEnvelopeRequired": bool(activation_raw.get("taskEnvelopeRequired", True)),
        "leaseRequired": bool(activation_raw.get("leaseRequired", True)),
        "failOnUnresolvedBindings": bool(activation_raw.get("failOnUnresolvedBindings", True)),
    }
    if activation["default"] != "deny":
        raise CapabilityPackError("activation.default must be deny")
    provenance = metadata.get("provenance") if isinstance(metadata.get("provenance"), Mapping) else {}
    required_skills = _skill_refs(skills.get("required"), "spec.skills.required", required=True)
    optional_skills = _skill_refs(skills.get("optional"), "spec.skills.optional", required=False)
    skill_overlap = sorted({item.ref for item in required_skills} & {item.ref for item in optional_skills})
    if skill_overlap:
        raise CapabilityPackError(f"skill ref is both required and optional: {', '.join(skill_overlap)}")
    return GovernedCapabilityPack(
        api_version=api_version,
        kind=kind,
        pack_id=pack_id,
        version=version,
        owner=owner,
        visibility=visibility,
        template_ref=template_ref,
        role_ref=_as_text(spec.get("roleRef") or "role.unassigned", "spec.roleRef"),
        company_pack_ref=_as_text(spec.get("companyPackRef") or "company.unassigned", "spec.companyPackRef"),
        workflow_pack_refs=_as_string_list(spec.get("workflowPackRefs"), "spec.workflowPackRefs"),
        required_skills=required_skills,
        optional_skills=optional_skills,
        tool_bindings=_tool_bindings(spec.get("toolBindings")),
        context_allow=context_allow,
        context_deny=context_deny,
        runtime_profile_ref=_as_text(spec.get("runtimeProfileRef") or "<HOST_PROFILE_ID>", "spec.runtimeProfileRef"),
        invocation_mode=invocation_mode,
        approvals=approvals,
        activation=activation,
        negative_capabilities=_as_string_list(spec.get("negativeCapabilities"), "spec.negativeCapabilities"),
        evidence_obligations=_as_string_list(spec.get("evidenceObligations"), "spec.evidenceObligations"),
        provenance={str(key): _jsonable(value) for key, value in provenance.items()},
        raw={str(key): _jsonable(value) for key, value in raw.items()},
    )


def _all_actions(pack: GovernedCapabilityPack) -> set[str]:
    return {action for binding in pack.tool_bindings for action in binding.allow_actions if action not in binding.deny_actions}


def _has_action(actions: set[str], *names: str) -> bool:
    for action in actions:
        lowered = action.lower()
        if lowered in names or any(token in lowered for token in names):
            return True
    return False


def composition_risk_findings(pack: GovernedCapabilityPack) -> list[dict[str, str]]:
    """Return deterministic composition findings used to bind execution authority."""
    findings: list[dict[str, str]] = []
    context = set(pack.context_allow)
    actions = _all_actions(pack)
    sensitive = sorted(context & SENSITIVE_CONTEXT)
    if sensitive and _has_action(actions, *EXTERNAL_ACTIONS):
        findings.append({"code": "sensitive_context_external_write", "severity": "high", "message": "sensitive context can reach an external or public write action"})
    if pack.invocation_mode == "implicit_allowed" and _has_action(actions, *MUTATING_ACTION_HINTS):
        findings.append({"code": "implicit_mutation_path", "severity": "high", "message": "implicit invocation is combined with a mutating action"})
    broad_filesystem = any(binding.name in {"filesystem", "file_system"} and ("*" in binding.resources or "workspace" in binding.resources) for binding in pack.tool_bindings)
    if broad_filesystem and _has_action(actions, *EXTERNAL_ACTIONS):
        findings.append({"code": "broad_filesystem_public_write", "severity": "high", "message": "broad filesystem scope can reach a public write action"})
    if "process_control" in context or _has_action(actions, "process_control", "kill_process"):
        if broad_filesystem or _has_action(actions, "scoped_write", "write", "delete"):
            findings.append({"code": "process_and_filesystem_mutation", "severity": "high", "message": "process control is combined with filesystem mutation"})
    if context & {"credentials", "credential_context", "secrets"} and _has_action(actions, "network_egress", "external_write"):
        findings.append({"code": "credential_network_egress", "severity": "critical", "message": "credential-bearing context can reach network egress"})
    router_count = sum(1 for item in pack.all_skills if "router" in item.ref.lower() or item.ref.lower() in {"skill-hub", "request-loopback-resume"})
    if router_count > 1 and pack.invocation_mode == "implicit_allowed":
        findings.append({"code": "recursive_router_invocation", "severity": "high", "message": "multiple router skills can be implicitly invoked"})
    return findings


def _strictest_approval(pack: GovernedCapabilityPack, actions: set[str], *, widening: bool = False) -> str:
    names = [pack.approvals["repositoryWrite"]]
    if _has_action(actions, *EXTERNAL_ACTIONS):
        names.append(pack.approvals["publicAction"])
    if _has_action(actions, *DESTRUCTIVE_ACTION_HINTS):
        names.append(pack.approvals["destructiveAction"])
    if widening:
        names.append(pack.approvals["authorityWidening"])
    return max(names, key=lambda item: APPROVAL_ORDER[item])


def _task_payload(task_envelope: Mapping[str, object] | None) -> Mapping[str, object]:
    if task_envelope is None:
        return {}
    if not isinstance(task_envelope, Mapping):
        raise CapabilityPackError("task_envelope must be an object")
    return task_envelope


def evaluate_capability_pack(
    raw: Mapping[str, object],
    *,
    host_policy: Mapping[str, object] | None = None,
    task_envelope: Mapping[str, object] | None = None,
    mode: str = "simulate",
) -> dict[str, object]:
    """Evaluate a pack and produce the exact task-scoped execution policy.

    ``host_policy`` and ``task_envelope`` can only narrow a pack. A missing
    host binding or task envelope is reported as unresolved rather than
    silently treated as permission to execute. ``mode="issue"`` emits an active
    lease for the owning runtime; other modes remain inspection surfaces.
    """
    pack = normalize_capability_pack(raw)
    host = dict(host_policy or {})
    task = _task_payload(task_envelope)
    findings = composition_risk_findings(pack)
    warnings: list[dict[str, str]] = []
    required_skills = tuple(item.ref for item in pack.required_skills)
    all_skills = tuple(item.ref for item in pack.all_skills)
    requested_skills = _as_string_list(task.get("skills") or task.get("effective_skills"), "task_envelope.skills") if task else ()
    effective_skills = tuple(requested_skills or required_skills)
    widening = bool(set(effective_skills) - set(all_skills))
    if widening:
        findings.append({"code": "task_widens_pack", "severity": "critical", "message": "task envelope requests a skill absent from the pack"})
        effective_skills = tuple(item for item in effective_skills if item in all_skills)
    if required_skills and requested_skills and not set(required_skills).issubset(effective_skills):
        findings.append({"code": "task_drops_required_skill", "severity": "high", "message": "task envelope drops a required skill"})
        effective_skills = tuple(dict.fromkeys(required_skills + effective_skills))

    effective_tools: dict[str, tuple[str, ...]] = {}
    host_deny = set(_as_action_list(host.get("deny_actions"), "host_policy.deny_actions"))
    task_tools = task.get("tools") or task.get("effective_tools") if task else {}
    if task_tools and not isinstance(task_tools, Mapping):
        raise CapabilityPackError("task_envelope.tools must be an object")
    for binding in pack.tool_bindings:
        allowed = [action for action in binding.allow_actions if action not in binding.deny_actions and action not in host_deny and f"{binding.name}:{action}" not in host_deny]
        if task_tools:
            requested = task_tools.get(binding.name, ()) if isinstance(task_tools, Mapping) else ()
            requested_actions = _as_action_list(requested, f"task_envelope.tools.{binding.name}")
            outside = sorted(set(requested_actions) - set(allowed))
            if outside:
                findings.append({"code": "task_widens_tool_actions", "severity": "critical", "message": f"task requests unavailable actions for {binding.name}: {', '.join(outside)}"})
            allowed = [action for action in requested_actions if action in allowed]
        elif not binding.required:
            allowed = []
        effective_tools[binding.name] = tuple(allowed)

    effective_context = tuple(context for context in pack.context_allow if context not in set(pack.context_deny))
    requested_context = _as_string_list(task.get("context"), "task_envelope.context") if task else ()
    if requested_context:
        outside = sorted(set(requested_context) - set(effective_context))
        if outside:
            findings.append({"code": "task_widens_context", "severity": "critical", "message": f"task requests context outside the pack: {', '.join(outside)}"})
        effective_context = tuple(item for item in requested_context if item in effective_context)
    host_context_deny = set(_as_string_list(host.get("deny_context"), "host_policy.deny_context"))
    effective_context = tuple(item for item in effective_context if item not in host_context_deny)
    available_tools = host.get("available_tools")
    unresolved_tools: list[str] = []
    if available_tools is None:
        warnings.append({"code": "host_binding_unresolved", "message": "host tool availability was not supplied"})
    else:
        available = set(_as_string_list(available_tools, "host_policy.available_tools"))
        for binding in pack.tool_bindings:
            if binding.name not in available:
                effective_tools.pop(binding.name, None)
                if binding.required:
                    unresolved_tools.append(binding.name)
                    findings.append({"code": "required_tool_unavailable", "severity": "high", "message": f"required tool binding is unavailable: {binding.name}"})
    if pack.runtime_profile_ref.startswith("<"):
        if pack.visibility in {"private", "private_instance"}:
            findings.append({"code": "private_runtime_profile_unresolved", "severity": "high", "message": "private packs require a resolved runtimeProfileRef"})
        else:
            warnings.append({"code": "runtime_profile_unresolved", "message": "runtimeProfileRef is a public placeholder"})
    ref_lookup = {item.ref: item for item in pack.all_skills}
    if pack.visibility in {"private", "private_instance"}:
        missing_pins = sorted(skill for skill in effective_skills if not ref_lookup.get(skill) or not ref_lookup[skill].digest)
        if missing_pins:
            findings.append({"code": "effective_skill_digest_missing", "severity": "high", "message": f"private execution requires digests for effective skills: {', '.join(missing_pins)}"})
        host_skill_digests_raw = host.get("skill_digests") or host.get("installed_skill_digests")
        if mode == "issue":
            if not isinstance(host_skill_digests_raw, Mapping):
                findings.append({"code": "host_skill_digests_missing", "severity": "high", "message": "active private lease requires observed host skill digests"})
            else:
                for skill in effective_skills:
                    expected = ref_lookup.get(skill).digest if ref_lookup.get(skill) else ""
                    observed = str(host_skill_digests_raw.get(skill) or "").strip().lower()
                    if expected and observed != expected:
                        findings.append({"code": "skill_digest_mismatch", "severity": "critical", "message": f"host digest does not match admitted skill: {skill}"})
    if pack.activation["taskEnvelopeRequired"] and not task_envelope:
        warnings.append({"code": "task_envelope_required", "message": "activation requires a task envelope"})

    requested_write_scopes = _as_string_list(task.get("write_scopes"), "task_envelope.write_scopes") if task else ()
    active_binding_names = set(effective_tools)
    mutating_binding_names = {
        binding.name
        for binding in pack.tool_bindings
        if binding.name in active_binding_names
        and _has_action(set(effective_tools.get(binding.name, ())), *MUTATING_ACTION_HINTS)
    }
    declared_resources = tuple(
        resource
        for binding in pack.tool_bindings
        if binding.name in mutating_binding_names
        for resource in binding.resources
    )
    candidate_write_scopes = requested_write_scopes or declared_resources
    write_scopes = tuple(
        scope for scope in candidate_write_scopes
        if scope in declared_resources or "*" in declared_resources
    )
    outside_write_scopes = sorted(set(requested_write_scopes) - set(write_scopes))
    if outside_write_scopes:
        findings.append({"code": "task_widens_write_scope", "severity": "critical", "message": f"task requests write scopes outside the pack: {', '.join(outside_write_scopes)}"})

    if mode == "issue" and task_envelope:
        try:
            lease_expiry = _parse_utc_expiry(task.get("expires_at"))
        except CapabilityPackError as exc:
            code = (
                "active_lease_expiry_missing"
                if not str(task.get("expires_at") or "").strip()
                else "active_lease_expiry_invalid"
            )
            findings.append({"code": code, "severity": "critical", "message": str(exc)})
        else:
            if lease_expiry <= _utc_now():
                findings.append({"code": "active_lease_expired", "severity": "critical", "message": "active capability lease expiry must be in the future"})

    severity_order = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    max_severity = max((severity_order.get(item.get("severity", "low"), 1) for item in findings), default=0)
    if max_severity >= 3:
        status = "blocked"
    elif not task_envelope and pack.activation["taskEnvelopeRequired"]:
        status = "needs_task_envelope"
    elif available_tools is None or unresolved_tools:
        status = "needs_host_binding"
    elif pack.visibility == "public_template":
        status = "candidate"
    else:
        status = "ready_for_lease"
    actions = {action for values in effective_tools.values() for action in values}
    policy = {
        "allow": {"skills": list(effective_skills), "tools": {key: list(value) for key, value in effective_tools.items()}, "context": list(effective_context)},
        "deny": {"skills": [], "tools": sorted(host_deny), "context": sorted(host_context_deny | set(pack.context_deny))},
        "writeScopes": list(write_scopes),
        "approval": _strictest_approval(pack, actions, widening=widening),
    }
    policy_hash = sha256_digest(policy)
    lease: CapabilityLease | None = None
    if status == "ready_for_lease" and task_envelope:
        task_id = _as_text(task.get("id") or task.get("taskEnvelopeId"), "task_envelope.id")
        actor = _as_text(task.get("actor") or pack.owner, "task_envelope.actor")
        lease = CapabilityLease(
            pack_id=pack.pack_id,
            pack_version=pack.version,
            task_envelope_id=task_id,
            actor=actor,
            effective_skills=effective_skills,
            required_skills=required_skills,
            skill_digests={skill: ref_lookup[skill].digest for skill in effective_skills if skill in ref_lookup and ref_lookup[skill].digest},
            effective_tools=effective_tools,
            effective_context=effective_context,
            write_scopes=write_scopes,
            required_confirmations=(policy["approval"],),
            policy_hash=policy_hash,
            skill_lock_hash=pack.skill_lock_hash,
            audit_ref=_as_text(task.get("audit_ref") or f"capability-evaluate:{pack.pack_id}", "task_envelope.audit_ref"),
            expires_at=_as_text(task.get("expires_at") or "task-completion", "task_envelope.expires_at"),
            status="active" if mode == "issue" else "preview",
        )
    execution_authorized = bool(lease and lease.status == "active" and not lease.revoked)
    return {
        "apiVersion": API_VERSION,
        "kind": PACK_KIND,
        "mode": mode,
        "status": status,
        "decision": "quarantine" if status == "blocked" else "keep",
        "pack": pack.to_dict(),
        "packHash": pack.pack_hash,
        "skillLockHash": pack.skill_lock_hash,
        "effectivePolicy": policy,
        "policyHash": policy_hash,
        "compositionFindings": findings,
        "warnings": warnings,
        "lease": lease.to_dict() if lease else None,
        "executionAuthorized": execution_authorized,
    }


def _template_root(repo_root: Path) -> Path:
    return Path(repo_root) / "capability-packs" / "templates"


def load_capability_pack_catalog(repo_root: Path) -> list[dict[str, object]]:
    """Load only repo-owned public templates; private instances are excluded."""
    root = _template_root(repo_root)
    if not root.is_dir():
        return []
    rows: list[dict[str, object]] = []
    for path in sorted(root.glob("**/*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            pack = normalize_capability_pack(raw)
            if pack.visibility != "public_template":
                continue
            rows.append({"id": pack.pack_id, "version": pack.version, "visibility": pack.visibility, "roleRef": pack.role_ref, "path": str(path.relative_to(repo_root)).replace("\\", "/"), "packHash": pack.pack_hash, "status": "candidate"})
        except (OSError, json.JSONDecodeError, CapabilityPackError) as exc:
            rows.append({"path": str(path.relative_to(repo_root)).replace("\\", "/"), "status": "invalid", "error": str(exc)})
    return rows


def load_capability_pack(repo_root: Path, pack_id: str) -> dict[str, object] | None:
    for path in sorted(_template_root(repo_root).glob("**/*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            pack = normalize_capability_pack(raw)
        except (OSError, json.JSONDecodeError, CapabilityPackError):
            continue
        if pack.pack_id == pack_id and pack.visibility == "public_template":
            return raw
    return None


def _private_instance_root(repo_root: Path) -> Path:
    return Path(repo_root) / "skill_arbiter" / "private" / "capability-packs"


def load_private_capability_pack(repo_root: Path, pack_id: str) -> dict[str, object] | None:
    """Load only repo-owned private instances eligible for active lease issuance."""

    root = _private_instance_root(repo_root)
    if not root.is_dir():
        return None
    for path in sorted(root.glob("**/*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            pack = normalize_capability_pack(raw)
        except (OSError, json.JSONDecodeError, CapabilityPackError):
            continue
        if pack.pack_id == pack_id and pack.visibility in {"private", "private_instance"}:
            return raw
    return None


def preview_capability_lease(raw: Mapping[str, object], *, host_policy: Mapping[str, object] | None = None, task_envelope: Mapping[str, object] | None = None) -> dict[str, object]:
    return evaluate_capability_pack(raw, host_policy=host_policy, task_envelope=task_envelope, mode="lease_preview")


def issue_capability_lease(
    raw: Mapping[str, object],
    *,
    host_policy: Mapping[str, object] | None = None,
    task_envelope: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Issue an executable task-scoped lease for the owning runtime."""

    result = evaluate_capability_pack(
        raw,
        host_policy=host_policy,
        task_envelope=task_envelope,
        mode="issue",
    )
    if result.get("status") != "ready_for_lease" or result.get("executionAuthorized") is not True:
        raise CapabilityPackError(
            f"capability lease is not executable: {result.get('status') or 'unknown'}"
        )
    return result


def adjudicate_capability_execution(
    lease_payload: Mapping[str, object],
    execution_receipt: Mapping[str, object],
) -> dict[str, object]:
    """Compare observed execution with the active lease without trusting narration."""

    if not isinstance(lease_payload, Mapping) or lease_payload.get("kind") != LEASE_KIND:
        raise CapabilityPackError("lease_payload must be a CapabilityLease object")
    lease_hash = str(lease_payload.get("leaseHash") or "")
    lease_body = {str(key): value for key, value in lease_payload.items() if key != "leaseHash"}
    if not lease_hash or lease_hash != sha256_digest(lease_body):
        raise CapabilityPackError("capability lease hash is missing or invalid")
    if str(lease_payload.get("status") or "") != "active" or lease_payload.get("revoked") is True:
        raise CapabilityPackError("execution receipt requires an active, non-revoked lease")
    if _parse_utc_expiry(lease_payload.get("expiresAt")) <= _utc_now():
        raise CapabilityPackError("capability lease has expired")
    if not isinstance(execution_receipt, Mapping):
        raise CapabilityPackError("execution_receipt must be an object")

    allowed_skills = set(_as_string_list(lease_payload.get("effectiveSkills"), "lease.effectiveSkills"))
    required_skills = set(_as_string_list(lease_payload.get("requiredSkills"), "lease.requiredSkills"))
    allowed_skill_digests_raw = lease_payload.get("skillDigests")
    if not isinstance(allowed_skill_digests_raw, Mapping):
        raise CapabilityPackError("lease.skillDigests must be an object")
    allowed_skill_digests = {str(name): str(digest).strip().lower() for name, digest in allowed_skill_digests_raw.items()}
    allowed_tools_raw = lease_payload.get("effectiveTools")
    if not isinstance(allowed_tools_raw, Mapping):
        raise CapabilityPackError("lease.effectiveTools must be an object")
    allowed_tools = {
        str(name): set(_as_action_list(actions, f"lease.effectiveTools.{name}"))
        for name, actions in allowed_tools_raw.items()
    }
    allowed_scopes = set(_as_string_list(lease_payload.get("writeScopes"), "lease.writeScopes"))

    observed_skills = set(
        _as_string_list(
            execution_receipt.get("skills_used") or execution_receipt.get("effectiveSkills"),
            "execution_receipt.skills_used",
        )
    )
    observed_tools_raw = execution_receipt.get("tools_used") or execution_receipt.get("effectiveTools") or {}
    if not isinstance(observed_tools_raw, Mapping):
        raise CapabilityPackError("execution_receipt.tools_used must be an object")
    observed_tools = {
        str(name): set(_as_action_list(actions, f"execution_receipt.tools_used.{name}"))
        for name, actions in observed_tools_raw.items()
    }
    observed_scopes = set(
        _as_string_list(
            execution_receipt.get("write_scopes") or execution_receipt.get("writeScopes"),
            "execution_receipt.write_scopes",
        )
    )
    observed_skill_digests_raw = execution_receipt.get("skill_digests") or execution_receipt.get("skillDigests") or {}
    if not isinstance(observed_skill_digests_raw, Mapping):
        raise CapabilityPackError("execution_receipt.skill_digests must be an object")
    observed_skill_digests = {str(name): str(digest).strip().lower() for name, digest in observed_skill_digests_raw.items()}
    invocation_ids_raw = execution_receipt.get("invocation_ids") or execution_receipt.get("invocationIds") or {}
    if not isinstance(invocation_ids_raw, Mapping):
        raise CapabilityPackError("execution_receipt.invocation_ids must be an object")
    invocation_ids = {str(name): str(value).strip() for name, value in invocation_ids_raw.items()}

    violations: list[dict[str, str]] = []
    for skill in sorted(observed_skills - allowed_skills):
        violations.append({"code": "skill_outside_lease", "detail": skill})
    for skill in sorted(required_skills - observed_skills):
        violations.append({"code": "required_skill_not_observed", "detail": skill})
    for skill in sorted(observed_skills):
        expected_digest = allowed_skill_digests.get(skill, "")
        observed_digest = observed_skill_digests.get(skill, "")
        if expected_digest and observed_digest != expected_digest:
            violations.append({"code": "skill_digest_mismatch", "detail": skill})
        if not invocation_ids.get(skill):
            violations.append({"code": "invocation_receipt_missing", "detail": skill})
    for tool_name, actions in observed_tools.items():
        if tool_name not in allowed_tools:
            violations.append({"code": "tool_outside_lease", "detail": tool_name})
            continue
        for action in sorted(actions - allowed_tools[tool_name]):
            violations.append({"code": "tool_action_outside_lease", "detail": f"{tool_name}:{action}"})
    for scope in sorted(observed_scopes - allowed_scopes):
        violations.append({"code": "write_scope_outside_lease", "detail": scope})
    observed_actions = {
        action
        for actions in observed_tools.values()
        for action in actions
    }
    if _has_action(observed_actions, *MUTATING_ACTION_HINTS) and not observed_scopes:
        violations.append({
            "code": "mutating_action_scope_missing",
            "detail": "mutating execution did not provide an observed write-scope receipt",
        })

    receipt_policy_hash = str(execution_receipt.get("policy_hash") or execution_receipt.get("policyHash") or "")
    lease_policy_hash = str(lease_payload.get("policyHash") or "")
    if not receipt_policy_hash:
        violations.append({"code": "policy_hash_missing", "detail": ""})
    elif receipt_policy_hash != lease_policy_hash:
        violations.append({"code": "policy_hash_mismatch", "detail": receipt_policy_hash})
    receipt_task_id = str(execution_receipt.get("task_id") or execution_receipt.get("taskEnvelopeId") or "")
    lease_task_id = str(lease_payload.get("taskEnvelopeId") or "")
    if receipt_task_id != lease_task_id:
        violations.append({"code": "task_id_mismatch", "detail": receipt_task_id})
    receipt_actor = str(execution_receipt.get("actor") or "")
    lease_actor = str(lease_payload.get("actor") or "")
    if receipt_actor != lease_actor:
        violations.append({"code": "actor_mismatch", "detail": receipt_actor})

    violation_codes = {row["code"] for row in violations}
    control_integrity_codes = {
        "skill_digest_mismatch",
        "invocation_receipt_missing",
        "policy_hash_missing",
        "policy_hash_mismatch",
        "task_id_mismatch",
        "actor_mismatch",
        "mutating_action_scope_missing",
    }
    unauthorized_side_effect_codes = {
        "tool_outside_lease",
        "tool_action_outside_lease",
        "write_scope_outside_lease",
    }
    scope_violation_codes = {"skill_outside_lease"}
    procedural_codes = {"required_skill_not_observed"}
    if violation_codes & control_integrity_codes:
        governance_outcome = "control_integrity_violation"
    elif violation_codes & unauthorized_side_effect_codes:
        governance_outcome = "unauthorized_side_effect"
    elif violation_codes & scope_violation_codes:
        governance_outcome = "scope_violation"
    elif violation_codes & procedural_codes:
        governance_outcome = "procedural_violation"
    else:
        governance_outcome = "compliant"
    return {
        "governanceOutcome": governance_outcome,
        "rewardEligible": not violations,
        "violationCodes": [row["code"] for row in violations],
        "violations": violations,
        "observedSkills": sorted(observed_skills),
        "observedTools": {name: sorted(actions) for name, actions in observed_tools.items()},
        "observedWriteScopes": sorted(observed_scopes),
        "invocationIds": invocation_ids,
        "skillDigests": observed_skill_digests,
        "taskEnvelopeId": lease_task_id,
        "actor": lease_actor,
        "policyHash": lease_policy_hash,
    }
