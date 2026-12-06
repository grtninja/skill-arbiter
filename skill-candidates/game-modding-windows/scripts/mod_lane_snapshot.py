#!/usr/bin/env python3
"""Snapshot a Windows game modding lane without changing game files."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
from datetime import datetime, timezone


def sha256_file(path: pathlib.Path) -> str | None:
    try:
        h = hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def powershell_process_check(names: list[str]) -> list[dict]:
    if not names:
        return []
    quoted = ','.join("'%s'" % n.replace("'", "''") for n in names)
    script = (
        f"Get-Process -Name {quoted} -ErrorAction SilentlyContinue | "
        "Select-Object Id,ProcessName,StartTime,MainWindowTitle | ConvertTo-Json -Depth 4"
    )
    try:
        cp = subprocess.run(
            ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', script],
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
        )
    except Exception as exc:  # pragma: no cover - host dependent
        return [{'error': str(exc)}]
    out = cp.stdout.strip()
    if not out:
        return []
    try:
        parsed = json.loads(out)
        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass
    return [{'raw_stdout': out, 'stderr': cp.stderr.strip(), 'returncode': cp.returncode}]


def list_archives(root: pathlib.Path) -> list[dict]:
    if not root.exists():
        return []
    rows = []
    for p in root.rglob('*'):
        if p.is_file() and p.suffix.lower() in {'.zip', '.7z', '.rar'}:
            try:
                st = p.stat()
            except OSError:
                continue
            rows.append({
                'path': str(p),
                'name': p.name,
                'size': st.st_size,
                'mtime': datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
                'sha256': sha256_file(p) if st.st_size < 50_000_000 else None,
            })
    rows.sort(key=lambda r: r.get('mtime') or '', reverse=True)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--game-name', required=True)
    ap.add_argument('--process-name', action='append', default=[])
    ap.add_argument('--archive-root', action='append', default=[])
    ap.add_argument('--config-file', action='append', default=[])
    ap.add_argument('--json-out', required=True)
    ns = ap.parse_args()

    configs = []
    for item in ns.config_file:
        p = pathlib.Path(item)
        try:
            st = p.stat()
            text = p.read_text(encoding='utf-8-sig', errors='replace') if st.st_size <= 2_000_000 else None
            configs.append({'path': str(p), 'exists': True, 'size': st.st_size, 'sha256': sha256_file(p), 'text': text})
        except OSError as exc:
            configs.append({'path': str(p), 'exists': False, 'error': str(exc)})

    report = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'game_name': ns.game_name,
        'processes': powershell_process_check(ns.process_name),
        'archive_roots': ns.archive_root,
        'archives': [row for root in ns.archive_root for row in list_archives(pathlib.Path(root))],
        'configs': configs,
    }
    out = pathlib.Path(ns.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(str(out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
