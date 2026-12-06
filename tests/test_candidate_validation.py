from __future__ import annotations

import sys
from pathlib import Path

import pytest

from skill_arbiter.candidate_validation import validate_candidate_root


def _write_validator(path: Path) -> None:
    path.write_text(
        """from pathlib import Path
import os
import sys

text = (Path(sys.argv[1]) / 'SKILL.md').read_text()
if os.environ.get('PYTHONUTF8') != '1':
    raise SystemExit(3)
raise SystemExit(0 if 'FAIL_ME' not in text else 2)
""",
        encoding="utf-8",
    )


def _write_skill(root: Path, name: str, body: str) -> None:
    skill = root / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(body, encoding="utf-8")


def test_candidate_validation_forces_utf8_and_records_failures(tmp_path: Path) -> None:
    candidate_root = tmp_path / "skills"
    candidate_root.mkdir()
    _write_skill(candidate_root, "alpha", "---\nname: alpha\ndescription: UTF-8 ✓\n---\n")
    _write_skill(candidate_root, "beta", "---\nname: beta\ndescription: FAIL_ME\n---\n")
    validator = tmp_path / "validator.py"
    _write_validator(validator)

    payload = validate_candidate_root(
        candidate_root=candidate_root,
        validator=validator,
        python_executable=sys.executable,
    )

    assert payload["summary"] == {"skills": 2, "passed": 1, "failed": 1, "timed_out": 0}
    assert payload["passed"] is False
    assert payload["environment"]["PYTHONUTF8"] == "1"
    assert [row["skill"] for row in payload["rows"]] == ["alpha", "beta"]


def test_candidate_validation_requires_existing_inputs(tmp_path: Path) -> None:
    validator = tmp_path / "validator.py"
    _write_validator(validator)
    with pytest.raises(FileNotFoundError):
        validate_candidate_root(candidate_root=tmp_path / "missing", validator=validator)
