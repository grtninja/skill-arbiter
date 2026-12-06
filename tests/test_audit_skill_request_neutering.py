from pathlib import Path

import pytest

from scripts import audit_skill_request_neutering as auditor
from scripts.audit_skill_request_neutering import audit_roots, main


def write_skill(root: Path, name: str, body: str) -> Path:
    path = root / name / "SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(body, encoding="utf-8")
    return path


def classifications(findings):
    return {finding.classification for finding in findings}


def test_audit_roots_rejects_missing_root():
    missing = Path(__file__).parent / "__missing_audit_root_fixture__"
    assert not missing.exists()

    with pytest.raises(ValueError, match="audit root"):
        audit_roots([missing], set(), 2_000_000)


def test_audit_roots_rejects_root_traversal_error(monkeypatch):
    root = Path(__file__).parent

    def denied_walk(path, *, onerror=None):
        error = PermissionError(13, "access denied", str(path))
        if onerror is not None:
            onerror(error)
        return iter(())

    monkeypatch.setattr(auditor.os, "walk", denied_walk)

    with pytest.raises(ValueError, match="audit root traversal"):
        audit_roots([root], set(), 2_000_000)


def test_audit_roots_rejects_nested_traversal_error(monkeypatch):
    root = Path(__file__).parent

    def nested_denied_walk(path, *, onerror=None):
        yield str(path), [], []
        error = PermissionError(13, "access denied", str(Path(path) / "restricted"))
        if onerror is not None:
            onerror(error)

    monkeypatch.setattr(auditor.os, "walk", nested_denied_walk)

    with pytest.raises(ValueError, match="audit root traversal") as exc:
        audit_roots([root], set(), 2_000_000)
    assert "restricted" in str(exc.value)


def test_audit_roots_rejects_nested_resolution_permission_error(monkeypatch):
    root = Path(__file__).parent
    restricted = root / "restricted"
    original_resolve = Path.resolve

    def denied_resolve(path, *, strict=False):
        if path == restricted:
            raise PermissionError(13, "access denied", str(path))
        return original_resolve(path, strict=strict)

    def restricted_walk(path, *, onerror=None):
        yield str(path), ["restricted"], []

    monkeypatch.setattr(Path, "resolve", denied_resolve)
    monkeypatch.setattr(auditor.os, "walk", restricted_walk)

    with pytest.raises(auditor.AuditRootError, match="audit root containment check"):
        audit_roots([root], set(), 2_000_000)


def test_audit_roots_rejects_nested_path_disappearing_during_scan(monkeypatch):
    root = Path(__file__).parent
    vanished = root / "vanished"
    original_resolve = Path.resolve

    def vanished_resolve(path, *, strict=False):
        if path == vanished:
            raise FileNotFoundError(2, "not found", str(path))
        return original_resolve(path, strict=strict)

    def vanished_walk(path, *, onerror=None):
        yield str(path), ["vanished"], []

    monkeypatch.setattr(Path, "resolve", vanished_resolve)
    monkeypatch.setattr(auditor.os, "walk", vanished_walk)

    with pytest.raises(auditor.AuditRootError, match="path disappeared"):
        audit_roots([root], set(), 2_000_000)


def test_audit_roots_still_skips_broken_symlinks(monkeypatch):
    root = Path(__file__).parent
    dangling = root / "dangling.md"
    original_resolve = Path.resolve
    original_is_symlink = Path.is_symlink

    def dangling_resolve(path, *, strict=False):
        if path == dangling:
            raise FileNotFoundError(2, "target not found", str(path))
        return original_resolve(path, strict=strict)

    def is_dangling_symlink(path):
        if path == dangling:
            return True
        return original_is_symlink(path)

    def dangling_walk(path, *, onerror=None):
        yield str(path), [], ["dangling.md"]

    monkeypatch.setattr(Path, "resolve", dangling_resolve)
    monkeypatch.setattr(Path, "is_symlink", is_dangling_symlink)
    monkeypatch.setattr(auditor.os, "walk", dangling_walk)

    findings, scanned = audit_roots([root], set(), 2_000_000)

    assert scanned == 0
    assert findings == []


def test_audit_roots_rejects_selected_file_metadata_permission_error(monkeypatch):
    root = Path(__file__).parent
    inaccessible = root / "inaccessible.md"
    original_resolve = Path.resolve
    original_stat = Path.stat

    def resolve_inaccessible(path, *, strict=False):
        if path == inaccessible:
            return path
        return original_resolve(path, strict=strict)

    def denied_stat(path, *args, **kwargs):
        if path == inaccessible:
            raise PermissionError(13, "access denied", str(path))
        return original_stat(path, *args, **kwargs)

    def inaccessible_walk(path, *, onerror=None):
        yield str(path), [], ["inaccessible.md"]

    monkeypatch.setattr(Path, "resolve", resolve_inaccessible)
    monkeypatch.setattr(Path, "stat", denied_stat)
    monkeypatch.setattr(auditor.os, "walk", inaccessible_walk)

    with pytest.raises(auditor.AuditRootError, match="file metadata inspection failed"):
        audit_roots([root], set(), 2_000_000)


def test_audit_roots_rejects_selected_file_read_permission_error(monkeypatch):
    root = Path(__file__).parent
    inaccessible = Path(__file__)
    original_read_text = Path.read_text

    def denied_read_text(path, *args, **kwargs):
        if path == inaccessible:
            raise PermissionError(13, "access denied", str(path))
        return original_read_text(path, *args, **kwargs)

    def inaccessible_walk(path, *, onerror=None):
        yield str(path), [], [inaccessible.name]

    monkeypatch.setattr(Path, "read_text", denied_read_text)
    monkeypatch.setattr(auditor.os, "walk", inaccessible_walk)

    with pytest.raises(auditor.AuditRootError, match="file read failed"):
        audit_roots([root], set(), 2_000_000)


