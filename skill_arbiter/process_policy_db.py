from __future__ import annotations

import os
import re
import sqlite3
import subprocess
import time
from pathlib import Path
from shutil import which
from typing import Any, Iterable

from .paths import ensure_state_dirs, windows_no_window_subprocess_kwargs


SCHEMA_VERSION = 1
DEFAULT_PROCESS_LIMITS = {
    "rg": {
        "max_instances": 1,
        "max_age_seconds": 45,
        "action": "kill_excess",
        "reason": "allow one bounded ripgrep instance; kill agent-spawned churn above the limit",
    },
    "rg.exe": {
        "max_instances": 1,
        "max_age_seconds": 45,
        "action": "kill_excess",
        "reason": "allow one bounded ripgrep instance; kill agent-spawned churn above the limit",
    },
}


class ProcessPolicyError(RuntimeError):
    """Raised when a command violates the local process policy database."""


class ClosingConnection(sqlite3.Connection):
    """sqlite connection whose context-manager exit also closes the handle.

    The standard ``sqlite3.Connection`` context manager commits or rolls back,
    but intentionally leaves the file handle open. That is fine on Linux but it
    leaves temporary policy databases locked on Windows until GC runs, which
    makes repo-local tests flaky and blocks self-hosted Windows validation.
    """

    def __exit__(self, exc_type, exc_value, traceback) -> bool:
        try:
            return bool(super().__exit__(exc_type, exc_value, traceback))
        finally:
            self.close()


_EXECUTABLE_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._ -]*$")
_POWERSHELL_WILDCARD_CHARS = frozenset("*?[]")


def process_policy_db_path() -> Path:
    return ensure_state_dirs() / "process-policy.sqlite3"


def _now_ms() -> int:
    return int(time.time() * 1000)


def _normalize_executable(value: str | os.PathLike[str]) -> str:
    raw = str(value or "").strip().strip('"').strip("'")
    if not raw:
        return ""
    return Path(raw).name.lower()


def _validate_executable_name(executable: str) -> None:
    if any(char in executable for char in _POWERSHELL_WILDCARD_CHARS):
        raise ValueError("executable must not contain wildcard characters")
    if not _EXECUTABLE_NAME_PATTERN.fullmatch(executable):
        raise ValueError("executable must be a plain filename")


def _is_windows() -> bool:
    return os.name == "nt"


def connect(path: Path | None = None) -> sqlite3.Connection:
    db_path = path or process_policy_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, factory=ClosingConnection)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def _table_sql(connection: sqlite3.Connection, table: str) -> str:
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return str(row["sql"] if row is not None else "")


def _migrate_legacy_policy_table(connection: sqlite3.Connection) -> str:
    sql = _table_sql(connection, "executable_policy")
    if not sql:
        return ""
    if "kill_excess" in sql and "max_instances" in sql and "max_age_seconds" in sql:
        return ""
    legacy_name = f"executable_policy_legacy_{_now_ms()}"
    rename_sql = f"ALTER TABLE executable_policy RENAME TO {legacy_name}"
    connection.execute(rename_sql)
    connection.execute(
        """
        INSERT INTO process_policy_audit(event_type, executable, command, pid, reason, created_at_ms)
        VALUES('schema_migrated', 'executable_policy', ?, NULL, 'upgraded process policy table for bounded instance limits', ?)
        """,
        (legacy_name, _now_ms()),
    )
    return legacy_name


def _table_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {str(row["name"]) for row in connection.execute(f"PRAGMA table_info({table})").fetchall()}


