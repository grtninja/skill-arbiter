from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SCAN_SUFFIXES = {".md", ".yaml", ".yml", ".py", ".ps1", ".txt", ".env", ".json"}
LEGACY_REPO_ROOT_RE = re.compile(
    r"(?i)(?:c:\\users\\eddie\\documents\\github|documents\\github)"
)
LEGACY_REPO_ROOT_CONTEXT_ALLOW_RE = re.compile(
    r"normalize[^\n\r]{0,160}G:\\GitHub|"
    r"canonical[^\n\r]{0,160}G:\\GitHub|"
    r"Documents\\GitHub[^\n\r]{0,160}(?:alias|normalize|G:\\GitHub)",
    re.IGNORECASE,
)
PROFILE_REPO_ROOT_RE = re.compile(
    r"(?:\$env:USERPROFILE\\Documents\\Github|(?<![\\\w])Documents\\Github)",
    re.IGNORECASE,
)
PROFILE_REPO_ROOT_CONTEXT_RE = re.compile(r"\bCybertron\b", re.IGNORECASE)
GENERIC_REPO_ROOT_RE = re.compile(
    r"<(?:(?:profile-)?repo-root)>|G:\\GitHub", re.IGNORECASE
)
STALE_1234_AUTHORITY_DENIAL_RE = re.compile(
    r"(?:LM Studio|127\.0\.0\.1:1234|:1234)[^\n\r]{0,160}"
    r"(?:non-authoritative|operator surface only|not (?:an? )?authority)|"
    r"(?:non-authoritative|operator surface only|not (?:an? )?authority)"
    r"[^\n\r]{0,160}(?:LM Studio|127\.0\.0\.1:1234|:1234)",
    re.IGNORECASE,
)
STALE_1234_AUTHORITY_DENIAL_MESSAGE = (
    "`:1234` is incorrectly denied its canonical PAIR cluster-entry "
    "model-authority role."
)
# PAIR backend engine ports: NVIDIA PAIR takes the engine's normal port (:1234) for
# its proxy, so each LM Studio engine moves behind it to :1235 and up. Client
# model traffic must go through the :1234 cluster entry; the engines are
# lifecycle/health only and are never client model endpoints.
ENGINE_PORT_RE = re.compile(r":123[5-9]\b|:12[4-9]\d\b")
ENGINE_PORT_ENDPOINT_CONTEXT_RE = re.compile(
    r"endpoint|base[_ ]?url|/v1/(?:chat|models)|chat completions|model (?:route|lane)|client",
    re.IGNORECASE,
)
ENGINE_PORT_ALLOW_CONTEXT_RE = re.compile(
    r"lifecycle|health|never\s+bypass|bypass(?:ing)?\s+PAIR|behind\s+PAIR|"
    r"not\s+a\s+client|never\s+a\s+client|do\s+not\s+(?:use|route)|never\s+address",
    re.IGNORECASE,
)
# A candidate describing :1234 as direct LM Studio encodes the pre-PAIR topology
# (PAIR-bypass misdescription). Correct text names :1234 as the PAIR-proxied
# cluster entry / front door.
DIRECT_WORD_RE = re.compile(r"(?i)\bdirect\b")
MODEL_WORD_RE = re.compile(r"(?i)\b(?:LM Studio|model|lane|route|plane|authority)\b")
PAIR_CONTEXT_RE = re.compile(r"(?i)\bPAIR\b")
PORT_1234_RE = re.compile(r":1234\b")


def _near(text: str, match: "re.Match[str]", pattern: "re.Pattern[str]", radius: int) -> bool:
    """True when `pattern` matches within `radius` chars of the regex match."""
    lo = max(0, match.start() - radius)
    hi = min(len(text), match.end() + radius)
    return pattern.search(text, lo, hi) is not None


STALE_LOW_REASONING_SIDECAR_RE = re.compile(
    r"cloud(?:/remote)?\s+sidecars?[^\n\r]{0,180}lower[- ]reasoning|"
    r"lower[- ]reasoning[^\n\r]{0,180}cloud(?:/remote)?\s+sidecars?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class MetaHarnessFinding:
    skill: str
    path: str
    severity: str
    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "skill": self.skill,
            "path": self.path,
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
        }


@dataclass(frozen=True)
class RequiredPattern:
    relative_path: str
    severity: str
    code: str
    pattern: str
    message: str


