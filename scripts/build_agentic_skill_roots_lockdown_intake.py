from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

DEFAULT_SKILLS_ROOT = r"%USERPROFILE%\.codex\skills"
DEFAULT_SOURCE_ROOT = r"%STARFRAME_REPO_ROOT%\_3rdParty-Clones"
DEFAULT_WORKSTREAM_ROOT = r"%USERPROFILE%\.codex\workstreams\third_party_repository_expert"

AGENTIC_ROOTS: tuple[dict[str, Any], ...] = (
    {
        "id": "stop-slop",
        "source_repo": "stop-slop",
        "source_expected_origin": "https://github.com/hardikpandya/stop-slop.git",
        "local_skill_dirs": ("stop-slop", "stop-slop-starframe-visible-proof-wrapper"),
        "private_surface": "STARFRAME receipts, dashboard cards, handoffs, PR text drafts, and prose cleanup through the visible-proof wrapper.",
        "admission_note": "Use the STARFRAME wrapper as the admitted route; direct upstream stop-slop remains candidate until pinned/audited.",
    },
    {
        "id": "taste",
        "source_repo": "taste-skill",
        "source_expected_origin": "https://github.com/Leonxlnx/taste-skill.git",
        "local_skill_dirs": ("taste-skill",),
        "private_surface": "Frontend/dashboard/operator-card design review for Media Workbench, MetaHarness, and app UI surfaces.",
        "admission_note": "Installed folder name and frontmatter name differ; needs lockdown audit before promotion.",
    },
    {
        "id": "last30days",
        "source_repo": "last30days-skill",
        "source_expected_origin": "https://github.com/mvanhorn/last30days-skill.git",
        "local_skill_dirs": ("last30days",),
        "private_surface": "Web Intelligence candidate mining and current-discussion watchlists, with auth/network boundaries preserved.",
        "admission_note": "Installed but not pinned immutable in the local admission lists.",
    },
    {
        "id": "remotion",
        "source_repo": "remotion-skills",
        "source_expected_origin": "https://github.com/remotion-dev/skills.git",
        "local_skill_dirs": ("remotion-best-practices", "remotion-to-hyperframes"),
        "private_surface": "Media Workbench video composition support and HyperFrames migration planning.",
        "admission_note": "Installed but not pinned immutable in the local admission lists.",
    },
    {
        "id": "hyperframes",
        "source_repo": "hyperframes",
        "source_expected_origin": "https://github.com/heygen-com/hyperframes.git",
        "local_skill_dirs": (
            "hyperframes",
            "hyperframes-animation",
            "hyperframes-cli",
            "hyperframes-core",
            "hyperframes-creative",
            "hyperframes-media",
            "hyperframes-registry",
        ),
        "private_surface": "Media Workbench motion graphics, operator-visible animation/video composition, and registry-block planning.",
        "admission_note": "Installed but not pinned immutable in the local admission lists; runtime/generation use remains explicitly gated.",
    },
    {
        "id": "gstack",
        "source_repo": "gstack",
        "source_expected_origin": "https://github.com/garrytan/gstack.git",
        "local_skill_dirs": (
            "gstack",
            "gstack-careful",
            "gstack-context-restore",
            "gstack-context-save",
            "gstack-design-review",
            "gstack-guard",
            "gstack-investigate",
            "gstack-plan-ceo-review",
        ),
        "private_surface": "QA/browser dogfooding, planning, context recovery, and agentic workflow support under STARFRAME authority.",
        "admission_note": "Installed but not pinned immutable; broad script surface and local-compute wording require audit before admission.",
    },
    {
        "id": "graphify",
        "source_repo": "graphify",
        "source_expected_origin": "https://github.com/safishamsi/graphify.git",
        "local_skill_dirs": ("graphify",),
        "private_surface": "Potential PC Control/MetaHarness graph extraction, repo-map visualization, and knowledge-graph support.",
        "admission_note": "Tool repo is present as a reference clone, but no local SKILL.md route is installed.",
    },
    {
        "id": "understand-anything",
        "source_repo": "Understand-Anything",
        "source_expected_origin": "https://github.com/Egonex-AI/Understand-Anything.git",
        "local_skill_dirs": ("understand-anything",),
        "private_surface": "Potential Web Intelligence / multimodal understanding / document-analysis reference pattern support.",
        "admission_note": "Tool repo is present as a reference clone, but no local SKILL.md route is installed.",
    },
)

