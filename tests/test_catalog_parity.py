from __future__ import annotations

import json
from pathlib import Path

from scripts import check_catalog_parity as cli
from skill_arbiter.catalog_parity import (
    check_catalog_parity,
    governance_approved_set,
    load_governance,
)


def test_matching_sets_pass() -> None:
    report = check_catalog_parity(
        catalog_approved=["skill-b", "skill-a", "skill-a"],
        admitted=["skill-a", "skill-b"],
        governance_pass=True,
    )
    assert report["ok"] is True
    assert report["fail_closed"] is False
    assert report["only_in_catalog"] == []
    assert report["only_in_admitted"] == []


def test_catalog_only_skill_fails_closed() -> None:
    report = check_catalog_parity(
        catalog_approved=["skill-a", "skill-stale"],
        admitted=["skill-a"],
        governance_pass=True,
    )
    assert report["ok"] is False
    assert report["fail_closed"] is True
    assert report["only_in_catalog"] == ["skill-stale"]
    assert report["only_in_admitted"] == []


def test_admitted_only_skill_fails_closed() -> None:
    report = check_catalog_parity(
        catalog_approved=["skill-a"],
        admitted=["skill-a", "skill-new"],
        governance_pass=True,
    )
    assert report["ok"] is False
    assert report["only_in_catalog"] == []
    assert report["only_in_admitted"] == ["skill-new"]


def test_empty_side_fails_closed_even_when_both_empty() -> None:
    assert check_catalog_parity(catalog_approved=[], admitted=[])["ok"] is False
    assert check_catalog_parity(catalog_approved=["skill-a"], admitted=[])["ok"] is False
    assert check_catalog_parity(catalog_approved=[], admitted=["skill-a"])["ok"] is False


def test_non_passing_governance_fails_closed() -> None:
    report = check_catalog_parity(
        catalog_approved=["skill-a"],
        admitted=["skill-a"],
        governance_pass=False,
    )
    assert report["ok"] is False
    assert "governance_not_passing" in report["reasons"]


def test_governance_approved_set_unions_whitelist_and_immutable() -> None:
    assert governance_approved_set(
        {"control_state": {"whitelist": ["skill-b"], "immutable": ["skill-a", "skill-a"]}}
    ) == ["skill-a", "skill-b"]
    assert governance_approved_set({}) == []
    assert governance_approved_set({"control_state": "not-a-dict"}) == []


def _write_governance(tmp_path: Path, approved: list[str]) -> Path:
    path = tmp_path / "governance.json"
    path.write_text(
        json.dumps(
            {
                "pass": True,
                "control_state": {"whitelist": approved, "immutable": []},
            }
        ),
        encoding="utf-8",
    )
    return path


def _write_names(tmp_path: Path, name: str, names: list[str]) -> Path:
    path = tmp_path / name
    path.write_text("".join(f"{item}\n" for item in names), encoding="utf-8")
    return path


def test_cli_pass_and_fail_closed(tmp_path: Path, capsys) -> None:
    governance = _write_governance(tmp_path, ["skill-a", "skill-b"])
    whitelist = _write_names(tmp_path, ".whitelist.local", ["skill-a"])
    immutable = _write_names(tmp_path, ".immutable.local", ["skill-b"])
    json_out = tmp_path / "parity.json"
    assert (
        cli.main(
            [
                "--governance",
                str(governance),
                "--whitelist-file",
                str(whitelist),
                "--immutable-file",
                str(immutable),
                "--json-out",
                str(json_out),
            ]
        )
        == 0
    )
    assert json.loads(json_out.read_text(encoding="utf-8"))["ok"] is True
    capsys.readouterr()

    # Mismatch: admitted set gains a skill the governance snapshot lacks.
    immutable.write_text("skill-b\nskill-new\n", encoding="utf-8")
    assert (
        cli.main(
            [
                "--governance",
                str(governance),
                "--whitelist-file",
                str(whitelist),
                "--immutable-file",
                str(immutable),
            ]
        )
        == 1
    )
    out = capsys.readouterr().out
    assert "skill-new" in out
    assert '"only_in_admitted": [\n    "skill-new"\n  ]' in out


def test_cli_missing_admitted_source_is_unreadable_evidence(tmp_path: Path) -> None:
    governance = _write_governance(tmp_path, ["skill-a"])
    assert cli.main(["--governance", str(governance)]) == 2


def test_cli_unreadable_governance_is_exit_2(tmp_path: Path) -> None:
    whitelist = _write_names(tmp_path, ".whitelist.local", ["skill-a"])
    assert (
        cli.main(
            ["--governance", str(tmp_path / "missing.json"), "--whitelist-file", str(whitelist)]
        )
        == 2
    )


def test_load_governance_rejects_non_object(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("[1, 2]", encoding="utf-8")
    try:
        load_governance(path)
    except ValueError as exc:
        assert "JSON object" in str(exc)
    else:  # pragma: no cover - failure path guard
        raise AssertionError("expected ValueError")
