#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any


SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "node_modules", "dist", "build"}


def iter_skill_files(path: Path) -> list[Path]:
    files: list[Path] = []
    if not path.exists():
        return files
    for dirpath, dirnames, filenames in os.walk(path):
        next_dirnames: list[str] = []
        for dirname in sorted(dirnames):
            if dirname in SKIP_DIRS:
                continue
            dir_path = Path(dirpath) / dirname
            if dir_path.is_symlink():
                files.append(dir_path)
                continue
            next_dirnames.append(dirname)
        dirnames[:] = next_dirnames
        for filename in sorted(filenames):
            files.append(Path(dirpath) / filename)
    return files


def read_file_for_evidence(file_path: Path) -> tuple[bytes, str | None, str]:
    if file_path.is_symlink():
        try:
            target = os.readlink(file_path)
            return f"SYMLINK:{target}".encode("utf-8"), None, "symlink"
        except OSError as exc:
            return f"SYMLINK_ERROR:{exc}".encode("utf-8"), str(exc), "symlink"
    try:
        return file_path.read_bytes(), None, "file"
    except OSError as exc:
        return f"ERROR:{exc}".encode("utf-8"), str(exc), "file"


def manifest_file(file_path: Path, root: Path) -> dict[str, Any]:
    rel = file_path.relative_to(root).as_posix()
    data, error, kind = read_file_for_evidence(file_path)
    row: dict[str, Any] = {
        "relative_path": rel,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }
    if kind != "file":
        row["kind"] = kind
    if error is not None:
        row["error"] = error
    return row


def manifest_dir(path: Path) -> list[dict[str, Any]]:
    return [manifest_file(file_path, path) for file_path in iter_skill_files(path)]


def digest_dir(path: Path) -> dict[str, Any]:
    digest = hashlib.sha256()
    files = 0
    bytes_ = 0
    errors: list[str] = []
    for file_path in iter_skill_files(path):
        rel = file_path.relative_to(path).as_posix()
        data, error, _kind = read_file_for_evidence(file_path)
        if error is not None:
            errors.append(f"{rel}: {error}")
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
        files += 1
        bytes_ += len(data)
    return {"sha256": digest.hexdigest(), "files": files, "bytes": bytes_, "errors": errors[:5]}


def compare_file_manifests(windows_skill_root: Path, wsl_skill_root: Path) -> dict[str, Any]:
    windows_manifest = {row["relative_path"]: row for row in manifest_dir(windows_skill_root)}
    wsl_manifest = {row["relative_path"]: row for row in manifest_dir(wsl_skill_root)}
    windows_paths = set(windows_manifest)
    wsl_paths = set(wsl_manifest)
    changed: list[dict[str, Any]] = []
    same_count = 0
    for rel in sorted(windows_paths & wsl_paths):
        windows_row = windows_manifest[rel]
        wsl_row = wsl_manifest[rel]
        if (
            windows_row.get("sha256") == wsl_row.get("sha256")
            and windows_row.get("bytes") == wsl_row.get("bytes")
            and windows_row.get("error") == wsl_row.get("error")
        ):
            same_count += 1
            continue
        changed.append(
            {
                "relative_path": rel,
                "windows": {key: value for key, value in windows_row.items() if key != "relative_path"},
                "wsl": {key: value for key, value in wsl_row.items() if key != "relative_path"},
            }
        )
    return {
        "windows_file_count": len(windows_manifest),
        "wsl_file_count": len(wsl_manifest),
        "same_count": same_count,
        "windows_only": [windows_manifest[rel] for rel in sorted(windows_paths - wsl_paths)],
        "wsl_only": [wsl_manifest[rel] for rel in sorted(wsl_paths - windows_paths)],
        "changed": changed,
    }


def skill_names(root: Path) -> list[str]:
    if not root.exists():
        return []
    return sorted(entry.name for entry in root.iterdir() if entry.is_dir() and entry.name not in SKIP_DIRS)


def compare_skill_roots(
    *,
    windows_skills_root: Path,
    wsl_skills_root: Path,
    include_skills: list[str] | None = None,
) -> dict[str, Any]:
    windows_names = set(skill_names(windows_skills_root))
    wsl_names = set(skill_names(wsl_skills_root))
    if include_skills:
        selected = set(include_skills)
        windows_names &= selected
        wsl_names &= selected
    else:
        selected = windows_names | wsl_names

    common = sorted((windows_names & wsl_names) & selected)
    content_diffs: list[dict[str, Any]] = []
    for name in common:
        windows_digest = digest_dir(windows_skills_root / name)
        wsl_digest = digest_dir(wsl_skills_root / name)
        if windows_digest != wsl_digest:
            content_diffs.append(
                {
                    "name": name,
                    "windows": windows_digest,
                    "wsl": wsl_digest,
                    "file_diffs": compare_file_manifests(windows_skills_root / name, wsl_skills_root / name),
                }
            )

    return {
        "windows_skills_root": str(windows_skills_root),
        "wsl_skills_root": str(wsl_skills_root),
        "include_skills": sorted(include_skills or []),
        "windows_count": len(windows_names),
        "wsl_count": len(wsl_names),
        "missing_in_wsl": sorted((windows_names - wsl_names) & selected),
        "missing_in_windows": sorted((wsl_names - windows_names) & selected),
        "content_diff_count": len(content_diffs),
        "content_diffs": content_diffs,
        "parity_ok": not content_diffs and windows_names == wsl_names,
    }


