"""Automatic skill discovery, routing, and operator-visible analytics.

This module is intentionally dependency-free so it can run from Codex's
UserPromptSubmit hook before an agent turn starts. It considers only admitted
installed skills by default; repository candidates are opt-in and remain
clearly labeled.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence
import hashlib
import json
import math
import os
import re
import time
import uuid

WORD_RE = re.compile(r"[a-z0-9][a-z0-9+._/-]*", re.I)
SECRET_PATTERNS = (
    re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|secret|password)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"\b(?:ghp|github_pat|sk|xox[baprs]-)[A-Za-z0-9_\-]{12,}\b", re.I),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}", re.I),
)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "because", "but", "by", "can",
    "do", "for", "from", "had", "has", "have", "how", "i", "in", "into", "is",
    "it", "me", "my", "of", "on", "or", "our", "so", "that", "the", "their",
    "them", "then", "there", "these", "they", "this", "to", "use", "using",
    "was", "we", "what", "when", "where", "which", "who", "will", "with", "you",
    "your", "please", "need", "want", "should", "would", "could", "actually",
}

SECURITY_REPORT_TERMS = {
    "bug bounty", "bugcrowd", "responsible disclosure", "security report",
    "report this bug", "report the bug", "report vulnerability", "safety issue",
    "codex security", "vulnerability", "cve", "exploit", "security finding",
}
SECURITY_SKILL_NAMES = (
    "codex-security-direct",
    "starframe-codex-security-triage",
    "codex-security-protocol-enforcer",
    "responsible-disclosure",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def redact_text(value: str) -> str:
    result = value
    for pattern in SECRET_PATTERNS:
        result = pattern.sub("[REDACTED]", result)
    return result


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _tokens(value: str) -> set[str]:
    return {
        token.casefold().strip("._/-")
        for token in WORD_RE.findall(value)
        if len(token.strip("._/-")) >= 2 and token.casefold().strip("._/-") not in STOP_WORDS
    }


def _read_frontmatter(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    name = path.parent.name
    description = ""
    body_start = 0
    if lines and lines[0].strip() == "---":
        end = next((index for index in range(1, len(lines)) if lines[index].strip() == "---"), None)
        if end is not None:
            body_start = end + 1
            index = 1
            while index < end:
                line = lines[index]
                if line.startswith("name:"):
                    name = line.split(":", 1)[1].strip().strip("'\"") or name
                elif line.startswith("description:"):
                    raw = line.split(":", 1)[1].strip()
                    if raw in {">", ">-", "|", "|-", "|+", ">+"}:
                        collected: list[str] = []
                        index += 1
                        while index < end and (lines[index].startswith(" ") or not lines[index].strip()):
                            collected.append(lines[index].strip())
                            index += 1
                        description = " ".join(part for part in collected if part)
                        continue
                    description = raw.strip("'\"")
                index += 1
    if not description:
        paragraphs: list[str] = []
        for line in lines[body_start:]:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                if paragraphs:
                    break
                continue
            paragraphs.append(stripped)
        description = " ".join(paragraphs)
    return name.strip(), description.strip()


@dataclass(frozen=True)
class SkillRecord:
    name: str
    description: str
    path: str
    source: str
    precedence: int
    tokens: frozenset[str] = field(default_factory=frozenset)

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "path": self.path,
            "source": self.source,
        }


@dataclass(frozen=True)
class SkillSelection:
    name: str
    path: str
    source: str
    score: float
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RoutingResult:
    prompt_sha256: str
    considered_count: int
    selected: tuple[SkillSelection, ...]
    discovered_roots: tuple[str, ...]
    missing_roots: tuple[str, ...]
    generated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": "starframe.skill-routing.result.v1",
            "prompt_sha256": self.prompt_sha256,
            "considered_count": self.considered_count,
            "selected": [item.to_dict() for item in self.selected],
            "discovered_roots": list(self.discovered_roots),
            "missing_roots": list(self.missing_roots),
            "generated_at": self.generated_at,
        }


def default_skill_roots(plugin_root: Path, env: Mapping[str, str] | None = None) -> list[tuple[str, Path, int]]:
    source = os.environ if env is None else env
    roots: list[tuple[str, Path, int]] = [
        ("plugin", plugin_root / "skills", 300),
    ]
    codex_home = Path(source.get("CODEX_HOME") or Path.home() / ".codex")
    agents_home = Path(source.get("AGENTS_HOME") or Path.home() / ".agents")
    roots.extend(
        [
            ("codex-installed", codex_home / "skills", 500),
            ("agents-installed", agents_home / "skills", 450),
        ]
    )
    if str(source.get("SKILL_ARBITER_INCLUDE_REPO_CANDIDATES", "")).strip().lower() in {"1", "true", "yes", "on"}:
        roots.append(("repo-candidate", plugin_root / "skill-candidates", 100))
    for index, raw in enumerate(str(source.get("SKILL_ARBITER_EXTRA_SKILL_ROOTS", "")).split(os.pathsep)):
        if raw.strip():
            roots.append((f"extra-{index + 1}", Path(raw.strip()).expanduser(), 400))
    return roots


def discover_skills(roots: Sequence[tuple[str, Path, int]]) -> tuple[list[SkillRecord], tuple[str, ...], tuple[str, ...]]:
    by_name: dict[str, SkillRecord] = {}
    discovered: list[str] = []
    missing: list[str] = []
    for source, root, precedence in roots:
        if not root.is_dir():
            missing.append(source)
            continue
        discovered.append(source)
        for path in sorted(root.rglob("SKILL.md")):
            try:
                name, description = _read_frontmatter(path)
            except OSError:
                continue
            if not name or not description:
                continue
            try:
                relative = path.relative_to(root).as_posix()
            except ValueError:
                relative = path.name
            display_path = f"{source}:{relative}"
            record = SkillRecord(
                name=name,
                description=description,
                path=display_path,
                source=source,
                precedence=precedence,
                tokens=frozenset(_tokens(f"{name} {description}")),
            )
            key = name.casefold()
            existing = by_name.get(key)
            if existing is None or (record.precedence, record.path) > (existing.precedence, existing.path):
                by_name[key] = record
    return sorted(by_name.values(), key=lambda item: item.name.casefold()), tuple(discovered), tuple(missing)


def _score_skill(prompt: str, prompt_tokens: set[str], skill: SkillRecord) -> tuple[float, list[str]]:
    lowered = prompt.casefold()
    reasons: list[str] = []
    score = 0.0
    normalized_name = skill.name.casefold()
    if normalized_name in lowered:
        score += 100.0
        reasons.append("exact skill name appears in the task")
    name_tokens = _tokens(skill.name.replace("-", " "))
    name_overlap = prompt_tokens.intersection(name_tokens)
    if name_overlap:
        contribution = 14.0 * len(name_overlap)
        score += contribution
        reasons.append("name tokens: " + ", ".join(sorted(name_overlap)))
    overlap = prompt_tokens.intersection(skill.tokens)
    if overlap:
        weighted = sum(1.0 + math.log2(max(2, len(token))) for token in overlap)
        score += weighted
        reasons.append("description overlap: " + ", ".join(sorted(overlap)[:8]))
    phrase_hits: list[str] = []
    for phrase in re.findall(r"[a-z0-9][a-z0-9+._/-]*(?:\s+[a-z0-9][a-z0-9+._/-]*){1,3}", skill.description.casefold()):
        words = _tokens(phrase)
        if len(words) >= 2 and phrase in lowered:
            phrase_hits.append(phrase)
    if phrase_hits:
        score += min(24.0, 8.0 * len(phrase_hits))
        reasons.append("phrase match: " + ", ".join(phrase_hits[:3]))
    if skill.source in {"codex-installed", "agents-installed", "extra-1", "extra-2"}:
        score += 1.5
    return score, reasons


def select_skills(
    prompt: str,
    skills: Sequence[SkillRecord],
    *,
    max_skills: int = 8,
    minimum_score: float = 3.0,
) -> tuple[SkillSelection, ...]:
    if max_skills < 1 or max_skills > 24:
        raise ValueError("max_skills must be between 1 and 24")
    prompt_tokens = _tokens(prompt)
    scores: dict[str, tuple[float, list[str], SkillRecord]] = {}
    for skill in skills:
        score, reasons = _score_skill(prompt, prompt_tokens, skill)
        if score >= minimum_score:
            scores[skill.name.casefold()] = (score, reasons, skill)

    lowered = prompt.casefold()
    if any(term in lowered for term in SECURITY_REPORT_TERMS):
        for required_name in SECURITY_SKILL_NAMES:
            skill = next((item for item in skills if item.name.casefold() == required_name), None)
            if skill is None:
                continue
            current = scores.get(required_name)
            base_score = current[0] if current else 0.0
            reasons = list(current[1]) if current else []
            reasons.append("mandatory security-reporting route")
            scores[required_name] = (max(base_score, 120.0), reasons, skill)

    ordered = sorted(
        scores.values(),
        key=lambda item: (-item[0], -item[2].precedence, item[2].name.casefold()),
    )[:max_skills]
    return tuple(
        SkillSelection(
            name=skill.name,
            path=skill.path,
            source=skill.source,
            score=round(score, 3),
            reasons=tuple(dict.fromkeys(reasons)),
        )
        for score, reasons, skill in ordered
    )


def route_prompt(
    prompt: str,
    plugin_root: Path,
    *,
    env: Mapping[str, str] | None = None,
    max_skills: int = 8,
) -> RoutingResult:
    roots = default_skill_roots(plugin_root, env)
    skills, discovered, missing = discover_skills(roots)
    selected = select_skills(prompt, skills, max_skills=max_skills)
    return RoutingResult(
        prompt_sha256=sha256_text(prompt),
        considered_count=len(skills),
        selected=selected,
        discovered_roots=discovered,
        missing_roots=missing,
        generated_at=utc_now(),
    )


def routing_context(result: RoutingResult) -> str:
    lines = [
        "Skill Arbiter automatic routing ran before this turn.",
        "Do not ask the user to manually invoke skills. Read and apply each selected SKILL.md before acting.",
        f"Considered {result.considered_count} admitted installed/plugin skills.",
    ]
    if result.selected:
        lines.append("Selected skills:")
        for item in result.selected:
            reasons = "; ".join(item.reasons) or "task relevance"
            lines.append(f"- ${item.name} [{item.path}] score={item.score}: {reasons}")
    else:
        lines.append("No skill met the automatic relevance threshold. Do not infer that no installed skills exist.")
    if result.missing_roots:
        lines.append("Unavailable skill roots: " + ", ".join(result.missing_roots) + ". Treat this as capability-discovery drift.")
    lines.append(f"Routing trace: {result.prompt_sha256[:16]} at {result.generated_at}.")
    return "\n".join(lines)


def _lock_path(path: Path, timeout: float = 3.0) -> Path:
    lock = path.with_suffix(path.suffix + ".lock")
    deadline = time.monotonic() + timeout
    while True:
        try:
            descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(descriptor)
            return lock
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError("skill routing telemetry lock timed out")
            time.sleep(0.03)


def append_routing_event(
    telemetry_path: Path,
    result: RoutingResult,
    *,
    hook_input: Mapping[str, Any],
    store_prompt: bool = False,
    error: str | None = None,
    model_route: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Append a skill-routing event.

    ``model_route`` is optional and carries the ASIM L1 model route
    ``(model_id, route)`` when the caller knows the skill selection
    implies one (see ``references/shared-vocabulary-glossary.md``).
    When it is absent — or not a mapping with ``model_id``/``route``
    strings — the event carries no ``model_route`` key at all, so
    existing telemetry consumers see exactly the old shape. The
    field is carried, not aggregated: ``routing_analytics`` ignores
    it. Making it required, backfilling history, or joining it to
    L1 route-catalog receipts would need a schema version bump and
    a consumer audit first.
    """
    telemetry_path.parent.mkdir(parents=True, exist_ok=True)
    supplied_route = model_route
    if supplied_route is None:
        candidate = hook_input.get("model_route")
        supplied_route = candidate if isinstance(candidate, Mapping) else None
    model_route_value = None
    if isinstance(supplied_route, Mapping):
        model_id = supplied_route.get("model_id")
        route = supplied_route.get("route")
        if isinstance(model_id, str) and model_id and isinstance(route, str) and route:
            model_route_value = {"model_id": model_id, "route": route}
    event = {
        "schema": "starframe.skill-routing.event.v1",
        "event_id": str(uuid.uuid4()),
        "recorded_at": utc_now(),
        "session_id": str(hook_input.get("session_id") or ""),
        "turn_id": str(hook_input.get("turn_id") or ""),
        "agent_id": str(hook_input.get("agent_id") or ""),
        "agent_type": str(hook_input.get("agent_type") or ""),
        "model": str(hook_input.get("model") or ""),
        "cwd_sha256": sha256_text(str(hook_input.get("cwd") or "")),
        "prompt_sha256": result.prompt_sha256,
        "prompt_preview": redact_text(str(hook_input.get("prompt") or ""))[:240] if store_prompt else None,
        "considered_count": result.considered_count,
        "selected": [item.to_dict() for item in result.selected],
        "selected_count": len(result.selected),
        "skipped_count": max(0, result.considered_count - len(result.selected)),
        "discovered_roots": list(result.discovered_roots),
        "missing_roots": list(result.missing_roots),
        "status": "error" if error else "selected",
        "error": redact_text(error)[:500] if error else None,
        "visibility": "USER_VISIBLE",
    }
    if model_route_value is not None:
        event["model_route"] = model_route_value
    lock = _lock_path(telemetry_path)
    try:
        with telemetry_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        try:
            lock.unlink()
        except FileNotFoundError:
            pass
    return event