CLASSIFICATIONS = {
    "admitted_local_skill",
    "candidate_skill_installed_needs_audit",
    "tool_repo_not_direct_skill",
    "watch_only",
    "exact_blocker",
}

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---", re.DOTALL)


def _is_windows_path(value: str) -> bool:
    return len(value) >= 3 and value[1] == ":" and value[2] in {"\\", "/"}


def _expand_placeholders(value: str) -> str:
    """Expand public-safe STARFRAME path placeholders when the host provides them."""
    text = value
    userprofile = os.environ.get("USERPROFILE")
    if userprofile:
        text = text.replace("%USERPROFILE%", userprofile)
    elif os.name != "nt" and text.startswith("%USERPROFILE%"):
        # Keep the source public-safe while still making the default useful in WSL
        # mirrors where HOME points at the Codex user's Linux account.
        home = os.environ.get("HOME")
        if home:
            text = text.replace("%USERPROFILE%", home, 1).replace("\\", "/")

    repo_root = os.environ.get("STARFRAME_REPO_ROOT") or os.environ.get("GITHUB_ROOT")
    if repo_root:
        text = text.replace("%STARFRAME_REPO_ROOT%", repo_root)
    return text


def _local_path(value: str | Path) -> Path:
    text = _expand_placeholders(str(value))
    if os.name == "nt" or not _is_windows_path(text):
        return Path(text)
    drive = text[0].lower()
    tail = text[2:].replace("\\", "/").lstrip("/")
    return Path("/mnt") / drive / tail


def _windows_path(value: str | Path) -> str:
    text = str(value)
    if _is_windows_path(text):
        return text.replace("/", "\\")
    path = Path(text)
    parts = path.parts
    if len(parts) >= 3 and parts[0] == "/" and parts[1] == "mnt" and len(parts[2]) == 1:
        drive = parts[2].upper()
        tail = "\\".join(parts[3:])
        return f"{drive}:\\{tail}" if tail else f"{drive}:\\"
    return text.replace("/", "\\")


def _sha256_or_none(path: Path) -> str | None:
    try:
        if path.is_file():
            h = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    h.update(chunk)
            return h.hexdigest()
    except OSError:
        return None
    return None


def _read_list(path: Path) -> set[str]:
    try:
        return {line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip() and not line.strip().startswith("#")}
    except OSError:
        return set()


def _parse_frontmatter(skill_md: Path) -> dict[str, Any]:
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"exists": False}
    match = FRONTMATTER_RE.match(text)
    frontmatter = match.group(1) if match else ""
    parsed: dict[str, Any] = {"exists": True, "line_count": len(text.splitlines()), "sha256": _sha256_or_none(skill_md)}
    for raw_line in frontmatter.splitlines():
        line = raw_line.strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"\'')
        if key in {"name", "version", "description"}:
            parsed[key] = value
    parsed["frontmatter_present"] = bool(match)
    return parsed


