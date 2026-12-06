#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any
import uuid


WSL_MOUNT_RE = re.compile(r"^/mnt/([a-zA-Z])/(.*)$")
WINDOWS_DRIVE_RE = re.compile(r"^([a-zA-Z]):[\\/](.*)$")


def host_path(value: str | os.PathLike[str]) -> Path:
    """Return a path that is usable by the current Python host.

    Codex often launches Windows Python from a WSL-shaped shell context. In that
    case a literal `/mnt/g/...` default becomes `\\mnt\\g\\...` on Windows and the
    parity check falsely reports the PC-Control auditor as missing. Keep WSL
    paths for POSIX hosts, but translate them at the Windows Python boundary.
    """

    text = str(value)
    match = WSL_MOUNT_RE.match(text)
    if os.name == "nt" and match:
        drive, rest = match.groups()
        return Path(f"{drive.upper()}:/{rest}")
    return Path(text)


def default_pc_control_root() -> Path:
    configured = os.environ.get("STARFRAME_PC_CONTROL_ROOT")
    if configured:
        return host_path(configured)
    repo_name = "-".join(("Starframe", "PC", "Control"))
    return host_path(f"/mnt/g/GitHub/{repo_name}")


DEFAULT_PC_CONTROL_ROOT = default_pc_control_root()


def wsl_path(value: str | os.PathLike[str]) -> str:
    """Translate a Windows drive path to its WSL mount path when needed."""

    text = str(value).replace("\\", "/")
    if text.startswith("/mnt/"):
        return text
    match = WINDOWS_DRIVE_RE.match(text)
    if match:
        drive, rest = match.groups()
        return f"/mnt/{drive.lower()}/{rest}"
    return text


def _load_pc_control_auditor(pc_control_root: Path):
    script = pc_control_root / "scripts" / "audit_codex_tooling_wsl_compatibility.py"
    if not script.is_file():
        raise FileNotFoundError(f"missing PC-Control WSL compatibility auditor: {script}")
    spec = importlib.util.spec_from_file_location("pc_control_wsl_auditor", script)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load auditor module: {script}")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(pc_control_root))
    try:
        spec.loader.exec_module(module)
    finally:
        try:
            sys.path.remove(str(pc_control_root))
        except ValueError:
            pass
    return module


def build_summary_from_payload(payload: dict[str, Any], *, source: str) -> dict[str, Any]:
    skills = payload.get("skills", {})
    plugins = payload.get("plugins", {})
    repo_tools = payload.get("repo_tools", {})
    all_skill_parity = skills.get("all_skill_parity", {})
    return {
        "ok": bool(payload.get("ok")),
        "source": source,
        "generated_at": payload.get("generated_at"),
        "skills_ok": bool(skills.get("ok")),
        "all_skill_parity_ok": bool(all_skill_parity.get("ok")),
        "all_skill_content_diff_count": int(all_skill_parity.get("content_diff_count") or 0),
        "all_skill_missing_in_wsl_count": len(all_skill_parity.get("missing_in_wsl", [])),
        "all_skill_missing_in_windows_count": len(all_skill_parity.get("missing_in_windows", [])),
        "plugins_ok": bool(plugins.get("ok")),
        "repo_tools_ok": bool(repo_tools.get("ok")),
        "required_skill_count": len(skills.get("required", [])),
        "required_plugin_count": len(plugins.get("required", [])),
        "warning_count": len(payload.get("warnings", [])),
        "failed_skills": [
            row.get("name")
            for row in skills.get("required", [])
            if not row.get("ok")
        ],
        "failed_plugins": [
            row.get("name")
            for row in plugins.get("required", [])
            if not row.get("ok")
        ],
    }


def _run_wsl_auditor(pc_control_root: Path) -> dict[str, Any]:
    script = f"{wsl_path(pc_control_root)}/scripts/audit_codex_tooling_wsl_compatibility.py"
    nonce = f"{os.getpid()}_{uuid.uuid4().hex}"
    json_out = f"/tmp/starframe_codex_wsl_tooling_audit_{nonce}.json"
    md_out = f"/tmp/starframe_codex_wsl_tooling_audit_{nonce}.md"

    try:
        audit = subprocess.run(
            ["wsl.exe", "python3", script, "--json-out", json_out, "--md-out", md_out],
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )
        cat = subprocess.run(
            ["wsl.exe", "cat", json_out],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if cat.returncode != 0 or not cat.stdout.strip():
            detail = (audit.stderr or audit.stdout or cat.stderr or "").strip()
            raise RuntimeError(f"WSL auditor did not produce JSON output: {detail}")
        payload = json.loads(cat.stdout)
    finally:
        subprocess.run(
            ["wsl.exe", "rm", "-f", json_out, md_out],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    summary = build_summary_from_payload(payload, source=script)
    summary["probe_host"] = "wsl.exe"
    summary["auditor_exit_code"] = audit.returncode
    return summary


def build_parity_summary(pc_control_root: Path = DEFAULT_PC_CONTROL_ROOT, *, use_wsl_probe: bool | None = None) -> dict[str, Any]:
    if use_wsl_probe is None:
        use_wsl_probe = os.name == "nt"
    if use_wsl_probe:
        return _run_wsl_auditor(pc_control_root)
    auditor = _load_pc_control_auditor(pc_control_root)
    payload = auditor.build_tooling_audit(repo_root=pc_control_root)
    return build_summary_from_payload(
        payload,
        source=str(pc_control_root / "scripts" / "audit_codex_tooling_wsl_compatibility.py"),
    )


def build_failure_summary(pc_control_root: Path, exc: Exception) -> dict[str, Any]:
    return {
        "ok": False,
        "source": str(pc_control_root / "scripts" / "audit_codex_tooling_wsl_compatibility.py"),
        "error": str(exc),
        "error_type": type(exc).__name__,
        "skills_ok": False,
        "all_skill_parity_ok": False,
        "all_skill_content_diff_count": 0,
        "all_skill_missing_in_wsl_count": 0,
        "all_skill_missing_in_windows_count": 0,
        "plugins_ok": False,
        "repo_tools_ok": False,
        "required_skill_count": 0,
        "required_plugin_count": 0,
        "warning_count": 0,
        "failed_skills": [],
        "failed_plugins": [],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarize Windows/WSL stack parity from the PC-Control auditor.")
    parser.add_argument(
        "--pc-control-root",
        type=host_path,
        default=DEFAULT_PC_CONTROL_ROOT,
        help="Path to the private control repo that owns the full WSL compatibility auditor.",
    )
    parser.add_argument(
        "--host-audit",
        action="store_true",
        help="Run the auditor in the current Python host instead of the Windows-to-WSL probe path.",
    )
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        summary = build_parity_summary(args.pc_control_root, use_wsl_probe=False if args.host_audit else None)
    except Exception as exc:
        summary = build_failure_summary(args.pc_control_root, exc)
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(
            "wsl_stack_parity: "
            f"ok={str(summary['ok']).lower()} "
            f"skills={str(summary['skills_ok']).lower()} "
            f"plugins={str(summary['plugins_ok']).lower()} "
            f"repo_tools={str(summary['repo_tools_ok']).lower()} "
            f"all_skill_parity={str(summary['all_skill_parity_ok']).lower()}"
        )
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