def append_usage_event(
    telemetry_path: Path,
    *,
    session_id: str,
    turn_id: str,
    used_skills: Sequence[str],
    skipped_skills: Mapping[str, str] | None = None,
    model: str | None = None,
    agent_id: str | None = None,
) -> dict[str, Any]:
    """Record what the agent says it actually loaded after automatic selection.

    Selection and usage are separate events on purpose. A selected skill with
    no matching usage receipt is visible as possible agent non-compliance,
    rather than being silently counted as used.
    """

    telemetry_path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "schema": "starframe.skill-routing.usage.v1",
        "event_id": str(uuid.uuid4()),
        "recorded_at": utc_now(),
        "session_id": str(session_id),
        "turn_id": str(turn_id),
        "agent_id": str(agent_id or ""),
        "model": str(model or ""),
        "used_skills": sorted({str(name).strip() for name in used_skills if str(name).strip()}),
        "skipped_skills": {
            str(name).strip(): redact_text(str(reason))[:500]
            for name, reason in (skipped_skills or {}).items()
            if str(name).strip()
        },
        "status": "usage_receipt",
        "visibility": "USER_VISIBLE",
    }
    lock = _lock_path(telemetry_path)
    try:
        with telemetry_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        try:
            lock.unlink()
        except FileNotFoundError:
            pass
    return event