def _run_git(root: Path, args: list[str], timeout_s: float = 4.0) -> str | None:
    try:
        completed = subprocess.run(["git", "-C", str(root), *args], check=False, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    except Exception:  # noqa: BLE001 - collector must not fail the whole map on git edge cases
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()


def _source_repo_status(source_root: Path, spec: dict[str, Any], *, check_git: bool, check_status: bool) -> dict[str, Any]:
    repo = source_root / spec["source_repo"]
    exists = repo.exists()
    git: dict[str, Any] = {"checked": False}
    if exists and (repo / ".git").exists() and check_git:
        git = {
            "checked": True,
            "branch": _run_git(repo, ["branch", "--show-current"]),
            "head_short": _run_git(repo, ["rev-parse", "--short=12", "HEAD"]),
            "origin": _run_git(repo, ["remote", "get-url", "origin"]),
            "status_untracked_no": (_run_git(repo, ["status", "--short", "-uno"], timeout_s=4.0) if check_status else "not_checked"),
        }
        if git["status_untracked_no"] == "":
            git["status_untracked_no"] = "clean"
    marks = {}
    for rel in ("SKILL.md", "skills", "README.md", "LICENSE", "package.json", "pyproject.toml", "AGENTS.md", "SECURITY.md"):
        p = repo / rel
        marks[rel] = {"exists": p.exists(), "is_dir": p.is_dir(), "is_file": p.is_file()}
    source_skillmds: list[str] = []
    skills_dir = repo / "skills"
    if skills_dir.exists():
        for pattern in ("*/SKILL.md", "*/*/SKILL.md"):
            for skill_md in skills_dir.glob(pattern):
                source_skillmds.append(_windows_path(skill_md))
    elif (repo / "SKILL.md").exists():
        source_skillmds.append(_windows_path(repo / "SKILL.md"))
    return {
        "repo_name": spec["source_repo"],
        "windows_path": _windows_path(repo),
        "exists": exists,
        "expected_origin": spec["source_expected_origin"],
        "git": git,
        "origin_matches_expected_when_checked": (
            bool(git.get("checked")) and git.get("origin") == spec["source_expected_origin"]
        ),
        "origin_verification": (
            "not_checked"
            if not git.get("checked")
            else "verified"
            if git.get("origin") == spec["source_expected_origin"]
            else "unverified_missing"
            if not git.get("origin")
            else "mismatch"
        ),
        "markers": marks,
        "source_skillmds": source_skillmds,
        "source_skillmd_count": len(source_skillmds),
    }


def _local_skill_status(skills_root: Path, skill_dir: str, whitelist: set[str], immutable: set[str], blacklist: set[str]) -> dict[str, Any]:
    root = skills_root / skill_dir
    skill_md = root / "SKILL.md"
    frontmatter = _parse_frontmatter(skill_md)
    frontmatter_name = frontmatter.get("name")
    folder_admitted = skill_dir in whitelist and skill_dir in immutable and skill_dir not in blacklist
    name_admitted = bool(frontmatter_name and frontmatter_name in whitelist and frontmatter_name in immutable and frontmatter_name not in blacklist)
    admitted = folder_admitted or name_admitted
    return {
        "folder": skill_dir,
        "windows_path": _windows_path(root),
        "exists": root.exists(),
        "skill_md_exists": skill_md.exists(),
        "skill_md_windows_path": _windows_path(skill_md),
        "frontmatter": frontmatter,
        "frontmatter_name": frontmatter_name,
        "folder_in_whitelist": skill_dir in whitelist,
        "folder_in_immutable": skill_dir in immutable,
        "folder_in_blacklist": skill_dir in blacklist,
        "frontmatter_name_in_whitelist": frontmatter_name in whitelist if frontmatter_name else False,
        "frontmatter_name_in_immutable": frontmatter_name in immutable if frontmatter_name else False,
        "frontmatter_name_in_blacklist": frontmatter_name in blacklist if frontmatter_name else False,
        "lockdown_admitted": admitted,
        "admission_blockers": _skill_admission_blockers(skill_dir, frontmatter_name, root.exists(), skill_md.exists(), admitted),
    }


def _skill_admission_blockers(skill_dir: str, frontmatter_name: str | None, root_exists: bool, skill_md_exists: bool, admitted: bool) -> list[str]:
    blockers: list[str] = []
    if not root_exists:
        blockers.append("local_skill_folder_missing")
    if root_exists and not skill_md_exists:
        blockers.append("skill_md_missing")
    if skill_md_exists and not frontmatter_name:
        blockers.append("frontmatter_name_missing")
    if frontmatter_name and frontmatter_name != skill_dir:
        blockers.append("folder_frontmatter_name_mismatch")
    if skill_md_exists and not admitted:
        blockers.append("not_whitelisted_and_immutable")
    return blockers


def _classify(
    local_rows: list[dict[str, Any]],
    source: dict[str, Any],
    audit_hits: list[dict[str, Any]] | None = None,
    artifact_hits: list[dict[str, Any]] | None = None,
) -> str:
    installed = [row for row in local_rows if row["skill_md_exists"]]
    admitted = [row for row in installed if row["lockdown_admitted"]]
    blockers = [blocker for row in local_rows for blocker in row["admission_blockers"]]
    if installed and (audit_hits or artifact_hits):
        return "candidate_skill_installed_needs_audit"
    if installed and len(admitted) == len(installed) and not blockers:
        return "admitted_local_skill"
    if installed:
        return "candidate_skill_installed_needs_audit"
    if source["exists"] and source["source_skillmd_count"] == 0:
        return "tool_repo_not_direct_skill"
    if source["exists"] and source["source_skillmd_count"] > 0:
        return "watch_only"
    return "exact_blocker"


def build_map(
    *,
    skills_root: str | Path = DEFAULT_SKILLS_ROOT,
    source_root: str | Path = DEFAULT_SOURCE_ROOT,
    check_git: bool = False,
    check_status: bool = False,
    blocker_audit_path: str | Path | None = None,
    artifact_hygiene_path: str | Path | None = None,
) -> dict[str, Any]:
    skills_root_local = _local_path(skills_root)
    source_root_local = _local_path(source_root)
    whitelist = _read_list(skills_root_local / ".whitelist.local")
    immutable = _read_list(skills_root_local / ".immutable.local")
    blacklist = _read_list(skills_root_local / ".blacklist.local")
    blocker_audit = _read_optional_json(blocker_audit_path)
    artifact_hygiene = _read_optional_json(artifact_hygiene_path)
    rows: list[dict[str, Any]] = []
    for spec in AGENTIC_ROOTS:
        source = _source_repo_status(source_root_local, spec, check_git=check_git, check_status=check_status)
        local_rows = [_local_skill_status(skills_root_local, skill_dir, whitelist, immutable, blacklist) for skill_dir in spec["local_skill_dirs"]]
        row_blockers = sorted({blocker for local in local_rows for blocker in local["admission_blockers"]})
        audit_hits = _audit_hits_for_group(blocker_audit, spec["local_skill_dirs"])
        artifact_hits = _artifact_hits_for_group(artifact_hygiene, spec["local_skill_dirs"])
        # Preserve supplied findings in the admission decision, not only as
        # informational columns. A hit keeps the group out of admitted status.
        if audit_hits:
            row_blockers.append("local_compute_audit_findings")
        if artifact_hits:
            row_blockers.append("artifact_hygiene_findings")
        row_blockers = sorted(set(row_blockers))
        classification = _classify(local_rows, source, audit_hits, artifact_hits)
        rows.append(
            {
                "id": spec["id"],
                "classification": classification,
                "source_repo": source,
                "local_skills": local_rows,
                "private_starframe_surface": spec["private_surface"],
                "admission_note": spec["admission_note"],
                "admission_blockers": row_blockers,
                "local_compute_audit_hits": audit_hits,
                "artifact_hygiene_hits": artifact_hits,
                "visible_proof_boundary": "Skill existence and static admission are support evidence only until used in a real STARFRAME workflow with operator-visible effect.",
            }
        )
    summary = {name: sum(1 for row in rows if row["classification"] == name) for name in sorted(CLASSIFICATIONS)}
    return {
        "schema": "starframe.skill_arbiter.agentic_skill_roots_lockdown_intake.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "static_no_install_no_update_no_runtime",
        "inputs": {
            "skills_root": _windows_path(skills_root),
            "source_root": _windows_path(source_root),
            "check_git": check_git,
            "check_status": check_status,
            "blocker_audit_path": _windows_path(blocker_audit_path) if blocker_audit_path else None,
            "artifact_hygiene_path": _windows_path(artifact_hygiene_path) if artifact_hygiene_path else None,
        },
        "summary": summary,
        "rows": rows,
        "promotion_gates": [
            "local skill folder contains SKILL.md with valid frontmatter",
            "skill name/folder mismatch reconciled or documented",
            "artifact hygiene scan clean or cleanup receipt present",
            "request-neutering audit clean",
            "local-compute blocker audit clean or MetaRanker/GuardianTrace exception recorded",
            "lockdown arbitration emits admit action with max_rg and persistent_nonzero reviewed",
            "passing skill pinned in .whitelist.local and .immutable.local",
            "visible-proof workflow demonstrates operator-visible effect before readiness claims",
        ],
        "trust_ledger": {
            "no_install": True,
            "no_clone_update_pull_stash": True,
            "no_public_action": True,
            "no_runtime_gpu_generation_training": True,
            "no_stage_commit_push": True,
            "support_evidence_not_completion": True,
            "candidate_only": True,
        },
    }


def _read_optional_json(path: str | Path | None) -> dict[str, Any] | None:
    if not path:
        return None
    p = _local_path(path)
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None


def _audit_hits_for_group(audit: dict[str, Any] | None, skill_dirs: tuple[str, ...]) -> list[dict[str, Any]]:
    if not audit:
        return []
    wanted = set(skill_dirs)
    hits: list[dict[str, Any]] = []
    for row in audit.get("rows", []):
        if row.get("skill") in wanted and (row.get("blocker_count") or row.get("review_count") or row.get("guarded_count")):
            hits.append(
                {
                    "skill": row.get("skill"),
                    "blocker_count": row.get("blocker_count", 0),
                    "review_count": row.get("review_count", 0),
                    "guarded_count": row.get("guarded_count", 0),
                    "findings": row.get("findings", []),
                }
            )
    return hits


def _artifact_hits_for_group(scan: dict[str, Any] | None, skill_dirs: tuple[str, ...]) -> list[dict[str, Any]]:
    if not scan:
        return []
    wanted = set(skill_dirs)
    hits: list[dict[str, Any]] = []
    for row in scan.get("rows", []):
        if row.get("skill") in wanted and (row.get("artifact_count") or row.get("exit_code")):
            hits.append(row)
    return hits


def write_outputs(payload: dict[str, Any], json_out: str | Path, md_out: str | Path | None = None) -> dict[str, str | None]:
    json_path = _local_path(json_out)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_sha = None
    if md_out:
        md_path = _local_path(md_out)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_markdown(payload), encoding="utf-8")
        md_sha = _sha256_or_none(md_path)
    return {"json_sha256": _sha256_or_none(json_path), "md_sha256": md_sha}


