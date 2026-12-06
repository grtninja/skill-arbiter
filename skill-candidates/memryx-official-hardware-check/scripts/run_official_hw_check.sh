#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PS_SRC="$SCRIPT_DIR/official_hw_check.ps1"

if [[ ! -f "$PS_SRC" ]]; then
  echo "missing script: $PS_SRC" >&2
  exit 1
fi

WIN_USER="${WIN_USER:-$(cmd.exe /c echo %USERNAME% | tr -d '\r')}"
WIN_TEMP_DIR="/mnt/c/Users/${WIN_USER}/AppData/Local/Temp"
WIN_TEMP_PS_UNIX="$WIN_TEMP_DIR/official_hw_check_skill.ps1"
WIN_TEMP_PS_WIN="C:\\Users\\${WIN_USER}\\AppData\\Local\\Temp\\official_hw_check_skill.ps1"

mkdir -p "$WIN_TEMP_DIR"
cp "$PS_SRC" "$WIN_TEMP_PS_UNIX"

pwsh.exe -NoProfile -ExecutionPolicy Bypass -File "$WIN_TEMP_PS_WIN" "$@"