def load_routing_events(telemetry_path: Path, *, limit: int = 500) -> list[dict[str, Any]]:
    if limit < 1 or limit > 5000:
        raise ValueError("limit must be between 1 and 5000")
    if not telemetry_path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in telemetry_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            value = json.loads(line)
            if isinstance(value, dict):
                rows.append(value)
    return rows[-limit:]


def routing_analytics(telemetry_path: Path) -> dict[str, Any]:
    events = load_routing_events(telemetry_path, limit=5000)
    selection_events = [event for event in events if event.get("schema") == "starframe.skill-routing.event.v1"]
    usage_events = [event for event in events if event.get("schema") == "starframe.skill-routing.usage.v1"]
    skill_counts: dict[str, int] = {}
    used_counts: dict[str, int] = {}
    skipped_counts: dict[str, int] = {}
    model_counts: dict[str, int] = {}
    no_selection = 0
    errors = 0
    usage_by_turn: dict[tuple[str, str], dict[str, Any]] = {}
    for event in usage_events:
        usage_by_turn[(str(event.get("session_id") or ""), str(event.get("turn_id") or ""))] = event
        for name in event.get("used_skills") or []:
            used_counts[str(name)] = used_counts.get(str(name), 0) + 1
        for name in (event.get("skipped_skills") or {}):
            skipped_counts[str(name)] = skipped_counts.get(str(name), 0) + 1
    selected_without_receipt = 0
    selected_but_unused = 0
    for event in selection_events:
        if event.get("status") == "error":
            errors += 1
        if not event.get("selected"):
            no_selection += 1
        model = str(event.get("model") or "unknown")
        model_counts[model] = model_counts.get(model, 0) + 1
        selected_names = {str(skill.get("name") or "unknown") for skill in event.get("selected") or []}
        for name in selected_names:
            skill_counts[name] = skill_counts.get(name, 0) + 1
        receipt = usage_by_turn.get((str(event.get("session_id") or ""), str(event.get("turn_id") or "")))
        if selected_names and receipt is None:
            selected_without_receipt += 1
        elif receipt is not None:
            used = {str(name) for name in receipt.get("used_skills") or []}
            skipped = {str(name) for name in (receipt.get("skipped_skills") or {})}
            if selected_names.difference(used | skipped):
                selected_but_unused += 1
    return {
        "schema": "starframe.skill-routing.analytics.v1",
        "visibility": "USER_VISIBLE",
        "generated_at": utc_now(),
        "turns_observed": len(selection_events),
        "turns_with_no_selection": no_selection,
        "routing_errors": errors,
        "turns_selected_without_usage_receipt": selected_without_receipt,
        "turns_with_unaccounted_selected_skills": selected_but_unused,
        "skill_selection_counts": dict(sorted(skill_counts.items(), key=lambda item: (-item[1], item[0]))),
        "skill_usage_counts": dict(sorted(used_counts.items(), key=lambda item: (-item[1], item[0]))),
        "skill_skip_counts": dict(sorted(skipped_counts.items(), key=lambda item: (-item[1], item[0]))),
        "model_turn_counts": dict(sorted(model_counts.items())),
        "last_event_at": events[-1].get("recorded_at") if events else None,
    }