def render_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Agentic Skill Roots Lockdown Intake Map",
        "",
        f"- Generated: {payload['generated_at']}",
        f"- Mode: {payload['mode']}",
        "- Visible-proof boundary: skill existence is support-only until used in a real STARFRAME workflow with operator-visible effect.",
        "",
        "## Summary",
    ]
    for key, value in payload["summary"].items():
        lines.append(f"- {key}: {value}")
    lines += [
        "",
        "## Intake Rows",
        "| Root | Classification | Source repo | Local skill dirs | Private STARFRAME surface | Blockers |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in payload["rows"]:
        local_dirs = ", ".join(local["folder"] for local in row["local_skills"] if local["exists"]) or "none"
        blockers = ", ".join(row["admission_blockers"]) or "none"
        lines.append(
            "| {id} | {classification} | `{source}` | {local_dirs} | {surface} | {blockers} |".format(
                id=row["id"],
                classification=row["classification"],
                source=row["source_repo"]["windows_path"],
                local_dirs=local_dirs,
                surface=row["private_starframe_surface"].replace("|", "/"),
                blockers=blockers.replace("|", "/"),
            )
        )
    lines += ["", "## Promotion Gates"]
    for gate in payload["promotion_gates"]:
        lines.append(f"- {gate}")
    lines += [
        "",
        "## Trust Ledger",
        "No install. No clone/update/pull/stash. No public action. No runtime/GPU/generation/training. No stage/commit/push. No readiness claim.",
        "ZZ. ALWAYS RECHECK THE OPEN WORK AND LOOK FOR MORE TO DO",
        "",
    ]
    return "\n".join(lines)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build static lockdown intake map for installed agentic skill roots.")
    parser.add_argument("--skills-root", default=DEFAULT_SKILLS_ROOT)
    parser.add_argument("--source-root", default=DEFAULT_SOURCE_ROOT)
    parser.add_argument("--json-out", default=str(Path(DEFAULT_WORKSTREAM_ROOT) / "AGENTIC_SKILL_ROOTS_LOCKDOWN_INTAKE_current.json"))
    parser.add_argument("--md-out", default=str(Path(DEFAULT_WORKSTREAM_ROOT) / "AGENTIC_SKILL_ROOTS_LOCKDOWN_INTAKE_current.md"))
    parser.add_argument("--blocker-audit-path", default="")
    parser.add_argument("--artifact-hygiene-path", default="")
    parser.add_argument("--check-git", action="store_true")
    parser.add_argument("--check-status", action="store_true", help="Run git status -uno with short timeout for source repos. No fetch/pull.")
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    payload = build_map(
        skills_root=args.skills_root,
        source_root=args.source_root,
        check_git=args.check_git,
        check_status=args.check_status,
        blocker_audit_path=args.blocker_audit_path or None,
        artifact_hygiene_path=args.artifact_hygiene_path or None,
    )
    hashes = write_outputs(payload, args.json_out, args.md_out)
    print(json.dumps({"json_out": args.json_out, "md_out": args.md_out, **hashes}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