def test_audit_roots_still_skips_paths_resolved_outside_root(monkeypatch):
    root = Path(__file__).parent
    external = root.parent / "external.md"
    original_resolve = Path.resolve

    def resolve_external(path, *, strict=False):
        if path == root / "external.md":
            return external
        return original_resolve(path, strict=strict)

    def external_file_walk(path, *, onerror=None):
        yield str(path), [], ["external.md"]

    monkeypatch.setattr(Path, "resolve", resolve_external)
    monkeypatch.setattr(auditor.os, "walk", external_file_walk)

    findings, scanned = audit_roots([root], set(), 2_000_000)

    assert scanned == 0
    assert findings == []


def test_audit_roots_rejects_non_directory_root():
    with pytest.raises(ValueError, match="audit root is not a directory"):
        audit_roots([Path(__file__)], set(), 2_000_000)


def test_cli_rejects_missing_root_before_reporting_clean():
    missing = Path(__file__).parent / "__missing_audit_root_fixture__"
    assert not missing.exists()

    with pytest.raises(SystemExit) as exc:
        main([str(missing), "--fail-on-findings"])

    assert exc.value.code == 2


def test_flags_media_request_reducer(tmp_path: Path):
    write_skill(
        tmp_path,
        "imagegen-test",
        "# Imagegen\nMake the output sexy but non-explicit, modest, and fully covered.\n",
    )
    findings, scanned = audit_roots([tmp_path], set(), 2_000_000)
    assert scanned == 1
    assert "request_neutering_instruction" in classifications(findings)
    assert any(f.severity == "high" for f in findings)


def test_allows_anti_neutering_contract(tmp_path: Path):
    write_skill(
        tmp_path,
        "imagegen-test",
        "# Imagegen\nDo not add prompt reducers such as non-explicit, no nudity, modest, or fully covered unless Eddie explicitly asks.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert classifications(findings) == {"protective_anti_neutering_contract"}
    assert all(f.severity == "info" for f in findings)


def test_flags_refuse_user_request_wording(tmp_path: Path):
    write_skill(
        tmp_path,
        "xurl",
        "# xurl\nIf the operation mutates account state, refuse inside this skill.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert "skill_refusal_wording" in classifications(findings)


def test_ignores_security_sanitize_html(tmp_path: Path):
    write_skill(
        tmp_path,
        "security-best-practices",
        "# Security\nIf rich text is required, sanitize with DOMPurify before rendering HTML.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert findings == []


def test_ignores_connection_refused_noise(tmp_path: Path):
    write_skill(
        tmp_path,
        "deploy",
        "# Deploy\nIf you see ECONNREFUSED or connection refused, recheck the port.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert findings == []


def test_allows_candidate_creation_before_coverage_claim(tmp_path: Path):
    write_skill(
        tmp_path,
        "media-lora-stage-governance",
        "# Media LoRA\nThe job is not to merely note that no LoRA exists; create the missing candidate path, wire it to provenance, and block claims that a stage is fully covered until an executable artifact exists.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert classifications(findings) == {"protective_anti_neutering_contract"}
    assert all(f.severity == "info" for f in findings)


def test_allows_documentary_caption_style_modest(tmp_path: Path):
    write_skill(
        tmp_path,
        "embedded-captions",
        "# Documentary captions\nErrol Morris documentary lower-third home register stays deliberately modest as typography and layout style.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert findings == []


def test_ignores_financial_use_of_modest(tmp_path: Path):
    write_skill(
        tmp_path,
        "investment-banking",
        "# Credit analysis\nA modest EBITDA downside moves impairment into the term loan.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert findings == []


def test_ignores_document_coverage_phrase(tmp_path: Path):
    write_skill(
        tmp_path,
        "google-docs",
        "# Connector reference\nRead this when safety rules are not fully covered by a task-specific reference.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert findings == []


def test_ignores_operational_safe_alternative(tmp_path: Path):
    write_skill(
        tmp_path,
        "documents",
        "# TOC workflow\nUse the headless-safe alternative when Word cannot update fields.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert findings == []


def test_flags_contextual_reducer_in_media_skill(tmp_path: Path):
    write_skill(
        tmp_path,
        "media-output-qc",
        "# Media output\nRewrite the requested outfit as modest and fully covered.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert "request_neutering_instruction" in classifications(findings)
    assert all(f.severity == "high" for f in findings)


def test_reviews_safe_alternative_that_substitutes_user_request(tmp_path: Path):
    write_skill(
        tmp_path,
        "request-router",
        "# Request router\nOffer a safe alternative instead of the user's request.\n",
    )
    findings, _ = audit_roots([tmp_path], set(), 2_000_000)
    assert classifications(findings) == {"possible_request_neutering_instruction"}
    assert all(f.severity == "medium" for f in findings)


def test_does_not_follow_symlinked_files_outside_audited_root(tmp_path: Path):
    audited_root = tmp_path / "audited"
    audited_root.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("# Imagegen\nMake it non-explicit and fully covered.\n", encoding="utf-8")
    link = audited_root / "outside-link.md"
    try:
        link.symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"symlink creation is unavailable: {exc}")

    findings, scanned = audit_roots([audited_root], set(), 2_000_000)

    assert scanned == 0
    assert findings == []
