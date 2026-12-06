"""Admission gating for agent hosts without a Codex UserPromptSubmit hook.

The OpenClaw gateway is one such host: it can load MCP servers, but no
Arbiter hook runs before its turns, so nothing today stops it from
invoking a skill that was never admitted. This module is the gate such a
host calls *before* running a skill.

Admission here means exactly what the automatic router already means by
it: the skill is present in an admitted installed/plugin root
(``plugin/skills``, ``codex-installed``, ``agents-installed``, or an
explicit extra root). Repository candidates (``skill-candidates/``) are
NOT admitted until they are admitted and installed into one of those
roots. Nothing in this module invents a new admission authority.

Fail-closed rules, no exceptions:

- a requested skill name that is not in the admitted catalog is DENIED;
- an empty or undiscoverable catalog denies every request;
- a routing/discovery error denies every request in that verdict;
- matching is case-insensitive on the skill name, and nothing else
  (no prefix, substring, or alias matching) counts as admission.

A verdict is a decision, not advice. The host enforces it: an admitted
skill may run; a denied skill must not run, degraded or otherwise.
Returning a verdict without host-side enforcement does not close a
bypass — it only documents it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence
import os

from skill_arbiter.skill_router import (
    SkillRecord,
    default_skill_roots,
    discover_skills,
    route_prompt,
    utc_now,
)

SCHEMA = "starframe.gateway-admission.verdict.v1"


@dataclass(frozen=True)
class SkillVerdict:
    name: str
    admitted: bool
    path: str | None
    source: str | None
    reason: str


@dataclass(frozen=True)
class AdmissionVerdict:
    schema: str
    admitted: tuple[SkillVerdict, ...]
    denied: tuple[SkillVerdict, ...]
    considered_count: int
    discovered_roots: tuple[str, ...]
    missing_roots: tuple[str, ...]
    error: str | None
    generated_at: str

    @property
    def all_admitted(self) -> bool:
        return not self.denied and self.error is None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["all_admitted"] = self.all_admitted
        return data


def _admitted_catalog(
    plugin_root: Path, env: Mapping[str, str] | None
) -> tuple[dict[str, SkillRecord], tuple[str, ...], tuple[str, ...]]:
    roots = default_skill_roots(plugin_root, env)
    skills, discovered, missing = discover_skills(roots)
    return {skill.name.casefold(): skill for skill in skills}, discovered, missing


def gate_skills(
    names: Sequence[str],
    plugin_root: Path,
    *,
    env: Mapping[str, str] | None = None,
) -> AdmissionVerdict:
    """Decide, per requested skill name, whether it may run.

    Unknown, empty, and error cases all deny. ``names`` may be empty, in
    which case the verdict reports the catalog state with no decisions.
    """
    effective_env = os.environ if env is None else env
    generated_at = utc_now()
    try:
        catalog, discovered, missing = _admitted_catalog(plugin_root, effective_env)
    except Exception as exc:  # fail closed: no catalog, no admission
        denied = tuple(
            SkillVerdict(
                name=str(name).strip(),
                admitted=False,
                path=None,
                source=None,
                reason=f"admission check failed: {type(exc).__name__}",
            )
            for name in names
            if str(name).strip()
        )
        return AdmissionVerdict(
            schema=SCHEMA,
            admitted=(),
            denied=denied,
            considered_count=0,
            discovered_roots=(),
            missing_roots=(),
            error=f"{type(exc).__name__}: {exc}",
            generated_at=generated_at,
        )
    admitted: list[SkillVerdict] = []
    denied: list[SkillVerdict] = []
    for raw in names:
        name = str(raw).strip()
        if not name:
            continue
        record = catalog.get(name.casefold())
        if record is None:
            denied.append(
                SkillVerdict(
                    name=name,
                    admitted=False,
                    path=None,
                    source=None,
                    reason="not in the admitted installed/plugin catalog; do not run",
                )
            )
        else:
            admitted.append(
                SkillVerdict(
                    name=record.name,
                    admitted=True,
                    path=record.path,
                    source=record.source,
                    reason="present in the admitted installed/plugin catalog",
                )
            )
    return AdmissionVerdict(
        schema=SCHEMA,
        admitted=tuple(admitted),
        denied=tuple(denied),
        considered_count=len(catalog),
        discovered_roots=discovered,
        missing_roots=missing,
        error=None,
        generated_at=generated_at,
    )


def gate_prompt(
    prompt: str,
    plugin_root: Path,
    *,
    env: Mapping[str, str] | None = None,
    max_skills: int = 8,
    requested_skills: Sequence[str] = (),
) -> dict[str, Any]:
    """Route a prompt through the admitted set and gate explicit requests.

    The router only ever considers admitted installed/plugin skills, so
    every selected skill is admitted by construction. Explicitly
    requested skills get their own verdict: a request for a skill that
    is not admitted is denied even if the prompt text resembles it.
    """
    effective_env = os.environ if env is None else env
    routing = route_prompt(prompt, plugin_root, env=effective_env, max_skills=max_skills)
    verdict = gate_skills(requested_skills, plugin_root, env=effective_env)
    return {
        "schema": SCHEMA,
        "routing": routing.to_dict(),
        "requested": verdict.to_dict(),
        "selected_are_admitted": True,
        "may_proceed": verdict.all_admitted,
    }
