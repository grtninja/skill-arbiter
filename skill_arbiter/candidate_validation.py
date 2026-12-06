from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA = "starframe.repo_skill_candidate_validation.v1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def candidate_skill_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        raise FileNotFoundError(f"candidate root is missing: {root}")
    return sorted(
        (path for path in root.iterdir() if path.is_dir() and (path / "SKILL.md").is_file()),
        key=lambda path: path.name.casefold(),
    )


def validate_candidate_root(
    *,
    candidate_root: Path,
    validator: Path,
    timeout_seconds: float = 30.0,
    python_executable: str | None = None,
) -> dict[str, Any]:
    candidate_root = candidate_root.resolve()
    validator = validator.resolve()
    if not validator.is_file():
        raise FileNotFoundError(f"validator is missing: {validator}")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be greater than zero")

    executable = python_executable or sys.executable
    env = dict(os.environ)
    # The bundled creator validator currently calls Path.read_text() without an
    # explicit encoding. Force UTF-8 so valid skill prose is not rejected by a
    # Windows ACP such as cp1252.
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    rows: list[dict[str, Any]] = []
    for skill_dir in candidate_skill_dirs(candidate_root):
        try:
            completed = subprocess.run(
                [executable, str(validator), str(skill_dir)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_seconds,
                check=False,
                env=env,
            )
            output = (completed.stdout + completed.stderr).strip()
            rows.append(
                {
                    "skill": skill_dir.name,
                    "path": str(skill_dir),
                    "passed": completed.returncode == 0,
                    "returncode": completed.returncode,
                    "timed_out": False,
                    "output": output,
                }
            )
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            rows.append(
                {
                    "skill": skill_dir.name,
                    "path": str(skill_dir),
                    "passed": False,
                    "returncode": None,
                    "timed_out": True,
                    "output": (stdout + stderr).strip(),
                }
            )

    failed = sum(not row["passed"] for row in rows)
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "candidate_root": str(candidate_root),
        "validator": str(validator),
        "validator_sha256": _sha256(validator),
        "python_executable": executable,
        "environment": {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
        "summary": {
            "skills": len(rows),
            "passed": len(rows) - failed,
            "failed": failed,
            "timed_out": sum(bool(row["timed_out"]) for row in rows),
        },
        "passed": failed == 0,
        "rows": rows,
    }