def _copy_legacy_policy_rows(connection: sqlite3.Connection, legacy_name: str) -> None:
    if not legacy_name:
        return
    columns = _table_columns(connection, legacy_name)
    if "executable" not in columns:
        return
    select_columns = [
        "executable",
        "action" if "action" in columns else "NULL AS action",
        "enabled" if "enabled" in columns else "1 AS enabled",
        "reason" if "reason" in columns else "'' AS reason",
        "source" if "source" in columns else "'legacy' AS source",
        "created_at_ms" if "created_at_ms" in columns else "0 AS created_at_ms",
        "updated_at_ms" if "updated_at_ms" in columns else "0 AS updated_at_ms",
    ]
    now = _now_ms()
    for row in connection.execute(f"SELECT {', '.join(select_columns)} FROM {legacy_name}").fetchall():
        action = str(row["action"] or "deny_and_kill")
        if action == "deny":
            action = "deny_and_kill"
        if action not in {"allow", "deny_and_kill"}:
            action = "deny_and_kill"
        connection.execute(
            """
            INSERT OR IGNORE INTO executable_policy(
              executable, action, enabled, max_instances, max_age_seconds, reason, source, created_at_ms, updated_at_ms
            )
            VALUES(?, ?, ?, 0, 0, ?, ?, ?, ?)
            """,
            (
                _normalize_executable(str(row["executable"])),
                action,
                int(row["enabled"] if row["enabled"] is not None else 1),
                str(row["reason"] or ""),
                str(row["source"] or "legacy"),
                int(row["created_at_ms"] or now),
                int(row["updated_at_ms"] or now),
            ),
        )


def initialize(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS process_policy_audit (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          event_type TEXT NOT NULL,
          executable TEXT NOT NULL,
          command TEXT NOT NULL DEFAULT '',
          pid INTEGER,
          reason TEXT NOT NULL DEFAULT '',
          created_at_ms INTEGER NOT NULL
        )
        """
    )
    legacy_name = _migrate_legacy_policy_table(connection)
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
          key TEXT PRIMARY KEY,
          value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS executable_policy (
          executable TEXT PRIMARY KEY,
          action TEXT NOT NULL CHECK (action IN ('allow', 'deny', 'deny_and_kill', 'kill_excess')),
          enabled INTEGER NOT NULL DEFAULT 1,
          max_instances INTEGER NOT NULL DEFAULT 1,
          max_age_seconds INTEGER NOT NULL DEFAULT 45,
          reason TEXT NOT NULL DEFAULT '',
          source TEXT NOT NULL DEFAULT 'local',
          created_at_ms INTEGER NOT NULL,
          updated_at_ms INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS process_policy_audit (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          event_type TEXT NOT NULL,
          executable TEXT NOT NULL,
          command TEXT NOT NULL DEFAULT '',
          pid INTEGER,
          reason TEXT NOT NULL DEFAULT '',
          created_at_ms INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_process_policy_audit_created
          ON process_policy_audit(created_at_ms);
        """
    )
    _copy_legacy_policy_rows(connection, legacy_name)
    schema_version = str(SCHEMA_VERSION)
    current_schema = connection.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    if current_schema is None:
        connection.execute("INSERT INTO meta(key, value) VALUES('schema_version', ?)", (schema_version,))
    elif current_schema[0] != schema_version:
        connection.execute("UPDATE meta SET value = ? WHERE key = 'schema_version'", (schema_version,))
    now = _now_ms()
    for executable, policy in DEFAULT_PROCESS_LIMITS.items():
        connection.execute(
            """
            INSERT INTO executable_policy(
              executable, action, enabled, max_instances, max_age_seconds, reason, source, created_at_ms, updated_at_ms
            )
            VALUES(?, ?, 1, ?, ?, ?, 'default', ?, ?)
            ON CONFLICT(executable) DO NOTHING
            """,
            (
                _normalize_executable(executable),
                str(policy["action"]),
                int(policy["max_instances"]),
                int(policy["max_age_seconds"]),
                str(policy["reason"]),
                now,
                now,
            ),
        )
    connection.commit()


def ensure_initialized(path: Path | None = None) -> Path:
    db_path = path or process_policy_db_path()
    with connect(db_path) as connection:
        initialize(connection)
    return db_path


