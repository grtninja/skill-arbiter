from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Callable


PROFILE_SCHEMA = "starframe.skill_metadata_compatibility_profiles.v1"
REPORT_SCHEMA = "starframe.skill_metadata_compatibility_validation.v1"
_FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)
_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(?:\s*(.*))?$")
_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?$")


class MetadataCompatibilityError(ValueError):
    """Raised when a compatibility profile or frontmatter document is invalid."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fallback_scalar(raw: str) -> Any:
    value = raw.strip()
    if value in {"[]", "[ ]"}:
        return []
    if value in {"{}", "{ }"}:
        return {}
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if re.fullmatch(r"-?[0-9]+", value):
        return int(value)
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _fallback_top_level_yaml(text: str) -> dict[str, Any]:
    """Parse the bounded top-level YAML shape used by skill frontmatter.

    PyYAML is available in the Codex app today, but it is not a declared runtime
    dependency of the public package. This fallback deliberately parses only the
    top-level scalar/list/object shape needed to enforce compatibility profiles;
    it never executes tags or constructors.
    """

    result: dict[str, Any] = {}
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        if line[:1].isspace():
            raise MetadataCompatibilityError(f"Unexpected indented YAML at line {index + 1}")
        match = _KEY_RE.match(line)
        if not match:
            raise MetadataCompatibilityError(f"Unsupported top-level YAML at line {index + 1}")
        key, raw = match.group(1), (match.group(2) or "").strip()
        if key in result:
            raise MetadataCompatibilityError(f"Duplicate frontmatter key: {key}")
        if raw in {"|", ">"}:
            block: list[str] = []
            index += 1
            while index < len(lines) and (not lines[index].strip() or lines[index][:1].isspace()):
                block.append(lines[index].lstrip())
                index += 1
            result[key] = "\n".join(block).strip()
            continue
        if raw:
            result[key] = _fallback_scalar(raw)
            index += 1
            continue

        nested: list[str] = []
        index += 1
        while index < len(lines) and (not lines[index].strip() or lines[index][:1].isspace()):
            if lines[index].strip():
                nested.append(lines[index].strip())
            index += 1
        if nested and all(item.startswith("- ") for item in nested):
            result[key] = [_fallback_scalar(item[2:]) for item in nested]
        elif nested:
            # The compatibility gate only needs to know that this is an object;
            # nested runtime semantics remain subject to a separate admission.
            result[key] = {"_raw_nested_yaml": nested}
        else:
            result[key] = None
    return result


def parse_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8-sig", errors="strict")
    match = _FRONTMATTER_RE.match(text)
    if not match:
        raise MetadataCompatibilityError("No valid YAML frontmatter block found")
    raw = match.group(1)
    try:
        import yaml  # type: ignore[import-not-found]
    except ModuleNotFoundError:
        parsed = _fallback_top_level_yaml(raw)
        backend = "bounded_top_level_fallback"
    else:
        try:
            parsed = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            raise MetadataCompatibilityError(f"Invalid YAML frontmatter: {exc}") from exc
        backend = "pyyaml_safe_load"
    if not isinstance(parsed, dict):
        raise MetadataCompatibilityError("Frontmatter must be a YAML object")
    return parsed, backend


def load_profiles(path: Path) -> dict[str, dict[str, Any]]:
    import json

    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if payload.get("schema") != PROFILE_SCHEMA:
        raise MetadataCompatibilityError(
            f"Unsupported profile schema {payload.get('schema')!r}; expected {PROFILE_SCHEMA!r}"
        )
    profiles = payload.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        raise MetadataCompatibilityError("Profile registry must contain a non-empty profiles object")
    for name, profile in profiles.items():
        if not isinstance(profile, dict):
            raise MetadataCompatibilityError(f"Profile {name!r} must be an object")
        allowed = profile.get("allowed_keys")
        required = profile.get("required_keys")
        if not isinstance(allowed, list) or not all(isinstance(item, str) for item in allowed):
            raise MetadataCompatibilityError(f"Profile {name!r} allowed_keys must be a string list")
        if not isinstance(required, list) or not all(isinstance(item, str) for item in required):
            raise MetadataCompatibilityError(f"Profile {name!r} required_keys must be a string list")
        if not set(required).issubset(allowed):
            raise MetadataCompatibilityError(f"Profile {name!r} required_keys must be allowed")
        aliases = profile.get("folder_name_aliases") or {}
        if not isinstance(aliases, dict) or not all(
            isinstance(folder, str) and isinstance(skill_name, str)
            for folder, skill_name in aliases.items()
        ):
            raise MetadataCompatibilityError(
                f"Profile {name!r} folder_name_aliases must be a string-to-string object"
            )
    return profiles


def _type_predicate(type_name: str) -> Callable[[Any], bool]:
    predicates: dict[str, Callable[[Any], bool]] = {
        "string": lambda value: isinstance(value, str),
        "integer": lambda value: type(value) is int,
        "boolean": lambda value: type(value) is bool,
        "list": lambda value: isinstance(value, list),
        "list[string]": lambda value: isinstance(value, list)
        and all(isinstance(item, str) for item in value),
        "object": lambda value: isinstance(value, dict),
    }
    try:
        return predicates[type_name]
    except KeyError as exc:
        raise MetadataCompatibilityError(f"Unsupported profile type {type_name!r}") from exc


def _validate_core(
    metadata: dict[str, Any],
    *,
    folder_name: str,
    enforce_folder_name: bool,
    folder_name_aliases: dict[str, str],
) -> list[str]:
    errors: list[str] = []
    name = metadata.get("name")
    description = metadata.get("description")
    if isinstance(name, str):
        if not _NAME_RE.fullmatch(name):
            errors.append("name must be lowercase hyphen-case")
        if len(name) > 64:
            errors.append("name exceeds 64 characters")
        expected_name = folder_name_aliases.get(folder_name, folder_name)
        if enforce_folder_name and name != expected_name:
            errors.append(
                f"frontmatter name {name!r} does not match folder {folder_name!r}"
                + (f" or its admitted alias {expected_name!r}" if expected_name != folder_name else "")
            )
    if isinstance(description, str):
        if not description.strip():
            errors.append("description must not be empty")
        if len(description.strip()) > 1024:
            errors.append("description exceeds 1024 characters")
        if "<" in description or ">" in description:
            errors.append("description must not contain angle brackets")
    return errors


def validate_skill_metadata(
    path: Path,
    *,
    profile_name: str,
    profiles_path: Path,
    expected_sha256: str | None = None,
    require_no_runtime_sensitive: bool = False,
) -> dict[str, Any]:
    source = path / "SKILL.md" if path.is_dir() else path
    source = source.resolve()
    profiles = load_profiles(profiles_path)
    if profile_name not in profiles:
        raise MetadataCompatibilityError(f"Unknown compatibility profile {profile_name!r}")
    profile = profiles[profile_name]
    metadata, backend = parse_frontmatter(source)
    keys = set(metadata)
    allowed = set(profile["allowed_keys"])
    required = set(profile["required_keys"])
    runtime_sensitive = set(profile.get("runtime_sensitive_keys") or [])
    errors: list[str] = []
    warnings: list[str] = []

    missing = sorted(required - keys)
    unexpected = sorted(keys - allowed)
    if missing:
        errors.append(f"missing required keys: {', '.join(missing)}")
    if unexpected:
        errors.append(f"unexpected keys for profile {profile_name}: {', '.join(unexpected)}")

    for key, type_name in (profile.get("types") or {}).items():
        if key in metadata and not _type_predicate(str(type_name))(metadata[key]):
            errors.append(f"{key} must have type {type_name}")

    errors.extend(
        _validate_core(
            metadata,
            folder_name=source.parent.name,
            enforce_folder_name=bool(profile.get("enforce_folder_name", True)),
            folder_name_aliases=dict(profile.get("folder_name_aliases") or {}),
        )
    )

    version = metadata.get("version")
    if version is not None and profile.get("require_semver") and (
        not isinstance(version, str) or not _SEMVER_RE.fullmatch(version)
    ):
        errors.append("version must be semantic version text")

    tier = metadata.get("preamble-tier")
    tier_range = profile.get("integer_ranges", {}).get("preamble-tier")
    if tier is not None and isinstance(tier_range, dict) and type(tier) is int:
        if tier < int(tier_range["minimum"]) or tier > int(tier_range["maximum"]):
            errors.append("preamble-tier is outside the admitted range")

    sensitive_present = sorted(keys & runtime_sensitive)
    if sensitive_present:
        warnings.append(
            "runtime-sensitive metadata requires a separate tool/execution admission: "
            + ", ".join(sensitive_present)
        )
    if require_no_runtime_sensitive and sensitive_present:
        errors.append("runtime-sensitive metadata is forbidden for this validation lane")

    observed_sha256 = sha256_file(source)
    source_hash_matches = expected_sha256 is None or observed_sha256.lower() == expected_sha256.lower()
    if not source_hash_matches:
        errors.append("source SHA-256 does not match the expected pin")

    return {
        "path": str(source),
        "profile": profile_name,
        "parser_backend": backend,
        "source_sha256": observed_sha256,
        "expected_sha256": expected_sha256,
        "source_hash_matches": source_hash_matches,
        "name": metadata.get("name"),
        "frontmatter_keys": sorted(keys),
        "runtime_sensitive_keys_present": sensitive_present,
        "execution_admission_state": (
            "separate_review_required" if sensitive_present else "schema_only_no_execution_widening"
        ),
        "schema_valid": not errors,
        "passed": not errors,
        "errors": errors,
        "warnings": warnings,
    }
