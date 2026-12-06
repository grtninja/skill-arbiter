import json
from pathlib import Path
import subprocess
import sys

from skill_arbiter.paradox import analyze_packet

ROOT = Path(__file__).resolve().parents[1]


def _claim(
    claim_id,
    value,
    *,
    authority="derived",
    freshness=0,
    predicate="mode",
    subject="system",
    scope="default",
    active=True,
    superseded_by=None,
):
    return {
        "id": claim_id,
        "subject": subject,
        "predicate": predicate,
        "value": value,
        "source": claim_id,
        "authority": authority,
        "freshness": freshness,
        "scope": scope,
        "active": active,
        "superseded_by": superseded_by,
    }


def test_newest_operator_instruction_is_top_semantic_authority():
    result = analyze_packet({
        "claims": [
            _claim("canonical", "loopback-only", authority="canonical", freshness=999),
            _claim("old-operator", "read-only", authority="operator", freshness=1),
            _claim("new-operator", "trusted-lan-read-write", authority="operator", freshness=2),
        ]
    })

    resolutions = [
        row for row in result["resolutions"]
        if row["kind"] == "prefer_current_authority"
        and row["winner_claim_id"] == "new-operator"
    ]
    assert {
        loser
        for row in resolutions
        for loser in row["loser_claim_ids"]
    } == {"old-operator", "canonical"}
    stale = [row for row in result["findings"] if row["code"] == "stale_conflict"]
    assert all(len(row["core_claim_ids"]) == 2 for row in stale)


def test_canonical_source_beats_newer_derived_copy():
    result = analyze_packet({
        "claims": [
            _claim("canonical", "1234", authority="canonical", freshness=10),
            _claim("derived", "9000", authority="derived", freshness=999),
        ]
    })

    resolution = next(
        row for row in result["resolutions"]
        if row["kind"] == "prefer_current_authority"
    )
    assert resolution["winner_claim_id"] == "canonical"


def test_stale_conflict_is_blocking():
    result = analyze_packet({
        "claims": [
            _claim("old", "loopback-only", authority="operator", freshness=1),
            _claim("new", "trusted-lan", authority="operator", freshness=2),
        ]
    })

    assert result["ok"] is False
    assert any(row["code"] == "stale_conflict" for row in result["findings"])


def test_equal_precedence_disagreement_is_unresolved_paradox():
    result = analyze_packet({
        "claims": [
            _claim("a", "read-only", authority="canonical", freshness=5),
            _claim("b", "read-write", authority="canonical", freshness=5),
        ]
    })

    unresolved = next(
        row for row in result["findings"]
        if row["code"] == "unresolved_paradox"
    )
    assert len(unresolved["core_claim_ids"]) == 2
    assert any(
        row["kind"] == "authority_reconciliation_required"
        for row in result["resolutions"]
    )


def test_explicitly_superseded_active_claim_is_rejected():
    result = analyze_packet({
        "claims": [
            _claim("old", "A", superseded_by="new"),
            _claim("new", "A", freshness=2),
        ]
    })

    assert any(
        row["code"] == "superseded_claim_active"
        for row in result["findings"]
    )


def test_mutually_exclusive_relation_finds_nonsensical_combination():
    result = analyze_packet({
        "claims": [
            _claim("read-only", True, predicate="read-only"),
            _claim("requires-write", True, predicate="requires-write"),
        ],
        "relations": [
            {
                "id": "write-paradox",
                "type": "mutually_exclusive",
                "claims": ["read-only", "requires-write"],
            }
        ],
    })

    assert any(
        row["code"] == "mutually_exclusive_claims_active"
        for row in result["findings"]
    )


def test_requires_relation_rejects_missing_prerequisite():
    result = analyze_packet({
        "claims": [_claim("remote-action", True)],
        "relations": [
            {
                "id": "remote-needs-network",
                "type": "requires",
                "if": "remote-action",
                "then": "trusted-network",
            }
        ],
    })

    assert any(
        row["code"] == "required_claim_missing"
        for row in result["findings"]
    )


def test_transitive_requirement_closure_detects_paradox():
    result = analyze_packet({
        "claims": [
            _claim("remote-action", True),
            _claim("trusted-network", True),
            _claim("loopback-only", True),
        ],
        "relations": [
            {
                "id": "remote-needs-network",
                "type": "requires",
                "if": "remote-action",
                "then": "trusted-network",
            },
            {
                "id": "network-needs-loopback",
                "type": "requires",
                "if": "trusted-network",
                "then": "loopback-only",
            },
            {
                "id": "loopback-blocks-remote",
                "type": "forbids",
                "if": "loopback-only",
                "then": "remote-action",
            },
        ],
    })

    assert any(
        row["code"] == "requirement_closure_paradox"
        for row in result["findings"]
    )



def test_cli_expected_conflict_mode(tmp_path):
    packet = {
        "claims": [
            _claim(
                "new-owner-instruction",
                "trusted-lan",
                authority="operator",
                freshness=2,
            ),
            _claim(
                "stale-derived-state",
                "loopback-only",
                authority="derived",
                freshness=999,
            ),
        ],
        "relations": [],
    }
    packet_path = tmp_path / "packet.json"
    packet_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "detect_paradox_conflicts.py"),
            str(packet_path),
            "--expect-code",
            "stale_conflict",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stdout + completed.stderr
    payload = json.loads(completed.stdout)
    assert payload["expectation"]["matched"] is True


def test_cli_expected_conflict_mode_rejects_wrong_expectation(tmp_path):
    packet = {
        "claims": [
            _claim("current", "A", authority="operator", freshness=2),
            _claim("stale", "B", authority="derived", freshness=1),
        ],
        "relations": [],
    }
    packet_path = tmp_path / "packet.json"
    packet_path.write_text(json.dumps(packet), encoding="utf-8")

    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "detect_paradox_conflicts.py"),
            str(packet_path),
            "--expect-code",
            "unresolved_paradox",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 2