REQUIRED_PATTERNS: tuple[RequiredPattern, ...] = (
    RequiredPattern(
        relative_path="skill-hub/SKILL.md",
        severity="medium",
        code="local_subagent_policy_missing",
        pattern=r"local OpenClaw-compatible subagents.*preferred|prefer.*local OpenClaw-compatible subagents",
        message="Skill Hub must prefer healthy local OpenClaw-compatible subagents before cloud sidecars.",
    ),
    RequiredPattern(
        relative_path="skill-hub/SKILL.md",
        severity="medium",
        code="cloud_sidecar_budget_policy_missing",
        pattern=(
            r"lower[- ]cost.*high[- ]reasoning|high[- ]reasoning.*lower[- ]cost|"
            r"cloud sidecars through the admitted worker tier and high reasoning profile"
        ),
        message="Skill Hub must describe cloud sidecars as lower-cost bounded lanes that preserve the admitted high-reasoning profile.",
    ),
    RequiredPattern(
        relative_path="multitask-orchestrator/SKILL.md",
        severity="medium",
        code="multitask_local_subagent_policy_missing",
        pattern=r"local OpenClaw-compatible subagents.*preferred",
        message="Multitask Orchestrator must prefer healthy local OpenClaw-compatible subagents before cloud sidecars.",
    ),
    RequiredPattern(
        relative_path="skills-discovery-curation/SKILL.md",
        severity="medium",
        code="curation_meta_harness_authority_missing",
        pattern=r"127\.0\.0\.1:2337|2337",
        message="Skills Discovery and Curation must record the hosted 27B lane at :2337 when handling meta-harness work.",
    ),
    RequiredPattern(
        relative_path="skills-discovery-curation/SKILL.md",
        severity="medium",
        code="curation_pc_control_evidence_missing",
        pattern=r"PC Control",
        message="Skills Discovery and Curation must mention PC Control evidence for meta-harness curation lanes.",
    ),
    RequiredPattern(
        relative_path="local-compute-usage/SKILL.md",
        severity="medium",
        code="canonical_root_contract_missing",
        pattern=r"G:\\GitHub",
        message="Local Compute Usage must derive its repository root from the active host profile or <repo-root>.",
    ),
    RequiredPattern(
        relative_path="heterogeneous-stack-validation/SKILL.md",
        severity="medium",
        code="hosted_lane_missing",
        pattern=r"127\.0\.0\.1:2337",
        message="Heterogeneous Stack Validation must include the hosted 27B lane at :2337.",
    ),
    RequiredPattern(
        relative_path="heterogeneous-stack-validation/SKILL.md",
        severity="medium",
        code="lmstudio_authority_missing",
        pattern=r"(?i)(?:PAIR-proxied|PAIR cluster entry)[^\n]{0,160}:1234|:1234[^\n]{0,160}(?:PAIR-proxied|PAIR cluster entry)",
        message="Heterogeneous Stack Validation must describe :1234 as the canonical PAIR-proxied model authority.",
    ),
    RequiredPattern(
        relative_path="shim-pc-control-brain-routing/SKILL.md",
        severity="high",
        code="shim_hosted_lane_missing",
        pattern=r"127\.0\.0\.1:2337",
        message="Shim PC Control Brain Routing must include the hosted 27B lane at :2337 in its authority contract.",
    ),
    RequiredPattern(
        relative_path="shim-pc-control-brain-routing/SKILL.md",
        severity="high",
        code="shim_pc_control_local_agent_missing",
        pattern=r"PC Control local-agent|PC Control .*status surface",
        message="Shim PC Control Brain Routing must require PC Control local-agent or status-surface evidence before sidecar research.",
    ),
    RequiredPattern(
        relative_path="shim-pc-control-brain-routing/SKILL.md",
        severity="medium",
        code="shim_canonical_root_missing",
        pattern=r"G:\\GitHub",
        message="Shim PC Control Brain Routing must resolve repository roots from the active host profile.",
    ),
    RequiredPattern(
        relative_path="repo-b-wsl-hybrid-ops/SKILL.md",
        severity="medium",
        code="wsl_hosted_lane_missing",
        pattern=r"127\.0\.0\.1:2337",
        message="REPO_B WSL Hybrid Ops must keep :1234 canonical and classify :2337 as an optional explicitly selected hosted lane.",
    ),
)


def _iter_candidate_files(skills_root: Path) -> list[Path]:
    files: list[Path] = []
    for path in skills_root.rglob("*"):
        if not path.is_file():
            continue
        if ".git" in path.parts:
            continue
        if path.suffix.lower() not in SCAN_SUFFIXES:
            continue
        files.append(path)
    return sorted(files)


def _skill_name_from_path(skills_root: Path, path: Path) -> str:
    try:
        return path.relative_to(skills_root).parts[0]
    except Exception:  # noqa: BLE001 - path roots may be unrelated.
        return ""


def _nearby_lines(text: str, offset: int, radius: int = 2) -> str:
    """Return a bounded line neighborhood around one occurrence.

    Keeping the context occurrence-bound prevents a host name elsewhere in a
    document from laundering an unrelated stale path.
    """
    line_number = text.count("\n", 0, offset)
    lines = text.splitlines()
    start = max(0, line_number - radius)
    end = min(len(lines), line_number + radius + 1)
    return "\n".join(lines[start:end])


def _legacy_repo_root_is_allowed(text: str, match: re.Match[str]) -> bool:
    context = _nearby_lines(text, match.start())
    if LEGACY_REPO_ROOT_CONTEXT_ALLOW_RE.search(context):
        return True
    return bool(
        any(
            profile.start() <= match.start() and profile.end() >= match.end()
            for profile in PROFILE_REPO_ROOT_RE.finditer(text)
        )
        and PROFILE_REPO_ROOT_CONTEXT_RE.search(context)
    )


