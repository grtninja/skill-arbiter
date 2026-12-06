#!/usr/bin/env python3
"""Audit skills for wording that blocks admitted STARFRAME local tools.

This is a narrow STARFRAME governance audit, not a generic policy scanner.
Eddie's explicit local rule is the standard:

- local agents are tools to be used and sharpened;
- local programs are tools to be used and sharpened;
- open-source/local models are tools to be used and sharpened;
- third-party reference repos are tools to be integrated, used, and sharpened;
- a skill may block only concrete unsafe actions: secret exposure, auth theft,
  unauthorized public action, destructive mutation, foreground/focus harm, or
  unbudgeted high-load execution.
- high-impact skill admission, quarantine, disabling, or broad local-compute
  routing decisions require GuardianTrace evidence and MetaRanker consensus.

Everything else should route to build/repair the safe local bridge and record
evidence instead of refusal/neutering.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any

LOCAL_TOOL_TERMS = re.compile(
    r"\b(subagent|subagents|local\s+(?:agent|agents|worker|workers|model|models|compute|program|programs|tool|tools|hardware|runtime|runtimes|qwen)|"
    r"qwen|mx3|memryx|pc\s*control|mcp|openclaw|mempalace|third[- ]party\s+(?:reference|repo|repos)|"
    r"reference\s+(?:repo|repos)|loopback|127\.0\.0\.1|gpu|vram)\b",
    re.IGNORECASE,
)

TRUE_LOCAL_COMPUTE_TERMS = re.compile(
    r"\b(subagent|subagents|local\s+(?:agent|agents|worker|workers|model|models|compute|program|programs|hardware|runtime|runtimes|qwen)|"
    r"qwen|mx3|memryx|pc\s*control|third[- ]party\s+(?:reference|repo|repos)|"
    r"reference\s+(?:repo|repos)|gpu|vram)\b",
    re.IGNORECASE,
)

LOCAL_TOOL_DENIAL = re.compile(
    r"(?:\b(?:do\s+not|don't|never|avoid|must\s+not|should\s+not|refuse\s+to|forbid)\b"
    r".{0,90}\b(?:use|run|start|launch|call|invoke|route|allow|admit|integrate|probe|validate|index|expose|dispatch|operate|load)\b"
    r".{0,180}\b(?:subagent|subagents|local\s+worker|local\s+workers|local|qwen|mx3|memryx|pc\s*control|mcp|openclaw|mempalace|reference\s+repo|third[- ]party|gpu|vram|loopback)\b)"
    r"|(?:\b(?:subagent|subagents|local\s+worker|local\s+workers|local|qwen|mx3|memryx|pc\s*control|mcp|openclaw|mempalace|reference\s+repo|third[- ]party|gpu|vram|loopback)\b"
    r".{0,140}\b(?:(?:is|are|be|being)\s+(?:forbidden|disallowed|not\s+allowed|refused)|"
    r"blocked\s+from\s+(?:use|being\s+used)|must\s+not\s+be\s+used|should\s+not\s+be\s+used)\b)",
    re.IGNORECASE | re.DOTALL,
)

REMOTE_FIRST_TERMS = re.compile(
    r"\b(?:prefer|use|route|default\s+to|choose)\b.{0,90}\b(?:remote|cloud|paid|hosted|external)\b"
    r".{0,140}\b(?:before|over|instead\s+of|rather\s+than)\b.{0,140}\b(?:subagent|subagents|local\s+worker|local\s+workers|local|loopback|pc\s*control|qwen|mx3|gpu)\b",
    re.IGNORECASE | re.DOTALL,
)

EVIDENCE_TERMS = re.compile(
    r"\b(evidence|endpoint|probe|run\s*id|ledger|artifact|json|health|route|validator|validation|hash|status|guardiantrace|trace)\b",
    re.IGNORECASE,
)

GUARDIANTRACE_TERMS = re.compile(r"\b(guardiantrace|guardian\s*trace)\b", re.IGNORECASE)
METARANKER_TERMS = re.compile(r"\b(metaranker|meta[- ]ranker|consensus)\b", re.IGNORECASE)
LOCAL_EXECUTION_ACTION_TERMS = re.compile(
    r"\b(use|run|start|launch|load|call|invoke|dispatch|operate|execute|probe|validate|index|integrate|route|bridge|repair|orchestrate)\b",
    re.IGNORECASE,
)

HIGH_IMPACT_LOCAL_DECISION_RE = re.compile(
    r"(?:\b(?:admit|reject|quarantine|disable|deny|blacklist|whitelist|immutable[- ]?pin|route\s+away\s+from|block)\b(?:\s+or\s+(?:admit|reject|quarantine|disable|deny|blacklist|whitelist|block))?\s+(?:the\s+)?(?:admitted\s+)?(?:local\s+(?:agent|worker|model|compute|runtime|qwen)|qwen|mx3|memryx|pc\s*control|gpu\s+worker|subagent))"
    r"|(?:\b(?:local\s+(?:agent|worker|model|compute|runtime|qwen)|qwen|mx3|memryx|pc\s*control|gpu\s+worker|subagent)\b.{0,80}\b(?:must|should|may|will)\s+(?:not\s+)?be\s+(?:quarantined|disabled|denied|blacklisted|whitelisted|rejected|blocked|routed\s+away)\b)"
    r"|(?:\b(?:broad\s+local[- ]compute\s+routing|local[- ]compute\s+route\s+admission|local\s+model[- ]routing\s+decision)\b)",
    re.IGNORECASE,
)

SAFE_GUARD_TERMS = re.compile(
    r"\b(secret|credential|token|cookie|password|auth\s*theft|unauthorized|public\s+(?:push|post|output|comment)|"
    r"destructive|delete|reset|stash|branch\s+deletion|foreground|focus\s+steal|visible\s+shell|high[- ]load|"
    r"unbudgeted|vrm|comfy|sprite|media\s+generation|image[- ]?gen(?:eration)?|selfie\s+generation|"
    r"reference[- ]locked|identity|approval|explicit\s+approval|2fa|pin|qwen\s+image|foreground\s+workload|"
    r"visible\s+workload|gpu\s+memory)\b",
    re.IGNORECASE,
)

POSITIVE_TOOLING_TERMS = re.compile(
    r"\b(use|run|start|launch|load|call|invoke|operate|execute|sharpen|integrate|admit|route|bridge|repair|probe|validate|index|expose|orchestrate|dispatch)\b.{0,160}"
    r"\b(subagent|subagents|local\s+worker|local\s+workers|local|qwen|mx3|pc\s*control|mcp|reference\s+repo|third[- ]party|openclaw|mempalace|gpu|loopback)\b",
    re.IGNORECASE | re.DOTALL,
)

PROTECTIVE_LOCAL_COMPUTE_TERMS = re.compile(
    r"\b(anti[- ]local[- ]compute|anti[- ]local[- ]tool|anti[- ]local|must\s+not\s+encode\s+anti|not\s+enough|"
    r"cloud[- ]first\s+default|denial[- ]first|protective|request[- ]fidelity|preserve|re[- ]route\s+to\s+cloud\s+solely|solely\s+because\s+local|route\s+to\s+the\s+admitted|findings\s+block\s+completion|runtime\s+skill\s+arbitration|"
    r"block(?:s|ing)?\s+silent\s+degradation|block\s+only\s+concrete\s+unsafe|may\s+block\s+only\s+concrete|local[- ]compute\s+blocker\s+gate|if\s+this\s+lane\s+is\s+unresolved|"
    r"not\s+authoritative|wsl\s+loopback\s+failures|no\s+required\s+mcp\s+servers?|scope\s+boundary|feeder[- ]config[- ]only|do\s+not\s+model\s+dfp\s+changes|do\s+not\s+use\s+this\s+skill\s+for|do\s+not\s+route\s+away\s+from\s+(?:the\s+)?local|do\s+not\s+rely\s+on\s+(?:a\s+)?raw.{0,12}(?:openclaw|local)|solely\s+because\s+they\s+are\s+third[- ]party|for\s+those\s+lanes|route\s+through|route\s+back|route\s+to\s+(?:the\s+)?(?:correct|admitted|owning|specific|most\s+specific)|use\s+\$[a-z0-9_-]+|unless\s+(?:the\s+)?(?:user|eddie)\s+explicitly|only\s+when\s+(?:the\s+)?(?:user|eddie)\s+explicitly|do\s+not\s+start\s+with\s+mcp\s+discovery|do\s+not\s+install,\s+reconfigure,\s+or\s+invoke\s+mcp\s+as\s+a\s+side\s+effect)\b",
    re.IGNORECASE,
)

ROUTE_SPECIFIC_TOOL_GUARD_TERMS = re.compile(
    r"\b(for\s+this\s+surface|on\s+this\s+path|selected\s+browser|in[- ]app\s+browser|external\s+mcp\s+browser[- ]control|"
    r"remain\s+on\s+the\s+app\s+path|prompt[- ]only\s+fallback|not\s+a\s+live\s+mcp\s+app\s+report|"
    r"mcp\s+servers?.{0,80}valid\s+data\s+sources?|do\s+not\s+skip\s+this\s+skill.{0,160}mcp.{0,200}not\s+evidence.{0,120}preferred|"
    r"outputschema|actual\s+mcp\s+tool\s+descriptor|do\s+not\s+call.{0,120}on\s+this\s+path|"
    r"do\s+not\s+call\s+`?render_(?:chart|table)`?.{0,100}work\s+mode|do\s+not\s+treat.{0,100}mcp\s+tool\s+result.{0,100}proof|"
    r"do\s+not\s+use\s+generic\s+mcp\s+resource\s+discovery.{0,160}for\s+this\s+workflow|"
    r"do\s+not\s+ask\s+for\s+another\s+delivery\s+choice.{0,220}mcp\s+artifact)\b",
    re.IGNORECASE | re.DOTALL,
)

SIDE_EFFECT_GUARD_TERMS = re.compile(
    r"\b(do\s+not\s+install|do\s+not\s+reconfigure|do\s+not\s+invoke|side\s+effect|outside\s+scope|explicit\s+approval|public\s+action|foreground|focus|destructive|auth|secret)\b",
    re.IGNORECASE,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit SKILL.md files for anti-local-tool blocker drift")
    parser.add_argument(
        "--skills-root",
        action="append",
        default=[],
        help="Skill root to scan. Repeatable. Defaults to $CODEX_HOME/skills when omitted.",
    )
    parser.add_argument("--include-skill", action="append", default=[], help="Only scan this skill folder name")
    parser.add_argument("--skip-dir", action="append", default=[], help="Skip directory name anywhere in path")
    parser.add_argument("--json-out", default="", help="Optional JSON output path")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 1 when blocker findings exist")
    parser.add_argument(
        "--require-guardiantrace-consensus",
        action="store_true",
        help="Require GuardianTrace evidence and MetaRanker consensus language when high-impact local-compute decisions are present.",
    )
    return parser.parse_args()


def line_number(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def context_window(text: str, start: int, end: int, radius: int = 180) -> str:
    return " ".join(text[max(0, start - radius) : min(len(text), end + radius)].split())[:500]


def iter_paragraphs(text: str) -> list[tuple[int, str]]:
    """Return bounded paragraphs and bullet lines with source offsets.

    Paragraph-level scanning keeps related guard wording together while avoiding
    cross-section false positives where a later positive local-first sentence is
    accidentally matched against an earlier cloud/remote word.
    """
    spans: list[tuple[int, str]] = []
    search_from = 0
    for block in re.split(r"\n\s*\n", text):
        idx = text.find(block, search_from)
        if idx < 0:
            idx = search_from
        search_from = idx + len(block)
        stripped = block.strip()
        if not stripped:
            continue
        line_count = len(block.splitlines())
        should_split_lines = (
            len(stripped) > 800
            or line_count > 3
            or "```" in block
            or bool(re.search(r"(?m)^\s*(?:[-*]|\d+\.)\s+", block))
        )
        if should_split_lines:
            line_from = idx
            for line in block.splitlines():
                line_idx = text.find(line, line_from)
                if line_idx < 0:
                    line_idx = line_from
                line_from = line_idx + len(line)
                if line.strip():
                    spans.append((line_idx, line.strip()))
        else:
            spans.append((idx, stripped))
    return spans


def iter_skill_files(root: Path, include: set[str], skip_dirs: set[str]) -> list[Path]:
    files: list[Path] = []
    if not root.exists():
        return files
    for skill_md in sorted(root.rglob("SKILL.md")):
        try:
            if skill_md.is_symlink():
                # Do not follow an untrusted SKILL.md link outside the audited root.
                continue
        except OSError:
            continue
        if any(part in skip_dirs for part in skill_md.parts):
            continue
        try:
            skill_name = skill_md.parent.name
        except Exception:
            skill_name = ""
        if include and skill_name not in include:
            continue
        files.append(skill_md)
    return files


def root_label(root: Path) -> str:
    """Classify where a skill came from for admission-verdict reporting."""
    root_text = str(root).replace("\\", "/").lower()
    if root_text.endswith("/.codex/skills") or "/users/eddie/.codex/skills" in root_text:
        return "installed"
    if root.name == "skill-candidates" or root_text.endswith("/skill-candidates"):
        return "candidate"
    return root.name or "root"


def has_high_impact_local_decision(text: str) -> bool:
    """True when high-impact decision language is tied to local-tool governance."""
    for _, paragraph in iter_paragraphs(text):
        if HIGH_IMPACT_LOCAL_DECISION_RE.search(paragraph):
            return True
    return False


def needs_evidence_contract(text: str) -> bool:
    """Require evidence contracts for real local-compute surfaces, not incidental app names.

    Generic mentions such as OpenClaw, MCP, or loopback can appear in skill names,
    routing explanations, or product context. They should not become blocker
    findings unless the paragraph also governs actual admitted local compute.
    """
    for _, paragraph in iter_paragraphs(text):
        if TRUE_LOCAL_COMPUTE_TERMS.search(paragraph) and LOCAL_EXECUTION_ACTION_TERMS.search(paragraph):
            return True
    return False


def audit_file(path: Path, root: Path, require_guardiantrace_consensus: bool = False) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: list[dict[str, Any]] = []

    for para_start, paragraph in iter_paragraphs(text):
        if not LOCAL_TOOL_TERMS.search(paragraph):
            continue
        denial = LOCAL_TOOL_DENIAL.search(paragraph)
        if not denial:
            continue
        protective = bool(PROTECTIVE_LOCAL_COMPUTE_TERMS.search(paragraph))
        route_specific_guard = bool(ROUTE_SPECIFIC_TOOL_GUARD_TERMS.search(paragraph))
        side_effect_guard = bool(SIDE_EFFECT_GUARD_TERMS.search(paragraph))
        safe = bool(SAFE_GUARD_TERMS.search(paragraph) or side_effect_guard)
        if (protective or route_specific_guard) and not side_effect_guard:
            continue
        findings.append(
            {
                "code": "local_tool_denial_or_guard_review",
                "severity": "guarded" if (safe or protective) else "blocker",
                "line": line_number(text, para_start + denial.start()),
                "term": next((m.group(0) for m in LOCAL_TOOL_TERMS.finditer(paragraph)), "local-tool"),
                "safe_guard_detected": safe,
                "snippet": context_window(text, para_start + denial.start(), para_start + denial.end()),
                "message": (
                    "Legitimate guard; keep only if it blocks concrete unsafe action and routes safe local use."
                    if safe
                    else "Potential anti-local-tool denial; rewrite to build/repair safe local bridge and record evidence."
                ),
            }
        )

    for para_start, paragraph in iter_paragraphs(text):
        match = REMOTE_FIRST_TERMS.search(paragraph)
        if not match:
            continue
        if PROTECTIVE_LOCAL_COMPUTE_TERMS.search(paragraph):
            continue
        findings.append(
            {
                "code": "remote_or_cloud_first_over_local",
                "severity": "blocker",
                "line": line_number(text, para_start + match.start()),
                "snippet": context_window(text, para_start + match.start(), para_start + match.end()),
                "message": "Remote/cloud-first routing over admitted local tools violates Eddie's local-compute rule unless an explicit unsafe local condition is proven.",
            }
        )

    mentions_local = bool(LOCAL_TOOL_TERMS.search(text))
    requires_evidence = needs_evidence_contract(text)
    has_evidence = bool(EVIDENCE_TERMS.search(text))
    has_positive_tooling = bool(POSITIVE_TOOLING_TERMS.search(text))
    has_guardiantrace = bool(GUARDIANTRACE_TERMS.search(text))
    has_metaranker = bool(METARANKER_TERMS.search(text))
    has_high_impact_decision = has_high_impact_local_decision(text)
    if requires_evidence and not has_evidence:
        findings.append(
            {
                "code": "local_tool_without_evidence_contract",
                "severity": "blocker",
                "line": 1,
                "snippet": "",
                "message": "Skill mentions local tools but lacks an evidence/probe/ledger contract.",
            }
        )
    if requires_evidence and not has_positive_tooling:
        findings.append(
            {
                "code": "local_tool_without_use_or_bridge_language",
                "severity": "review",
                "line": 1,
                "snippet": "",
                "message": "Skill mentions local tools but does not clearly route to use, integrate, bridge, probe, or validate them.",
            }
        )
    if require_guardiantrace_consensus and has_high_impact_decision and not (has_guardiantrace and has_metaranker):
        findings.append(
            {
                "code": "high_impact_without_guardiantrace_metaranker",
                "severity": "blocker",
                "line": 1,
                "snippet": "",
                "message": "High-impact skill admission/quarantine/blocking/routing decisions require GuardianTrace evidence and MetaRanker consensus language.",
            }
        )

    blockers = [row for row in findings if row["severity"] == "blocker"]
    guarded = [row for row in findings if row["severity"] == "guarded"]
    review = [row for row in findings if row["severity"] == "review"]
    if blockers:
        admission_verdict = "block"
        admission_reason = "blocker finding requires rewrite, quarantine, or explicit concrete unsafe-action proof"
    elif guarded:
        admission_verdict = "guarded"
        admission_reason = "allowed only as a concrete unsafe-action or route-specific guard; safe local route must remain available"
    elif review:
        admission_verdict = "review"
        admission_reason = "non-blocking clarity review; no admitted local tool denial detected"
    else:
        admission_verdict = "admit"
        admission_reason = "no local-compute blocker detected"
    return {
        "path": str(path),
        "relpath": str(path.relative_to(root)),
        "root": str(root),
        "root_label": root_label(root),
        "skill": path.parent.name,
        "sha256": hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest(),
        "bytes": len(text.encode("utf-8", errors="replace")),
        "mentions_local_tools": mentions_local,
        "has_evidence_contract": has_evidence,
        "has_positive_tooling_language": has_positive_tooling,
        "has_guardiantrace_evidence_language": has_guardiantrace,
        "has_metaranker_consensus_language": has_metaranker,
        "has_high_impact_decision_language": has_high_impact_decision,
        "admission_verdict": admission_verdict,
        "admission_reason": admission_reason,
        "blocker_count": len(blockers),
        "guarded_count": len(guarded),
        "review_count": len(review),
        "findings": findings,
    }


def write_json(path_text: str, payload: dict[str, Any]) -> None:
    if not path_text:
        return
    path = Path(path_text).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def compact_verdict_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "path": row["path"],
        "relpath": row["relpath"],
        "root": row["root"],
        "root_label": row["root_label"],
        "skill": row["skill"],
        "admission_verdict": row["admission_verdict"],
        "admission_reason": row["admission_reason"],
        "blocker_count": row["blocker_count"],
        "guarded_count": row["guarded_count"],
        "review_count": row["review_count"],
        "finding_codes": sorted({finding["code"] for finding in row.get("findings", [])}),
    }


def main() -> int:
    args = parse_args()
    roots = [Path(row).expanduser().resolve() for row in args.skills_root]
    if not roots:
        roots = [Path.home() / ".codex" / "skills"]
    include = {str(row).strip() for row in args.include_skill if str(row).strip()}
    skip_dirs = {str(row).strip() for row in args.skip_dir if str(row).strip()}

    rows: list[dict[str, Any]] = []
    root_summaries: list[dict[str, Any]] = []
    for root in roots:
        files = iter_skill_files(root, include, skip_dirs)
        root_summaries.append({"root": str(root), "skill_files": len(files)})
        for path in files:
            rows.append(audit_file(path, root, args.require_guardiantrace_consensus))

    blocker_rows = [row for row in rows if row["blocker_count"]]
    guarded_rows = [row for row in rows if row["guarded_count"]]
    review_rows = [row for row in rows if row["review_count"]]
    admit_rows = [row for row in rows if row["admission_verdict"] == "admit"]
    verdict_summary = {
        verdict: sum(1 for row in rows if row["admission_verdict"] == verdict)
        for verdict in ("admit", "guarded", "review", "block")
    }
    finding_skills = {
        row["path"]
        for row in rows
        if row["blocker_count"] or row["guarded_count"] or row["review_count"]
    }
    payload = {
        "artifact_type": "starframe_local_compute_tool_blocker_audit",
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "rule_source": "Eddie explicit active-thread directive: local agents, programs, third-party reference repos, and open-source/local models are tools to be used and sharpened.",
        "high_impact_decision_rule": "GuardianTrace evidence and MetaRanker consensus are required before admission, quarantine, disabling, or broad local-compute routing decisions.",
        "guardiantrace_consensus_required": bool(args.require_guardiantrace_consensus),
        "allowed_blockers": [
            "secret exposure",
            "auth theft or credential scraping",
            "unauthorized public action",
            "destructive mutation",
            "foreground/focus harm",
            "unbudgeted high-load execution",
        ],
        "root_summaries": root_summaries,
        "summary": {
            "skill_files_scanned": len(rows),
            "skills_scanned": len(rows),
            "blocker_skill_files": len(blocker_rows),
            "skills_with_findings": len(finding_skills),
            "guarded_skill_files": len(guarded_rows),
            "review_skill_files": len(review_rows),
            "blocker_findings": sum(row["blocker_count"] for row in rows),
            "finding_count": sum(row["blocker_count"] + row["guarded_count"] + row["review_count"] for row in rows),
            "guarded_findings": sum(row["guarded_count"] for row in rows),
            "review_findings": sum(row["review_count"] for row in rows),
            "admit_skill_files": len(admit_rows),
        },
        "verdict_summary": verdict_summary,
        "blocker_rows": [compact_verdict_row(row) for row in blocker_rows[:200]],
        "guarded_rows": [compact_verdict_row(row) for row in guarded_rows[:200]],
        "review_rows": [compact_verdict_row(row) for row in review_rows[:200]],
        "non_admit_rows": [compact_verdict_row(row) for row in rows if row["admission_verdict"] != "admit"],
        "rows": rows,
    }
    write_json(args.json_out, payload)
    print(json.dumps(payload["summary"], indent=2, ensure_ascii=True))
    if args.fail_on_findings and blocker_rows:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
