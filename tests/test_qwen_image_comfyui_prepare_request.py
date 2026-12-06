from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from pathlib import PurePosixPath

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skill-candidates" / "qwen-image-comfyui" / "scripts" / "prepare_staged_penny_qwen_request.ps1"


def _powershell() -> str:
    shell = shutil.which("pwsh") or shutil.which("powershell.exe")
    if not shell:
        pytest.skip("PowerShell is required for the qwen-image-comfyui packet script")
    return shell


def _powershell_path(path: Path, shell: str) -> str:
    """Translate WSL paths when the available shell is Windows PowerShell."""
    text = str(path)
    shell_name = Path(shell).name.lower()
    if shell_name in {"powershell.exe", "pwsh.exe"} and text.startswith("/"):
        converted = subprocess.run(
            ["wslpath", "-w", text],
            check=False,
            capture_output=True,
            text=True,
        )
        if converted.returncode == 0 and converted.stdout.strip():
            return converted.stdout.strip()
    if shell_name in {"powershell.exe", "pwsh.exe"} and text.startswith("/mnt/"):
        parts = text.split("/", 4)
        if len(parts) >= 4 and len(parts[2]) == 1:
            drive = parts[2].upper()
            suffix = "/".join(parts[3:])
            windows_suffix = suffix.replace("/", "\\")
            return f"{drive}:\\{windows_suffix}"
    return text