def set_executable_limit(
    executable: str,
    *,
    action: str = "kill_excess",
    max_instances: int = 1,
    max_age_seconds: int = 45,
    reason: str = "",
    source: str = "operator",
    path: Path | None = None,
) -> dict[str, Any]:
    normalized = _normalize_executable(executable)
    if not normalized:
        raise ValueError("executable is required")
    _validate_executable_name(normalized)
    if action not in {"allow", "deny", "deny_and_kill", "kill_excess"}:
        raise ValueError("unsupported process policy action")
    if max_instances < 0:
        raise ValueError("max_instances must be >= 0")
    if max_age_seconds < 0:
        raise ValueError("max_age_seconds must be >= 0")
    now = _now_ms()
    with connect(path) as connection:
        initialize(connection)
        connection.execute(
            """
            INSERT INTO executable_policy(
              executable, action, enabled, max_instances, max_age_seconds, reason, source, created_at_ms, updated_at_ms
            )
            VALUES(?, ?, 1, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(executable) DO UPDATE SET
              action=excluded.action,
              enabled=1,
              max_instances=excluded.max_instances,
              max_age_seconds=excluded.max_age_seconds,
              reason=excluded.reason,
              source=excluded.source,
              updated_at_ms=excluded.updated_at_ms
            """,
            (normalized, action, max_instances, max_age_seconds, reason, source, now, now),
        )
        _record_audit(
            connection,
            event_type="policy_updated",
            executable=normalized,
            command="",
            pid=None,
            reason=reason,
        )
        connection.commit()
    return {
        "executable": normalized,
        "action": action,
        "enabled": True,
        "max_instances": max_instances,
        "max_age_seconds": max_age_seconds,
        "reason": reason,
        "source": source,
    }


def deny_executable(
    executable: str,
    *,
    action: str = "deny_and_kill",
    reason: str = "",
    source: str = "operator",
    path: Path | None = None,
) -> dict[str, Any]:
    return set_executable_limit(
        executable,
        action=action,
        max_instances=0,
        max_age_seconds=0,
        reason=reason,
        source=source,
        path=path,
    )


def process_policy_for(executable: str, *, path: Path | None = None) -> dict[str, Any] | None:
    normalized = _normalize_executable(executable)
    if not normalized:
        return None
    stem = _process_stem(normalized)
    policies = executable_policies(path=path)
    stem_matches = [row for row in policies if _process_stem(str(row.get("executable") or "")) == stem]
    if stem_matches:
        return sorted(stem_matches, key=_policy_priority, reverse=True)[0]
    return None


def denied_policy_for(executable: str, *, path: Path | None = None) -> dict[str, Any] | None:
    policy = process_policy_for(executable, path=path)
    if policy is None or policy.get("action") not in {"deny", "deny_and_kill"}:
        return None
    return policy


def executable_policies(*, path: Path | None = None) -> list[dict[str, Any]]:
    with connect(path) as connection:
        initialize(connection)
        sql = """
            SELECT executable, action, enabled, max_instances, max_age_seconds, reason, source, created_at_ms, updated_at_ms
            FROM executable_policy
            WHERE enabled = 1
            ORDER BY executable
        """
        return [dict(row) for row in connection.execute(sql).fetchall()]


def denied_policies(*, kill_only: bool = False, path: Path | None = None) -> list[dict[str, Any]]:
    rows = [row for row in executable_policies(path=path) if row.get("action") in {"deny", "deny_and_kill"}]
    if kill_only:
        rows = [row for row in rows if row.get("action") == "deny_and_kill"]
    return rows


def _record_audit(
    connection: sqlite3.Connection,
    *,
    event_type: str,
    executable: str,
    command: str,
    pid: int | None,
    reason: str,
) -> None:
    connection.execute(
        """
        INSERT INTO process_policy_audit(event_type, executable, command, pid, reason, created_at_ms)
        VALUES(?, ?, ?, ?, ?, ?)
        """,
        (event_type, executable, command, pid, reason, _now_ms()),
    )