def _canonical_root_contract_present(text: str) -> bool:
    if GENERIC_REPO_ROOT_RE.search(text):
        return True
    for match in PROFILE_REPO_ROOT_RE.finditer(text):
        context = _nearby_lines(text, match.start())
        if PROFILE_REPO_ROOT_CONTEXT_RE.search(context):
            return True
    return False


def scan_candidate_meta_harness(skills_root: Path) -> list[MetaHarnessFinding]:
    root = Path(skills_root).expanduser().resolve()
    if not root.is_dir():
        return []

    findings: list[MetaHarnessFinding] = []
    seen: set[tuple[str, str, str]] = set()
    files = _iter_candidate_files(root)

    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        relative_path = path.relative_to(root).as_posix()
        skill = _skill_name_from_path(root, path)

        legacy_matches = list(LEGACY_REPO_ROOT_RE.finditer(text))
        if legacy_matches and any(
            not _legacy_repo_root_is_allowed(text, match) for match in legacy_matches
        ):
            row = (skill, relative_path, "legacy_repo_root_alias")
            if row not in seen:
                seen.add(row)
                findings.append(
                    MetaHarnessFinding(
                        skill=skill,
                        path=relative_path,
                        severity="high",
                        code="legacy_repo_root_alias",
                        message="An unqualified repository-root alias is present; resolve the active host profile instead of assuming another workstation's drive.",
                    )
                )

        if STALE_LOW_REASONING_SIDECAR_RE.search(text):
            row = (skill, relative_path, "stale_lower_reasoning_sidecar")
            if row not in seen:
                seen.add(row)
                findings.append(
                    MetaHarnessFinding(
                        skill=skill,
                        path=relative_path,
                        severity="high",
                        code="stale_lower_reasoning_sidecar",
                        message=(
                            "Cloud sidecar text conflates lower cost with lower reasoning; "
                            "current worker policy requires the admitted high-reasoning profile "
                            "and forbids Luna low."
                        ),
                    )
                )

        if STALE_1234_AUTHORITY_DENIAL_RE.search(text):
            row = (skill, relative_path, "stale_1234_authority_denial")
            if row not in seen:
                seen.add(row)
                findings.append(
                    MetaHarnessFinding(
                        skill=skill,
                        path=relative_path,
                        severity="high",
                        code="stale_1234_authority_denial",
                        message=STALE_1234_AUTHORITY_DENIAL_MESSAGE,
                    )
                )

        for match in ENGINE_PORT_RE.finditer(text):
            if _near(text, match, ENGINE_PORT_ENDPOINT_CONTEXT_RE, 160) and not _near(
                text, match, ENGINE_PORT_ALLOW_CONTEXT_RE, 160
            ):
                row = (skill, relative_path, "pair_bypass_engine_port_endpoint")
                if row not in seen:
                    seen.add(row)
                    findings.append(
                        MetaHarnessFinding(
                            skill=skill,
                            path=relative_path,
                            severity="high",
                            code="pair_bypass_engine_port_endpoint",
                            message=(
                                "A PAIR backend engine port (:1235+) is used or described as a "
                                "client model endpoint; client traffic must go through the PAIR "
                                "cluster entry on :1234 (engines are lifecycle/health only)."
                            ),
                        )
                    )
                break

        for match in PORT_1234_RE.finditer(text):
            if (
                _near(text, match, DIRECT_WORD_RE, 120)
                and _near(text, match, MODEL_WORD_RE, 120)
                and not _near(text, match, PAIR_CONTEXT_RE, 160)
            ):
                row = (skill, relative_path, "direct_1234_pair_bypass_misdescription")
                if row not in seen:
                    seen.add(row)
                    findings.append(
                        MetaHarnessFinding(
                            skill=skill,
                            path=relative_path,
                            severity="high",
                            code="direct_1234_pair_bypass_misdescription",
                            message=(
                                "`:1234` is described as direct LM Studio (PAIR-bypass "
                                "misdescription); :1234 is the PAIR-proxied cluster entry, "
                                "with LM Studio engines on :1235+ behind it."
                            ),
                        )
                    )
                break

    for rule in REQUIRED_PATTERNS:
        path = root / Path(rule.relative_path)
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if rule.code in {
            "canonical_root_contract_missing",
            "shim_canonical_root_missing",
        }:
            required_pattern_present = _canonical_root_contract_present(text)
        else:
            required_pattern_present = bool(
                re.search(rule.pattern, text, flags=re.IGNORECASE | re.DOTALL)
            )
        if required_pattern_present:
            continue
        skill = _skill_name_from_path(root, path)
        relative_path = path.relative_to(root).as_posix()
        row = (skill, relative_path, rule.code)
        if row in seen:
            continue
        seen.add(row)
        findings.append(
            MetaHarnessFinding(
                skill=skill,
                path=relative_path,
                severity=rule.severity,
                code=rule.code,
                message=rule.message,
            )
        )

    return findings


def findings_for_skill(skills_root: Path, skill_name: str) -> list[MetaHarnessFinding]:
    target = str(skill_name or "").strip()
    if not target:
        return []
    return [
        item
        for item in scan_candidate_meta_harness(skills_root)
        if item.skill == target
    ]