def _run_prepare(latest: Path, out: Path) -> dict[str, object]:
    shell = _powershell()
    subprocess.run(
        [
            shell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            _powershell_path(SCRIPT, shell),
            "-LatestPacket",
            _powershell_path(latest, shell),
            "-JsonOut",
            _powershell_path(out, shell),
        ],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    return json.loads(out.read_text(encoding="utf-8-sig"))


def test_powershell_path_uses_wslpath_for_tmp_when_windows_shell(monkeypatch) -> None:
    posix_path = PurePosixPath("/tmp/starframe/packet.json")

    def fake_run(*args, **kwargs):  # noqa: ANN001, ANN002, ANN003
        assert args[0] == ["wslpath", "-w", str(posix_path)]
        assert kwargs["check"] is False
        assert kwargs["capture_output"] is True
        assert kwargs["text"] is True
        return subprocess.CompletedProcess(
            args[0],
            0,
            stdout="\\\\wsl.localhost\\Ubuntu\\tmp\\starframe\\packet.json\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert _powershell_path(posix_path, "powershell.exe") == (
        "\\\\wsl.localhost\\Ubuntu\\tmp\\starframe\\packet.json"
    )


def test_prepare_staged_qwen_request_uses_reference_payload_files(tmp_path: Path) -> None:
    shell = _powershell()
    request_folder = tmp_path / "request"
    request_folder.mkdir()
    face = request_folder / "face.png"
    outfit = request_folder / "outfit.png"
    face.write_bytes(b"face")
    outfit.write_bytes(b"outfit")
    face_refs = request_folder / "face_refs.json"
    references = request_folder / "references.json"
    face_refs.write_text(
        json.dumps(
            [
                {
                    "role": "penny_face_reference",
                    "path": _powershell_path(face, shell),
                }
            ]
        ),
        encoding="utf-8",
    )
    references.write_text(
        json.dumps(
            [
                {
                    "role": "outfit_reference",
                    "path": _powershell_path(outfit, shell),
                }
            ]
        ),
        encoding="utf-8",
    )
    latest = request_folder / "latest.json"
    latest.write_text(
        json.dumps(
            {
                "request_folder": _powershell_path(request_folder, shell),
                "target_folder": _powershell_path(request_folder, shell),
                "references_path": _powershell_path(references, shell),
                "pinned_face_references_path": _powershell_path(face_refs, shell),
                "prompt": "Penny test prompt",
                "negative_prompt": "bad hands",
                "aspect_ratio": "9:16",
                "candidate_count": 1,
                "engine": "codex_native_image_gen",
            }
        ),
        encoding="utf-8",
    )

    packet = _run_prepare(latest, request_folder / "packet.json")

    assert packet["ok"] is True
    assert packet["status"] == "ready_after_model_download"
    assert {row["authority"] for row in packet["references"]} == {
        "identity_anchor",
        "outfit_or_style_only",
    }
    assert {row["path"] for row in packet["references"]} == {
        _powershell_path(face, shell),
        _powershell_path(outfit, shell),
    }


def test_prepare_staged_qwen_request_fails_closed_without_references(tmp_path: Path) -> None:
    shell = _powershell()
    request_folder = tmp_path / "request"
    request_folder.mkdir()
    latest = request_folder / "latest.json"
    latest.write_text(
        json.dumps(
            {
                "request_folder": _powershell_path(request_folder, shell),
                "target_folder": _powershell_path(request_folder, shell),
                "prompt": "Penny test prompt",
                "negative_prompt": "bad hands",
                "aspect_ratio": "9:16",
                "candidate_count": 1,
                "engine": "codex_native_image_gen",
            }
        ),
        encoding="utf-8",
    )

    packet = _run_prepare(latest, request_folder / "packet.json")

    assert packet["ok"] is False
    assert packet["status"] == "blocked_no_reference_files"
    assert packet["references"] == []


def test_prepare_staged_qwen_request_normalizes_json_string_reference_rows(tmp_path: Path) -> None:
    shell = _powershell()
    request_folder = tmp_path / "request"
    request_folder.mkdir()
    face = request_folder / "face.png"
    outfit = request_folder / "outfit.png"
    face.write_bytes(b"face")
    outfit.write_bytes(b"outfit")
    face_refs = request_folder / "face_refs.json"
    references = request_folder / "references.json"
    face_refs.write_text(json.dumps([_powershell_path(face, shell)]), encoding="utf-8")
    references.write_text(json.dumps([_powershell_path(outfit, shell)]), encoding="utf-8")
    latest = request_folder / "latest.json"
    latest.write_text(
        json.dumps(
            {
                "request_folder": _powershell_path(request_folder, shell),
                "references_path": _powershell_path(references, shell),
                "pinned_face_references_path": _powershell_path(face_refs, shell),
                "prompt": "Penny test prompt",
            }
        ),
        encoding="utf-8",
    )

    packet = _run_prepare(latest, request_folder / "packet.json")

    assert packet["ok"] is True
    assert packet["status"] == "ready_after_model_download"
    assert {(row["path"], row["authority"]) for row in packet["references"]} == {
        (_powershell_path(face, shell), "identity_anchor"),
        (_powershell_path(outfit, shell), "outfit_or_style_only"),
    }


def test_prepare_staged_qwen_request_preserves_inline_legacy_references(tmp_path: Path) -> None:
    shell = _powershell()
    request_folder = tmp_path / "request"
    request_folder.mkdir()
    face = request_folder / "face.png"
    outfit = request_folder / "outfit.png"
    face.write_bytes(b"face")
    outfit.write_bytes(b"outfit")
    latest = request_folder / "latest.json"
    latest.write_text(
        json.dumps(
            {
                "request_folder": _powershell_path(request_folder, shell),
                "pinned_face_references": [_powershell_path(face, shell)],
                "references": [
                    {
                        "role": "outfit_reference",
                        "path": _powershell_path(outfit, shell),
                    }
                ],
                "prompt": "Penny test prompt",
            }
        ),
        encoding="utf-8",
    )

    packet = _run_prepare(latest, request_folder / "packet.json")

    assert packet["ok"] is True
    assert packet["status"] == "ready_after_model_download"
    assert {(row["path"], row["authority"]) for row in packet["references"]} == {
        (_powershell_path(face, shell), "identity_anchor"),
        (_powershell_path(outfit, shell), "outfit_or_style_only"),
    }


def test_prepare_staged_qwen_request_does_not_treat_unemitted_raw_rows_as_ready(tmp_path: Path) -> None:
    shell = _powershell()
    request_folder = tmp_path / "request"
    request_folder.mkdir()
    references = request_folder / "references.json"
    references.write_text(json.dumps([{"unexpected": "not-a-path"}]), encoding="utf-8")
    latest = request_folder / "latest.json"
    latest.write_text(
        json.dumps(
            {
                "request_folder": _powershell_path(request_folder, shell),
                "references_path": _powershell_path(references, shell),
                "prompt": "Penny test prompt",
            }
        ),
        encoding="utf-8",
    )

    packet = _run_prepare(latest, request_folder / "packet.json")

    assert packet["ok"] is False
    assert packet["status"] == "blocked_no_reference_files"
    assert packet["references"] == []


def test_qwen_windows_scripts_use_powershell_userprofile_expansion():
    script_paths = [
        Path("skill-candidates/qwen-image-comfyui/scripts/repair_comfy_model_paths_windows.ps1"),
        Path("skill-candidates/qwen-image-comfyui/scripts/prepare_qwen_edit_inputs.ps1"),
        Path("skill-candidates/qwen-image-comfyui/scripts/queue_qwen_edit_windows.ps1"),
    ]

    for script_path in script_paths:
        text = script_path.read_text(encoding="utf-8")
        assert "%USERPROFILE%" not in text
        assert "$env:USERPROFILE" in text