def enforce_subprocess_policy(cmd: Iterable[str | os.PathLike[str]], *, path: Path | None = None) -> None:
    parts = [str(part) for part in cmd]
    executable = _normalize_executable(parts[0] if parts else "")
    policy = denied_policy_for(executable, path=path)
    if policy is None:
        return
    command = " ".join(parts)
    with connect(path) as connection:
        initialize(connection)
        _record_audit(
            connection,
            event_type="subprocess_blocked",
            executable=executable,
            command=command,
            pid=None,
            reason=str(policy.get("reason") or ""),
        )
        connection.commit()
    raise ProcessPolicyError(f"blocked executable by Skill Arbiter process policy DB: {executable}")


def _powershell_process_rows(executable: str) -> list[dict[str, Any]]:
    if not _is_windows():
        return []
    # Windows process queries collapse aliases like rg and rg.exe to one process
    # name. Enforcement uses effective_process_policies() so only one policy
    # applies per process stem.
    process_name = _process_query_name(executable)
    try:
        completed = subprocess.run(
            [
                which("powershell.exe") or "powershell.exe",
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-Command",
                (
                    f"$now=Get-Date; Get-Process -Name {_powershell_single_quote(process_name)} -ErrorAction SilentlyContinue | "
                    "Select-Object Id,ProcessName,Path,StartTime,@{Name='AgeSeconds';Expression={[int](($now - $_.StartTime).TotalSeconds)}} | "
                    "ConvertTo-Json -Depth 4"
                ),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
            **windows_no_window_subprocess_kwargs(),
        )
    except (OSError, subprocess.SubprocessError):
        return []
    raw = completed.stdout.strip()
    if not raw:
        return []
    try:
        payload = __import__("json").loads(raw)
    except Exception:
        return []
    if isinstance(payload, dict):
        return [payload]
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    return []


def _powershell_process_count(executable: str) -> int:
    return len(_powershell_process_rows(executable))


def count_denied_processes(*, path: Path | None = None) -> dict[str, int]:
    return {
        row["executable"]: _powershell_process_count(str(row["executable"]))
        for row in effective_process_policies(path=path)
        if str(row.get("action") or "") in {"deny", "deny_and_kill"}
    }


def _process_stem(executable: str) -> str:
    return Path(executable).stem.lower()


def _process_query_name(executable: str) -> str:
    return _process_stem(executable)


def _powershell_single_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _policy_priority(policy: dict[str, Any]) -> tuple[int, int, int]:
    source_priority = 0 if str(policy.get("source") or "") == "default" else 1
    suffix_priority = 1 if str(policy.get("executable") or "").endswith(".exe") else 0
    updated = int(policy.get("updated_at_ms") or 0)
    return (source_priority, suffix_priority, updated)


def effective_process_policies(*, path: Path | None = None) -> list[dict[str, Any]]:
    by_stem: dict[str, dict[str, Any]] = {}
    for policy in executable_policies(path=path):
        stem = _process_stem(str(policy.get("executable") or ""))
        if not stem:
            continue
        existing = by_stem.get(stem)
        if existing is None or _policy_priority(policy) >= _policy_priority(existing):
            by_stem[stem] = policy
    return [by_stem[key] for key in sorted(by_stem)]


def _process_age_seconds(row: dict[str, Any]) -> int:
    return int(row.get("AgeSeconds") or 0)


def _kill_excess_rows(rows: list[dict[str, Any]], *, max_instances: int, max_age_seconds: int) -> list[dict[str, Any]]:
    if max_instances <= 0:
        return rows

    over_age_rows: list[dict[str, Any]] = []
    eligible_rows: list[dict[str, Any]] = []
    for row in rows:
        if max_age_seconds > 0 and _process_age_seconds(row) > max_age_seconds:
            over_age_rows.append(row)
        else:
            eligible_rows.append(row)

    keep_rows = sorted(eligible_rows, key=_process_age_seconds)[:max_instances]
    keep_pids = {int(row.get("Id") or 0) for row in keep_rows}
    excess_rows = [row for row in eligible_rows if int(row.get("Id") or 0) not in keep_pids]

    by_pid: dict[int, dict[str, Any]] = {}
    for row in over_age_rows + excess_rows:
        try:
            pid = int(row.get("Id") or 0)
        except Exception:
            continue
        if pid > 0:
            by_pid[pid] = row
    return list(by_pid.values())


def _stop_windows_processes(pid_list: str) -> str:
    try:
        subprocess.run(
            [
                which("powershell.exe") or "powershell.exe",
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-Command",
                f"$ErrorActionPreference='SilentlyContinue'; '{pid_list}' -split ',' | ForEach-Object {{ Stop-Process -Id ([int]$_) -Force }}",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
            **windows_no_window_subprocess_kwargs(),
        )
        return ""
    except (OSError, subprocess.SubprocessError, subprocess.TimeoutExpired) as exc:
        return str(exc)


def enforce_denied_processes(*, dry_run: bool = False, path: Path | None = None) -> dict[str, Any]:
    actions: list[dict[str, Any]] = []
    remaining: dict[str, int] = {}
    if not _is_windows():
        return {"available": False, "dry_run": dry_run, "actions": actions, "remaining": remaining}

    with connect(path) as connection:
        initialize(connection)
        for policy in effective_process_policies(path=path):
            executable = str(policy["executable"])
            action = str(policy["action"])
            rows = _powershell_process_rows(executable)
            max_instances = int(policy.get("max_instances") or 0)
            max_age_seconds = int(policy.get("max_age_seconds") or 0)
            kill_rows: list[dict[str, Any]] = []
            if action == "deny_and_kill":
                kill_rows = rows
            elif action == "kill_excess":
                kill_rows = _kill_excess_rows(rows, max_instances=max_instances, max_age_seconds=max_age_seconds)
            kill_error = ""
            if kill_rows and not dry_run:
                pid_list = ",".join(str(int(row.get("Id") or 0)) for row in kill_rows if int(row.get("Id") or 0) > 0)
                if pid_list:
                    kill_error = _stop_windows_processes(pid_list)
                _record_audit(
                    connection,
                    event_type="process_limit_enforced",
                    executable=executable,
                    command=(str({"rows": kill_rows, "stop_error": kill_error}) if kill_error else str(kill_rows))[:2000],
                    pid=None,
                    reason=str(policy.get("reason") or ""),
                )
            if kill_rows:
                actions.append(
                    [
                        {
                            "executable": executable,
                            "action": action,
                            "observed_count": len(rows),
                            "kill_count": len(kill_rows),
                            "dry_run": dry_run,
                            "max_instances": max_instances,
                            "max_age_seconds": max_age_seconds,
                            "stop_error": kill_error,
                        }
                    ][0]
                )
            remaining[executable] = _powershell_process_count(executable)
        connection.commit()
    return {"available": True, "dry_run": dry_run, "actions": actions, "remaining": remaining}


def status(*, path: Path | None = None, include_integrity: bool = True) -> dict[str, Any]:
    db_path = ensure_initialized(path)
    policies = executable_policies(path=db_path)
    counts = count_denied_processes(path=db_path)
    with connect(db_path) as connection:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0] if include_integrity else "skipped"
        recent_audit = [
            dict(row)
            for row in connection.execute(
                """
                SELECT event_type, executable, command, pid, reason, created_at_ms
                FROM process_policy_audit
                ORDER BY created_at_ms DESC, id DESC
                LIMIT 20
                """
            ).fetchall()
        ]
    return {
        "database": str(db_path),
        "integrity": integrity,
        "policies": policies,
        "denied_process_counts": counts,
        "recent_audit": recent_audit,
    }
