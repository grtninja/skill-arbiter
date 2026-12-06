from __future__ import annotations

from pathlib import Path
from unittest import mock

from skill_arbiter import paths


def test_codex_home_prefers_codex_home_env() -> None:
    with mock.patch.dict(paths.os.environ, {"CODEX_HOME": "/tmp/starframe-codex", "USERPROFILE": "/tmp/operator-home"}, clear=False):
        assert paths.codex_home() == Path("/tmp/starframe-codex")


def test_codex_home_falls_back_to_userprofile_dot_codex() -> None:
    with mock.patch.dict(paths.os.environ, {"USERPROFILE": "/tmp/operator-home"}, clear=True):
        assert paths.codex_home() == Path("/tmp/operator-home/.codex")