def build_candidate_plan(
    *,
    windows_skills_root: Path,
    wsl_skills_root: Path,
    include_skills: list[str] | None = None,
) -> dict[str, Any]:
    comparison = compare_skill_roots(
        windows_skills_root=windows_skills_root,
        wsl_skills_root=wsl_skills_root,
        include_skills=include_skills,
    )
    actions: list[dict[str, Any]] = []
    for name in comparison["missing_in_wsl"]:
        source_digest = digest_dir(windows_skills_root / name)
        copy_manifest = manifest_dir(windows_skills_root / name)
        actions.append(
            {
                "skill": name,
                "action": "copy_windows_to_wsl_candidate",
                "source": str(windows_skills_root / name),
                "destination": str(wsl_skills_root / name),
                "source_digest": source_digest,
                "copy_manifest": copy_manifest,
                "reason": "skill exists in Windows skills root but not WSL skills root",
                "mutates": False,
            }
        )
    for name in comparison["missing_in_windows"]:
        actions.append(
            {
                "skill": name,
                "action": "review_wsl_only_skill_before_copy",
                "source": str(wsl_skills_root / name),
                "destination": str(windows_skills_root / name),
                "reason": "skill exists in WSL skills root but not Windows skills root",
                "mutates": False,
            }
        )
    for row in comparison["content_diffs"]:
        name = row["name"]
        actions.append(
            {
                "skill": name,
                "action": "manual_diff_review_required",
                "windows": row["windows"],
                "wsl": row["wsl"],
                "file_diffs": row["file_diffs"],
                "reason": "skill exists in both roots but directory digests differ",
                "mutates": False,
            }
        )
    return {
        "ok": comparison["parity_ok"],
        "mode": "candidate_only_no_apply",
        "comparison": comparison,
        "actions": actions,
        "action_count": len(actions),
        "approval_required": bool(actions),
        "notes": [
            "This script never mutates either skills root.",
            "Use the plan as an approval packet before any mirror write.",
            "Missing skills may be copied only after operator approval.",
            "Content diffs require file-level review before choosing a direction.",
        ],
    }


def build_markdown(plan: dict[str, Any]) -> str:
    comparison = plan["comparison"]
    lines = [
        "# WSL skill mirror reconciliation candidate",
        "",
        f"- mode: `{plan['mode']}`",
        f"- parity ok: `{str(plan['ok']).lower()}`",
        f"- approval required: `{str(plan['approval_required']).lower()}`",
        f"- action count: `{plan['action_count']}`",
        "",
        "## Summary",
        "",
        f"- missing in WSL: `{len(comparison['missing_in_wsl'])}`",
        f"- missing in Windows: `{len(comparison['missing_in_windows'])}`",
        f"- content diffs: `{comparison['content_diff_count']}`",
        "",
        "## Candidate actions",
        "",
        "| Skill | Action | Reason |",
        "| --- | --- | --- |",
    ]
    for action in plan["actions"]:
        lines.append(f"| `{action['skill']}` | `{action['action']}` | {action['reason']} |")
    if not plan["actions"]:
        lines.append("| none | `none` | skill roots already match |")
    lines.extend(["", "## File-level evidence", ""])
    for action in plan["actions"]:
        lines.append(f"### `{action['skill']}`")
        lines.append("")
        lines.append(f"- action: `{action['action']}`")
        if action["action"] == "copy_windows_to_wsl_candidate":
            source_digest = action["source_digest"]
            lines.append(
                "- copy manifest: "
                f"`{len(action['copy_manifest'])}` files, "
                f"`{source_digest['bytes']}` bytes, "
                f"source sha256 `{source_digest['sha256']}`"
            )
        elif action["action"] == "manual_diff_review_required":
            file_diffs = action["file_diffs"]
            lines.append(
                "- diff manifest: "
                f"`{len(file_diffs['windows_only'])}` Windows-only, "
                f"`{len(file_diffs['wsl_only'])}` WSL-only, "
                f"`{len(file_diffs['changed'])}` changed, "
                f"`{file_diffs['same_count']}` same"
            )
        else:
            lines.append("- file manifest: review source manually before choosing copy direction")
        lines.append("")
    lines.extend(
        [
            "",
            "## Notes",
            "",
        ]
    )
    for note in plan["notes"]:
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a candidate-only WSL skill mirror reconciliation plan.")
    parser.add_argument("--windows-skills-root", type=Path, required=True)
    parser.add_argument("--wsl-skills-root", type=Path, required=True)
    parser.add_argument("--include-skill", action="append", default=[])
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--md-out", type=Path, default=None)
    parser.add_argument(
        "--fail-on-drift",
        action="store_true",
        help="Return nonzero when the two roots differ. The plan is still report-only.",
    )
    return parser.parse_args()


def write_text(path: Path | None, text: str) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    args = parse_args()
    plan = build_candidate_plan(
        windows_skills_root=args.windows_skills_root,
        wsl_skills_root=args.wsl_skills_root,
        include_skills=args.include_skill or None,
    )
    json_text = json.dumps(plan, indent=2, ensure_ascii=True) + "\n"
    write_text(args.json_out, json_text)
    write_text(args.md_out, build_markdown(plan))
    print(json_text)
    return 1 if args.fail_on_drift and not plan["ok"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
