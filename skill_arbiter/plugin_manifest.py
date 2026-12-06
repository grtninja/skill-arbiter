"""Read-only Skill Arbiter plugin manifest and catalog frontdoors.

This module is deliberately independent of the desktop/agent runtime.  It
describes the full Skill Arbiter capability surface without launching a
process, mutating Codex configuration, or claiming that an external source is
reachable.  Every descriptor is bound to a deterministic source hash: local
files are hashed when a caller supplies them and external/offline references
are hashed as reference material instead.

The fixed frontdoors mirror the catalog contract used by the STARFRAME MCP
frontdoor, but the implementation here is a pure, read-only projection.  It
is suitable for plugin discovery, tests, and a later transport adapter.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
from typing import Any, Callable, Iterable, Mapping
from urllib.parse import urlparse


PLUGIN_ID = "skill-arbiter"
PLUGIN_VERSION = "0.2.40"
PLUGIN_SCHEMA = "starframe.skill_arbiter.plugin_manifest.v1"
DESCRIPTOR_SCHEMA = "starframe.skill_arbiter.descriptor.v1"
CATALOG_SCHEMA = "starframe.skill_arbiter.catalog.v1"
INTEGRITY_SCHEMA = "starframe.skill_arbiter.integrity.v1"

GROUPS: tuple[str, ...] = ("media", "repo-app", "arbiter", "web")
FRONTDOOR_TOOLS: tuple[str, ...] = (
    "skill_arbiter.catalog.list",
    "skill_arbiter.catalog.describe",
    "skill_arbiter.catalog.invoke",
)
STARFRAME_FRONTDOOR_TOOLS: tuple[str, ...] = (
    "starframe.mcp.catalog.list",
    "starframe.mcp.catalog.describe",
    "starframe.mcp.catalog.invoke",
)
READ_ONLY_ACTIONS: tuple[str, ...] = (
    "list",
    "describe",
    "read_inventory",
    "read_source_metadata",
)

# Public projections are intentionally bounded.  These limits protect the
# catalog/frontdoor from accidental prompt-sized payloads and path/metadata
# exfiltration while leaving enough room for normal source descriptions.
MAX_DESCRIPTOR_ID_LEN = 128
MAX_DISPLAY_NAME_LEN = 160
MAX_DESCRIPTION_LEN = 512
MAX_SOURCE_REF_LEN = 512
MAX_SOURCE_PATH_LEN = 512
MAX_TAGS = 24
MAX_TAG_LEN = 64
MAX_METADATA_KEYS = 24
MAX_METADATA_ITEMS = 32
MAX_METADATA_DEPTH = 3
MAX_METADATA_BYTES = 8192
MAX_ARGUMENT_BYTES = 4096
MAX_ARGUMENT_KEYS = 24
MAX_ARGUMENT_ITEMS = 32
MAX_ARGUMENT_DEPTH = 4
MAX_ARGUMENT_STRING_LEN = 512
MAX_PAGE_SIZE = 100
MAX_DESCRIPTORS = 512
MAX_QUARANTINE_ENTRIES = 512
MAX_QUARANTINE_BYTES = 1024 * 1024
MAX_SOURCE_BYTES = 64 * 1024 * 1024

SAFE_SOURCE_SCHEMES = frozenset({"repo", "web", "local", "module"})
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
ENDPOINT_POLICY: dict[str, Any] = {
    "transport": "loopback-only",
    "allowed_hosts": sorted(LOOPBACK_HOSTS),
    "allowed_schemes": ["http", "https"],
    "network_access": False,
    "external_connectivity_claimed": False,
}
ALWAYS_BLOCK_CODES: tuple[str, ...] = (
    "local_blacklist",
    "quarantine",
    "quarantine_state_invalid",
    "blocked_path",
    "source_hash_drift",
    "unsafe_source",
    "endpoint_policy_invalid",
)

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_WRITE_MARKER_RE = re.compile(
    r"\b(?:write|delete|remove|move|rename|install|uninstall|upload|publish|push|commit|merge|execute|launch|start|stop|kill|quarantine|release)\b",
    re.IGNORECASE,
)
_SOURCE_REF_RE = re.compile(r"^(?P<scheme>[A-Za-z][A-Za-z0-9+.-]{1,15})://(?P<target>[^\x00\r\n]{1,480})$")
_SENSITIVE_KEY_RE = re.compile(r"(?:token|secret|password|passwd|credential|authorization|cookie|private[_-]?key|bearer|api[_-]?key)", re.IGNORECASE)
_PRIVATE_PATH_RE = re.compile(r"(?:[A-Za-z]:[\\/]|\\\\|/home/|/Users/)")


class PluginManifestError(ValueError):
    """Raised when a manifest or descriptor violates the read-only contract."""


class DescriptorNotFound(PluginManifestError):
    """Raised when a catalog operation addresses an unknown descriptor."""


def validate_loopback_endpoint(endpoint: str) -> str:
    """Validate a transport URL without performing any network operation."""

    value = _bounded_text(endpoint, field_name="endpoint", limit=256)
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in LOOPBACK_HOSTS:
        raise PluginManifestError("endpoint must be an http(s) loopback URL")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise PluginManifestError("endpoint credentials/query/fragment are not admitted")
    return value


@dataclass(frozen=True)
class DescriptorSpec:
    """A source-bound, read-only descriptor in the Skill Arbiter catalog."""

    descriptor_id: str
    display_name: str
    group: str
    description: str
    source_ref: str
    source_path: str = ""
    source_sha256: str = ""
    source_hash_basis: str = "reference"
    read_only: bool = True
    quarantine_key: str = ""
    read_only_actions: tuple[str, ...] = READ_ONLY_ACTIONS
    tags: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self, *, include_local_path: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema": DESCRIPTOR_SCHEMA,
            "descriptor_id": self.descriptor_id,
            "display_name": self.display_name,
            "group": self.group,
            "description": self.description,
            "source_ref": self.source_ref,
            "source_sha256": self.source_sha256,
            "source_hash_basis": self.source_hash_basis,
            "read_only": self.read_only,
            "quarantine_key": self.quarantine_key or self.descriptor_id,
            "read_only_actions": list(self.read_only_actions),
            "tags": list(self.tags),
            "metadata": dict(self.metadata),
        }
        if self.source_path and include_local_path:
            # Local paths are internal-only and require an explicit opt-in.
            payload["source_path"] = self.source_path
        return payload


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sha256_bytes(value: bytes) -> str:
    return sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = sha256()
    total = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            total += len(chunk)
            if total > MAX_SOURCE_BYTES:
                raise PluginManifestError("source file exceeds the bounded hashing limit")
            digest.update(chunk)
    return digest.hexdigest()


def _reference_hash(source_ref: str) -> str:
    # Prefix the digest domain so a reference hash can never be mistaken for
    # a digest of a file with the same bytes.
    return _sha256_bytes(f"reference:{source_ref}".encode("utf-8"))


def _bounded_text(value: object, *, field_name: str, limit: int) -> str:
    text = str(value or "").strip()
    if not text:
        raise PluginManifestError(f"{field_name} is required")
    if len(text) > limit:
        raise PluginManifestError(f"{field_name} exceeds the bounded projection limit")
    if any(ord(char) < 32 and char not in {"\t"} for char in text):
        raise PluginManifestError(f"{field_name} contains control characters")
    return text


def _safe_source_ref(value: object) -> str:
    source_ref = _bounded_text(value, field_name="source_ref", limit=MAX_SOURCE_REF_LEN)
    match = _SOURCE_REF_RE.fullmatch(source_ref)
    if match is None or match.group("scheme").lower() not in SAFE_SOURCE_SCHEMES:
        raise PluginManifestError("source_ref must use an approved offline source scheme")
    target = match.group("target")
    if ".." in Path(target).parts or "\x00" in target:
        raise PluginManifestError("source_ref contains traversal or NUL data")
    if _PRIVATE_PATH_RE.search(target):
        raise PluginManifestError("source_ref must use a logical root, not a private absolute path")
    return source_ref


def _safe_source_path(value: object) -> str:
    path = str(value or "").strip()
    if not path:
        return ""
    if len(path) > MAX_SOURCE_PATH_LEN:
        raise PluginManifestError("source_path exceeds the bounded projection limit")
    if any(ord(char) < 32 for char in path) or "\x00" in path:
        raise PluginManifestError("source_path contains control characters")
    lowered = path.lower()
    if lowered.startswith(("http:", "https:", "file:", "data:", "javascript:")):
        raise PluginManifestError("source_path must be a local path, not a URL or executable scheme")
    if path.startswith(("\\\\", "//", "\\\\?\\", "\\\\.\\")):
        raise PluginManifestError("UNC/device source paths are not admitted")
    if ".." in PurePosixPath(path).parts or ".." in PureWindowsPath(path).parts:
        raise PluginManifestError("source_path traversal is not admitted")
    return path


def _redact_public_value(value: Any, *, depth: int = 0, max_bytes: int = 4096) -> Any:
    """Return a bounded, secret-key-redacted JSON-compatible projection."""

    if depth > MAX_METADATA_DEPTH:
        return "[TRUNCATED]"
    if isinstance(value, str):
        if _PRIVATE_PATH_RE.search(value):
            return "[REDACTED_PATH]"
        if len(value) > max_bytes:
            return value[:max_bytes] + "…"
        return value
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= MAX_METADATA_KEYS:
                result["[TRUNCATED_KEYS]"] = len(value) - MAX_METADATA_KEYS
                break
            safe_key = str(key).strip()
            if not safe_key:
                continue
            safe_key = safe_key[:MAX_TAG_LEN]
            if _SENSITIVE_KEY_RE.search(safe_key):
                result[safe_key] = "[REDACTED]"
            else:
                result[safe_key] = _redact_public_value(item, depth=depth + 1, max_bytes=max_bytes)
        return result
    if isinstance(value, (list, tuple, set)):
        projected: list[Any] = []
        iterator = iter(sorted(value, key=repr)) if isinstance(value, set) else iter(value)
        for _ in range(MAX_METADATA_ITEMS):
            try:
                item = next(iterator)
            except StopIteration:
                break
            projected.append(_redact_public_value(item, depth=depth + 1, max_bytes=max_bytes))
        try:
            next(iterator)
        except StopIteration:
            pass
        else:
            projected.append("[TRUNCATED_ITEMS]")
        return projected
    return "[REDACTED_UNSUPPORTED]"


def _bounded_arguments(arguments: Mapping[str, Any] | None) -> tuple[dict[str, Any] | None, str | None]:
    if arguments is None:
        return {}, None
    if not isinstance(arguments, Mapping):
        return None, "arguments_must_be_an_object"
    if len(arguments) > MAX_ARGUMENT_KEYS:
        return None, "arguments_key_limit_exceeded"
    projected = _redact_public_value(arguments, depth=0, max_bytes=MAX_ARGUMENT_STRING_LEN)
    if not isinstance(projected, dict):
        return None, "arguments_projection_invalid"
    try:
        encoded = _canonical_json(projected)
    except (TypeError, ValueError):
        return None, "arguments_not_json_compatible"
    if len(encoded) > MAX_ARGUMENT_BYTES:
        return None, "arguments_byte_limit_exceeded"
    return projected, None


def _normalise_text(value: object, field_name: str) -> str:
    return _bounded_text(value, field_name=field_name, limit=MAX_DESCRIPTION_LEN)


def _assert_read_only(value: object, *, field_name: str) -> None:
    if value is not True:
        raise PluginManifestError(f"{field_name} must be true for the Skill Arbiter plugin")


def _assert_safe_actions(actions: Iterable[object], *, field_name: str) -> tuple[str, ...]:
    if isinstance(actions, str):
        actions = [actions]
    normalised = tuple(dict.fromkeys(str(item).strip() for item in actions if str(item).strip()))
    if not normalised:
        raise PluginManifestError(f"{field_name} must contain at least one action")
    if len(normalised) > MAX_TAGS:
        raise PluginManifestError(f"{field_name} exceeds the bounded action limit")
    if any(len(item) > MAX_TAG_LEN for item in normalised):
        raise PluginManifestError(f"{field_name} contains an overlong action")
    unknown = sorted(set(normalised) - set(READ_ONLY_ACTIONS))
    if unknown:
        raise PluginManifestError(f"{field_name} contains unsupported action(s): {', '.join(unknown)}")
    return normalised


def _assert_no_write_markers(*values: str) -> None:
    for value in values:
        if _WRITE_MARKER_RE.search(value):
            raise PluginManifestError("read-only descriptor contains a write or lifecycle action marker")


def _hash_for_descriptor(spec: DescriptorSpec, *, source_resolver: Callable[[DescriptorSpec], Path | None] | None) -> tuple[str, str, bool]:
    path: Path | None = None
    if source_resolver is not None:
        try:
            path = source_resolver(spec)
        except Exception as exc:  # resolver failures must not fall through to a reference hash
            raise PluginManifestError("source resolver failed closed") from exc
    elif spec.source_path:
        path = Path(spec.source_path)
    if path is not None:
        _safe_source_path(str(path))
        if path.is_symlink():
            raise PluginManifestError("source symlink is not admitted")
    if path is not None and path.is_file():
        return _sha256_file(path), "file", True
    return _reference_hash(spec.source_ref), "reference", False


def _coerce_descriptor(
    raw: Mapping[str, Any],
    *,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
    include_local_paths: bool = False,
    verify_source_hash: bool = False,
) -> dict[str, Any]:
    descriptor_id = _bounded_text(raw.get("descriptor_id"), field_name="descriptor_id", limit=MAX_DESCRIPTOR_ID_LEN)
    display_name = _bounded_text(raw.get("display_name"), field_name="display_name", limit=MAX_DISPLAY_NAME_LEN)
    group = _bounded_text(raw.get("group"), field_name="group", limit=MAX_TAG_LEN)
    if group not in GROUPS:
        raise PluginManifestError(f"unsupported descriptor group: {group}")
    description = _bounded_text(raw.get("description"), field_name="description", limit=MAX_DESCRIPTION_LEN)
    source_ref = _safe_source_ref(raw.get("source_ref"))
    read_only = raw.get("read_only", True)
    _assert_read_only(read_only, field_name="descriptor.read_only")
    actions = _assert_safe_actions(raw.get("read_only_actions") or READ_ONLY_ACTIONS, field_name="descriptor.read_only_actions")
    _assert_no_write_markers(display_name, description, source_ref, *actions)
    quarantine_key = _bounded_text(raw.get("quarantine_key") or descriptor_id, field_name="quarantine_key", limit=MAX_DESCRIPTOR_ID_LEN)
    raw_tags = raw.get("tags") or []
    if isinstance(raw_tags, str):
        raw_tags = [raw_tags]
    try:
        raw_tag_iter = iter(raw_tags)
    except TypeError:
        raise PluginManifestError("tags must be a list of strings")
    tag_values = list(islice(raw_tag_iter, MAX_TAGS + 1))
    tags = tuple(dict.fromkeys(_bounded_text(item, field_name="tag", limit=MAX_TAG_LEN) for item in tag_values[:MAX_TAGS] if str(item).strip()))
    if len(tag_values) > MAX_TAGS:
        raise PluginManifestError("tags exceed the bounded projection limit")
    raw_metadata = raw.get("metadata")
    if raw_metadata is not None and not isinstance(raw_metadata, Mapping):
        raise PluginManifestError("metadata must be an object")
    metadata = _redact_public_value(raw_metadata or {}, depth=0, max_bytes=MAX_DESCRIPTION_LEN)
    if len(_canonical_json(metadata)) > MAX_METADATA_BYTES:
        metadata = {"[TRUNCATED_METADATA]": True}

    provisional = DescriptorSpec(
        descriptor_id=descriptor_id,
        display_name=display_name,
        group=group,
        description=description,
        source_ref=source_ref,
        source_path=_safe_source_path(raw.get("source_path")),
        source_sha256="",
        source_hash_basis="reference",
        read_only=True,
        quarantine_key=quarantine_key,
        read_only_actions=actions,
        tags=tags,
        metadata=metadata if isinstance(metadata, Mapping) else {},
    )
    source_hash, hash_basis, source_available = _hash_for_descriptor(provisional, source_resolver=source_resolver)
    provided_hash = str(raw.get("source_sha256") or "").strip().lower()
    if provided_hash and not _SHA256_RE.fullmatch(provided_hash):
        raise PluginManifestError(f"descriptor source_sha256 is not a SHA-256 digest: {descriptor_id}")
    if provided_hash and verify_source_hash and provided_hash != source_hash:
        raise PluginManifestError(f"descriptor source hash drift: {descriptor_id}")

    result = provisional.to_dict()
    if not include_local_paths:
        result.pop("source_path", None)
    result["source_sha256"] = source_hash
    result["source_hash_basis"] = hash_basis
    result["source_available"] = source_available
    return result


def _quarantine_snapshot(quarantine_state: Mapping[str, Any] | None) -> dict[str, Any]:
    """Validate quarantine state and fail closed without exposing raw errors."""

    if quarantine_state is None:
        return {"quarantined_skills": set(), "blocked_paths": set(), "valid": True, "error": ""}
    if not isinstance(quarantine_state, Mapping):
        return {"quarantined_skills": set(), "blocked_paths": set(), "valid": False, "error": "state_not_object"}
    if "state_valid" in quarantine_state and quarantine_state.get("state_valid") is not True:
        return {"quarantined_skills": set(), "blocked_paths": set(), "valid": False, "error": "state_marked_invalid"}

    def _field(name: str, *, path_field: bool = False) -> tuple[set[str], str | None]:
        raw = quarantine_state.get(name, [])
        if raw is None:
            return set(), None
        if isinstance(raw, str) or not isinstance(raw, (list, tuple, set)):
            return set(), f"{name}_not_list"
        values: set[str] = set()
        for index, item in enumerate(raw):
            if index >= MAX_QUARANTINE_ENTRIES:
                return set(), f"{name}_entry_limit_exceeded"
            if not isinstance(item, str):
                return set(), f"{name}_entry_not_text"
            text = item.strip()
            if not text or len(text) > MAX_SOURCE_PATH_LEN:
                return set(), f"{name}_entry_invalid"
            if any(ord(char) < 32 for char in text):
                return set(), f"{name}_entry_control_character"
            if path_field:
                try:
                    _safe_source_path(text)
                except PluginManifestError:
                    return set(), f"{name}_entry_invalid_path"
            values.add(text)
        return values, None

    names, names_error = _field("quarantined_skills")
    blocked, blocked_error = _field("blocked_paths", path_field=True)
    error = names_error or blocked_error or ""
    return {
        "quarantined_skills": names,
        "blocked_paths": blocked,
        "valid": not bool(error),
        "error": error,
    }


def read_quarantine_state(path: Path | None = None) -> dict[str, Any]:
    """Read quarantine state without creating files or changing live state."""

    if path is None or not path.is_file():
        return {"state_present": False, "state_valid": True, "quarantined_skills": [], "blocked_paths": []}
    if path.is_symlink():
        return {
            "state_present": True,
            "state_valid": False,
            "state_error": "state_symlink_not_admitted",
            "quarantined_skills": [],
            "blocked_paths": [],
        }
    try:
        if path.stat().st_size > MAX_QUARANTINE_BYTES:
            raise ValueError("quarantine state too large")
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {
            "state_present": True,
            "state_valid": False,
            "state_error": "state_unreadable",
            "quarantined_skills": [],
            "blocked_paths": [],
        }
    snapshot = _quarantine_snapshot(payload)
    return {
        "state_present": True,
        "state_valid": bool(snapshot["valid"]),
        **({"state_error": snapshot["error"]} if not snapshot["valid"] else {}),
        "quarantined_skills": sorted(snapshot["quarantined_skills"]),
        "blocked_paths": sorted(snapshot["blocked_paths"]),
    }


def project_descriptors(
    descriptors: Iterable[Mapping[str, Any] | DescriptorSpec],
    *,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
    quarantine_state: Mapping[str, Any] | None = None,
    include_local_paths: bool = False,
) -> list[dict[str, Any]]:
    """Normalise descriptors, bind source hashes, and mark quarantine state."""

    quarantine = _quarantine_snapshot(quarantine_state)
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, descriptor in enumerate(descriptors):
        if index >= MAX_DESCRIPTORS:
            raise PluginManifestError("descriptor catalog exceeds the bounded entry limit")
        raw = descriptor.to_dict(include_local_path=True) if isinstance(descriptor, DescriptorSpec) else dict(descriptor)
        private_source_path = _safe_source_path(raw.get("source_path"))
        row = _coerce_descriptor(
            raw,
            source_resolver=source_resolver,
            include_local_paths=include_local_paths,
            verify_source_hash=source_resolver is not None,
        )
        descriptor_id = row["descriptor_id"]
        if descriptor_id in seen:
            raise PluginManifestError(f"duplicate descriptor_id: {descriptor_id}")
        seen.add(descriptor_id)
        quarantine_key = str(row.get("quarantine_key") or descriptor_id)
        blocked_candidates = {
            private_source_path,
            str(row.get("source_ref") or "").strip(),
        }
        blocked_by_path = any(
            candidate and (
                candidate in quarantine["blocked_paths"]
                or any(candidate in blocked or blocked in candidate for blocked in quarantine["blocked_paths"])
            )
            for candidate in blocked_candidates
        )
        state_invalid = not bool(quarantine.get("valid", True))
        quarantined = (
            quarantine_key in quarantine["quarantined_skills"]
            or descriptor_id in quarantine["quarantined_skills"]
            or blocked_by_path
        )
        row["quarantine_state"] = "invalid" if state_invalid else ("quarantined" if quarantined else "clear")
        row["invoke_allowed"] = not state_invalid and not quarantined
        row["always_block"] = state_invalid or quarantined
        if state_invalid:
            row["quarantine_reason"] = "quarantine state invalid; descriptor blocked fail-closed"
        elif quarantined:
            row["quarantine_reason"] = (
                "descriptor source is present in the local blocked-path state"
                if blocked_by_path
                else "descriptor is present in the local quarantine state"
            )
        rows.append(row)
    return sorted(rows, key=lambda row: (str(row["group"]), str(row["descriptor_id"])))


def _default_descriptor_specs() -> tuple[DescriptorSpec, ...]:
    """Return the bounded, offline source map for the full Skill Arbiter surface."""

    return (
        DescriptorSpec(
            "media.comfyui", "ComfyUI / Media Workbench", "media",
            "Read-only media workflow and output-lineage metadata.",
            "repo://STARFRAME-Media-Workbench/README.md", quarantine_key="STARFRAME-Media-Workbench",
            tags=("comfyui", "media-workbench", "visual-qc"),
        ),
        DescriptorSpec(
            "media.avatarcore", "PennyGPT AvatarCore", "media",
            "Read-only avatar, VRM, and renderer acceptance metadata.",
            "repo://PennyGPT-AvatarCore/README.md", quarantine_key="PennyGPT-AvatarCore",
            tags=("avatar", "vrm", "renderer"),
        ),
        DescriptorSpec(
            "media.voice", "PennyVoiceLab", "media",
            "Read-only local voice and timing provenance metadata.",
            "repo://PennyVoiceLab/README.md", quarantine_key="PennyVoiceLab",
            tags=("voice", "tts", "asr"),
        ),
        DescriptorSpec(
            "repo-app.pc-control", "STARFRAME PC Control", "repo-app",
            "Read-only operator-surface, local-agent, and route contract metadata.",
            "repo://Starframe-PC-Control/README.md", quarantine_key="Starframe-PC-Control",
            tags=("pc-control", "local-agent", "operator-surface"),
        ),
        DescriptorSpec(
            "repo-app.github", "GitHub tools", "repo-app",
            "Read-only issue, pull-request, contributor, and review-source metadata.",
            "web://github.com", tags=("github", "issues", "pull-requests"),
        ),
        DescriptorSpec(
            "repo-app.third-party", "Third-party repositories on G:", "repo-app",
            "Read-only provenance and ownership metadata for approved third-party clones.",
            "local://G/_3rdParty-Clones", tags=("third-party", "provenance", "ownership"),
        ),
        DescriptorSpec(
            "repo-app.system-roots", "Local system-drive roots", "repo-app",
            "Read-only logical map of approved local system-drive source roots.",
            "local://C", tags=("windows", "system-roots", "metadata-only"),
        ),
        DescriptorSpec(
            "arbiter.skill-arbiter", "Skill Arbiter", "arbiter",
            "Read-only skill inventory, admission, provenance, and policy metadata.",
            "repo://skill-arbiter-private/SKILL.md", quarantine_key="skill-arbiter",
            tags=("inventory", "admission", "policy"),
        ),
        DescriptorSpec(
            "arbiter.metaharness", "STARFRAME Meta-Harness", "arbiter",
            "Read-only continuity, memory, GuardianTrace, and task-routing metadata.",
            "repo://metaharness/README.md", quarantine_key="metaharness",
            tags=("metaharness", "continuity", "guardiantrace"),
        ),
        DescriptorSpec(
            "arbiter.openclaw", "OpenClaw / NullClaw", "arbiter",
            "Read-only third-party agent capability and threat-surface metadata.",
            "repo://openclaw/README.md", quarantine_key="openclaw",
            tags=("openclaw", "nullclaw", "agent"),
        ),
        DescriptorSpec(
            "arbiter.nemoclaw", "NemoClaw", "arbiter",
            "Read-only NemoClaw capability and provenance metadata when a local source is present.",
            "repo://NemoClaw/README.md", quarantine_key="NemoClaw",
            tags=("nemoclaw", "agent", "provenance"),
        ),
        DescriptorSpec(
            "web.openai-docs", "OpenAI developer docs", "web",
            "Read-only official OpenAI documentation source metadata.",
            "web://platform.openai.com/docs", tags=("openai", "official-docs"),
        ),
        DescriptorSpec(
            "web.microsoft-docs", "Microsoft Learn", "web",
            "Read-only Microsoft Learn documentation source metadata.",
            "web://learn.microsoft.com", tags=("microsoft", "official-docs"),
        ),
        DescriptorSpec(
            "web.huggingface", "Hugging Face", "web",
            "Read-only model, dataset, and card provenance metadata.",
            "web://huggingface.co", tags=("hugging-face", "models", "datasets"),
        ),
        DescriptorSpec(
            "web.third-party-apps", "Historically used third-party apps", "web",
            "Read-only source identity metadata for historically used external apps and services.",
            "web://third-party-source-registry", tags=("third-party", "history", "source-registry"),
        ),
    )


DEFAULT_INVENTORY_PROJECTION: dict[str, Any] = {
    "skills": {"reported_count": 381, "source_class": "operator_provided_inventory"},
    "historical_skill_baseline": {"reported_count": 373, "source_class": "memory_baseline_not_current"},
    "plugins": {"reported_count": 37, "source_class": "operator_provided_inventory"},
    "apps": {"reported_count": 16, "source_class": "operator_provided_inventory"},
    "mcp_servers": {"reported_count": 8, "source_class": "operator_provided_inventory"},
}


def _frontdoor_descriptors() -> list[dict[str, Any]]:
    module_ref = "module://skill_arbiter.plugin_manifest"
    return [
        {
            "name": FRONTDOOR_TOOLS[0],
            "description": "List grouped Skill Arbiter descriptors without executing them.",
            "read_only": True,
            "source_ref": module_ref,
            "endpoint_policy": dict(ENDPOINT_POLICY),
            "input_schema": {
                "type": "object",
                "properties": {"group": {"type": "string", "enum": list(GROUPS)}, "include_quarantined": {"type": "boolean"}},
                "additionalProperties": False,
            },
        },
        {
            "name": FRONTDOOR_TOOLS[1],
            "description": "Describe one source-hash-bound descriptor without executing it.",
            "read_only": True,
            "source_ref": module_ref,
            "endpoint_policy": dict(ENDPOINT_POLICY),
            "input_schema": {
                "type": "object",
                "required": ["descriptor_id"],
                "properties": {"descriptor_id": {"type": "string"}},
                "additionalProperties": False,
            },
        },
        {
            "name": FRONTDOOR_TOOLS[2],
            "description": "Return a read-only invocation plan; never launches or mutates a source.",
            "read_only": True,
            "source_ref": module_ref,
            "endpoint_policy": dict(ENDPOINT_POLICY),
            "input_schema": {
                "type": "object",
                "required": ["descriptor_id", "action"],
                "properties": {"descriptor_id": {"type": "string"}, "action": {"type": "string", "enum": list(READ_ONLY_ACTIONS)}, "arguments": {"type": "object"}},
                "additionalProperties": False,
            },
        },
    ]


def build_plugin_manifest(
    *,
    descriptors: Iterable[Mapping[str, Any] | DescriptorSpec] | None = None,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
    quarantine_state: Mapping[str, Any] | None = None,
    inventory_projection: Mapping[str, Any] | None = None,
    include_local_paths: bool = False,
) -> dict[str, Any]:
    """Build a deterministic full plugin manifest projection."""

    descriptor_rows = project_descriptors(
        descriptors if descriptors is not None else _default_descriptor_specs(),
        source_resolver=source_resolver,
        quarantine_state=quarantine_state,
        include_local_paths=include_local_paths,
    )
    frontdoors = _frontdoor_descriptors()
    for frontdoor in frontdoors:
        frontdoor["source_sha256"] = _reference_hash(str(frontdoor["source_ref"]))
        frontdoor["source_hash_basis"] = "reference"
    inventory_source = inventory_projection or DEFAULT_INVENTORY_PROJECTION
    if not isinstance(inventory_source, Mapping):
        raise PluginManifestError("inventory_projection must be an object")
    body: dict[str, Any] = {
        "schema": PLUGIN_SCHEMA,
        # Standard Codex plugin fields are kept alongside the STARFRAME
        # projection fields so this object can be adapted to plugin.json
        # without inventing a second identity or source of truth.
        "name": PLUGIN_ID,
        "plugin_id": PLUGIN_ID,
        "version": PLUGIN_VERSION,
        "display_name": "Skill Arbiter",
        "description": "Read-only catalog and provenance frontdoors for the private Skill Arbiter capability surface.",
        "author": {"name": "grtninja", "url": "https://github.com/grtninja"},
        "homepage": "https://github.com/grtninja/skill-arbiter",
        "repository": "https://github.com/grtninja/skill-arbiter",
        "license": "MIT",
        "keywords": ["skill-governance", "provenance", "catalog", "read-only"],
        "skills": "./skill-candidates/",
        "interface": {
            "displayName": "Skill Arbiter",
            "shortDescription": "Read-only skill and source catalog frontdoors.",
            "longDescription": "Source-hash-bound, quarantine-aware metadata for the private Skill Arbiter capability surface.",
            "developerName": "grtninja",
            "category": "Developer Tools",
            "capabilities": ["Interactive", "Read"],
            "websiteURL": "https://github.com/grtninja/skill-arbiter",
        },
        "read_only": True,
        "quarantine_aware": True,
        "quarantine_override": "ALWAYS_BLOCK",
        "always_block_codes": list(ALWAYS_BLOCK_CODES),
        "endpoint_policy": dict(ENDPOINT_POLICY),
        "groups": list(GROUPS),
        "frontdoors": frontdoors,
        "frontdoor_aliases": {
            STARFRAME_FRONTDOOR_TOOLS[index]: FRONTDOOR_TOOLS[index]
            for index in range(len(FRONTDOOR_TOOLS))
        },
        "descriptors": descriptor_rows,
        "inventory_projection": _redact_public_value(
            inventory_source,
            depth=0,
            max_bytes=MAX_DESCRIPTION_LEN,
        ),
        "source_scope": {
            "local_first": True,
            "external_connectivity_claimed": False,
            "included_classes": [
                "Microsoft Learn",
                "OpenAI developer docs",
                "third-party repositories on G:",
                "approved local system-drive roots",
                "Hugging Face",
                "OpenClaw / NemoClaw",
                "GitHub tools",
                "ComfyUI / STARFRAME Media Workbench",
                "historically used third-party apps",
            ],
        },
        "public_private_boundary": {
            "private_authoring_source": True,
            "public_export_requires_review": True,
            "absolute_local_paths_omitted": True,
        },
    }
    descriptor_digest = _sha256_bytes(_canonical_json(descriptor_rows))
    manifest_digest = _sha256_bytes(_canonical_json(body))
    body["integrity"] = {
        "schema": INTEGRITY_SCHEMA,
        "manifest_sha256": manifest_digest,
        "descriptor_catalog_sha256": descriptor_digest,
    }
    return body


def _manifest_body(manifest: Mapping[str, Any]) -> dict[str, Any]:
    body = dict(manifest)
    body.pop("integrity", None)
    return body


def validate_plugin_manifest(
    manifest: Mapping[str, Any],
    *,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
) -> dict[str, Any]:
    """Validate schema, hashes, grouping, and read-only/quarantine invariants."""

    errors: list[str] = []
    if manifest.get("schema") != PLUGIN_SCHEMA:
        errors.append("plugin_schema_invalid")
    if manifest.get("plugin_id") != PLUGIN_ID:
        errors.append("plugin_id_invalid")
    if manifest.get("name") != PLUGIN_ID:
        errors.append("plugin_name_invalid")
    if manifest.get("read_only") is not True:
        errors.append("plugin_not_read_only")
    if manifest.get("quarantine_aware") is not True:
        errors.append("plugin_not_quarantine_aware")
    if manifest.get("quarantine_override") != "ALWAYS_BLOCK":
        errors.append("quarantine_override_invalid")
    if tuple(manifest.get("always_block_codes") or ()) != ALWAYS_BLOCK_CODES:
        errors.append("always_block_codes_invalid")
    if manifest.get("endpoint_policy") != ENDPOINT_POLICY:
        errors.append("endpoint_policy_invalid")
    if tuple(manifest.get("groups") or ()) != GROUPS:
        errors.append("groups_invalid")

    frontdoors = manifest.get("frontdoors")
    frontdoor_names = [str(item.get("name") or "") for item in frontdoors or [] if isinstance(item, Mapping)]
    if frontdoor_names != list(FRONTDOOR_TOOLS):
        errors.append("frontdoors_invalid")
    aliases = manifest.get("frontdoor_aliases")
    expected_aliases = {
        STARFRAME_FRONTDOOR_TOOLS[index]: FRONTDOOR_TOOLS[index]
        for index in range(len(FRONTDOOR_TOOLS))
    }
    if aliases != expected_aliases:
        errors.append("frontdoor_aliases_invalid")
    for row in frontdoors or []:
        if not isinstance(row, Mapping):
            errors.append("frontdoor_row_invalid")
            continue
        if row.get("read_only") is not True:
            errors.append(f"frontdoor_not_read_only:{row.get('name')}")
        if row.get("endpoint_policy") != ENDPOINT_POLICY:
            errors.append(f"frontdoor_endpoint_policy_invalid:{row.get('name')}")
        if not _SHA256_RE.fullmatch(str(row.get("source_sha256") or "")):
            errors.append(f"frontdoor_source_hash_invalid:{row.get('name')}")
        try:
            expected_frontdoor_hash = _reference_hash(_safe_source_ref(row.get("source_ref")))
            if str(row.get("source_sha256") or "").lower() != expected_frontdoor_hash:
                errors.append(f"frontdoor_source_hash_drift:{row.get('name')}")
        except PluginManifestError:
            errors.append(f"frontdoor_source_ref_invalid:{row.get('name')}")

    descriptors = manifest.get("descriptors")
    descriptor_ids: list[str] = []
    for row in descriptors or []:
        if not isinstance(row, Mapping):
            errors.append("descriptor_row_invalid")
            continue
        descriptor_id = str(row.get("descriptor_id") or "")
        descriptor_ids.append(descriptor_id)
        try:
            _coerce_descriptor(
                row,
                source_resolver=source_resolver,
                verify_source_hash=source_resolver is not None,
            )
        except PluginManifestError as exc:
            errors.append(f"descriptor_invalid:{descriptor_id}:{exc}")
        if row.get("source_hash_basis") == "file":
            if source_resolver is None:
                errors.append(f"source_hash_recompute_required:{descriptor_id}")
            elif row.get("source_available") is not True:
                errors.append(f"source_unavailable:{descriptor_id}")
        elif row.get("source_hash_basis") != "reference":
            errors.append(f"source_hash_basis_invalid:{descriptor_id}")
        if not isinstance(row.get("source_available"), bool):
            errors.append(f"source_availability_missing:{descriptor_id}")
        if row.get("quarantine_state") not in {"clear", "quarantined", "invalid"}:
            errors.append(f"descriptor_quarantine_state_invalid:{descriptor_id}")
        if row.get("quarantine_state") in {"quarantined", "invalid"} and row.get("invoke_allowed") is not False:
            errors.append(f"blocked_descriptor_invokable:{descriptor_id}")
        if row.get("quarantine_state") in {"quarantined", "invalid"} and row.get("always_block") is not True:
            errors.append(f"blocked_descriptor_override_missing:{descriptor_id}")
        if row.get("quarantine_state") == "clear" and row.get("invoke_allowed") is not True:
            errors.append(f"clear_descriptor_not_invokable:{descriptor_id}")
        if row.get("quarantine_state") == "clear" and row.get("always_block") is not False:
            errors.append(f"clear_descriptor_override_invalid:{descriptor_id}")
    if len(descriptor_ids) != len(set(descriptor_ids)):
        errors.append("descriptor_ids_duplicate")

    integrity = manifest.get("integrity") if isinstance(manifest.get("integrity"), Mapping) else {}
    if integrity.get("schema") != INTEGRITY_SCHEMA:
        errors.append("integrity_schema_invalid")
    expected_manifest_hash = str(integrity.get("manifest_sha256") or "")
    expected_descriptor_hash = str(integrity.get("descriptor_catalog_sha256") or "")
    if not _SHA256_RE.fullmatch(expected_manifest_hash):
        errors.append("manifest_hash_invalid")
    elif expected_manifest_hash != _sha256_bytes(_canonical_json(_manifest_body(manifest))):
        errors.append("manifest_hash_drift")
    descriptor_rows = manifest.get("descriptors") if isinstance(manifest.get("descriptors"), list) else []
    if not _SHA256_RE.fullmatch(expected_descriptor_hash):
        errors.append("descriptor_catalog_hash_invalid")
    elif expected_descriptor_hash != _sha256_bytes(_canonical_json(descriptor_rows)):
        errors.append("descriptor_catalog_hash_drift")

    return {
        "schema": "starframe.skill_arbiter.plugin_manifest_validation.v1",
        "plugin_id": manifest.get("plugin_id", ""),
        "descriptor_count": len(descriptor_ids),
        "frontdoor_count": len(frontdoor_names),
        "errors": sorted(set(errors)),
        "ok": not errors,
    }


def _public_descriptor_row(row: Mapping[str, Any]) -> dict[str, Any]:
    allowed_fields = (
        "schema",
        "descriptor_id",
        "display_name",
        "group",
        "description",
        "source_ref",
        "source_sha256",
        "source_hash_basis",
        "source_available",
        "read_only",
        "quarantine_key",
        "read_only_actions",
        "tags",
        "metadata",
        "quarantine_state",
        "invoke_allowed",
        "always_block",
        "quarantine_reason",
    )
    projected = {field: row[field] for field in allowed_fields if field in row}
    projected["metadata"] = _redact_public_value(projected.get("metadata") or {}, depth=0, max_bytes=MAX_DESCRIPTION_LEN)
    projected["display_name"] = str(projected.get("display_name") or "")[:MAX_DISPLAY_NAME_LEN]
    projected["description"] = str(projected.get("description") or "")[:MAX_DESCRIPTION_LEN]
    projected["source_ref"] = str(projected.get("source_ref") or "")[:MAX_SOURCE_REF_LEN]
    return projected


def _page_slice(rows: list[dict[str, Any]], *, page: int, page_size: int) -> tuple[list[dict[str, Any]], bool]:
    start = (page - 1) * page_size
    end = start + page_size
    return rows[start:end], end < len(rows)


def catalog_list(
    manifest: Mapping[str, Any],
    *,
    group: str | None = None,
    include_quarantined: bool = False,
    page: int = 1,
    page_size: int = MAX_PAGE_SIZE,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
) -> dict[str, Any]:
    """List descriptors through the fixed read-only catalog frontdoor."""

    validation = validate_plugin_manifest(manifest, source_resolver=source_resolver)
    if not validation["ok"]:
        raise PluginManifestError("invalid plugin manifest: " + "; ".join(validation["errors"]))
    if group is not None and group not in GROUPS:
        raise PluginManifestError(f"unsupported catalog group: {group}")
    if isinstance(page, bool) or not isinstance(page, int) or page < 1:
        raise PluginManifestError("catalog page must be a positive integer")
    if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size < 1 or page_size > MAX_PAGE_SIZE:
        raise PluginManifestError(f"catalog page_size must be between 1 and {MAX_PAGE_SIZE}")
    all_rows = [
        row
        for row in manifest.get("descriptors", [])
        if group is None or row.get("group") == group
    ]
    quarantine_rows = [row for row in all_rows if row.get("quarantine_state") != "clear"]
    visible_rows = all_rows if include_quarantined else [row for row in all_rows if row.get("quarantine_state") == "clear"]
    rows, has_more = _page_slice(visible_rows, page=page, page_size=page_size)
    quarantine_page, quarantine_has_more = _page_slice(quarantine_rows, page=page, page_size=page_size)
    return {
        "schema": CATALOG_SCHEMA,
        "plugin_id": PLUGIN_ID,
        "frontdoor": FRONTDOOR_TOOLS[0],
        "read_only": True,
        "quarantine_override": "ALWAYS_BLOCK",
        "manifest_sha256": manifest["integrity"]["manifest_sha256"],
        "group": group or "all",
        "include_quarantined": include_quarantined,
        "page": page,
        "page_size": page_size,
        "total": len(all_rows),
        "visible_total": len(visible_rows),
        "quarantined_total": len(quarantine_rows),
        "has_more": has_more,
        "next_page": page + 1 if has_more else None,
        "descriptors": [_public_descriptor_row(row) for row in rows],
        "quarantined_descriptors": [
            {
                "descriptor_id": row.get("descriptor_id"),
                "group": row.get("group"),
                "quarantine_state": row.get("quarantine_state"),
                "quarantine_reason": row.get("quarantine_reason", ""),
            }
            for row in quarantine_page
        ],
        "quarantine_has_more": quarantine_has_more,
    }


def catalog_describe(
    manifest: Mapping[str, Any],
    descriptor_id: str,
    *,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
) -> dict[str, Any]:
    """Describe one descriptor through the fixed read-only catalog frontdoor."""

    catalog_list(manifest, include_quarantined=True, source_resolver=source_resolver)
    wanted = str(descriptor_id or "").strip()
    for row in manifest.get("descriptors", []):
        if row.get("descriptor_id") == wanted:
            return {
                "schema": CATALOG_SCHEMA,
                "plugin_id": PLUGIN_ID,
                "frontdoor": FRONTDOOR_TOOLS[1],
                "read_only": True,
                "quarantine_override": "ALWAYS_BLOCK",
                "descriptor": _public_descriptor_row(row),
            }
    raise DescriptorNotFound(f"unknown descriptor: {wanted}")


def catalog_invoke(
    manifest: Mapping[str, Any],
    descriptor_id: str,
    action: str,
    arguments: Mapping[str, Any] | None = None,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
) -> dict[str, Any]:
    """Return a read-only invocation plan; never execute or launch anything."""

    catalog_list(manifest, include_quarantined=True, source_resolver=source_resolver)
    described = catalog_describe(manifest, descriptor_id, source_resolver=source_resolver)
    descriptor = described["descriptor"]
    action = str(action or "").strip()
    if action not in descriptor.get("read_only_actions", READ_ONLY_ACTIONS):
        return {
            "schema": CATALOG_SCHEMA,
            "plugin_id": PLUGIN_ID,
            "frontdoor": FRONTDOOR_TOOLS[2],
            "read_only": True,
            "quarantine_override": "ALWAYS_BLOCK",
            "status": "blocked",
            "reason": "unsupported_read_only_action",
            "execution": "not_started",
            "descriptor_id": descriptor_id,
            "action": action,
        }
    if descriptor.get("quarantine_state") == "quarantined" or descriptor.get("invoke_allowed") is not True:
        blocked_reason = "quarantine_state_invalid" if descriptor.get("quarantine_state") == "invalid" else "descriptor_quarantined"
        return {
            "schema": CATALOG_SCHEMA,
            "plugin_id": PLUGIN_ID,
            "frontdoor": FRONTDOOR_TOOLS[2],
            "read_only": True,
            "quarantine_override": "ALWAYS_BLOCK",
            "status": "blocked",
            "reason": blocked_reason,
            "execution": "not_started",
            "descriptor_id": descriptor_id,
            "action": action,
        }
    bounded_arguments, argument_error = _bounded_arguments(arguments)
    if argument_error is not None or bounded_arguments is None:
        return {
            "schema": CATALOG_SCHEMA,
            "plugin_id": PLUGIN_ID,
            "frontdoor": FRONTDOOR_TOOLS[2],
            "read_only": True,
            "quarantine_override": "ALWAYS_BLOCK",
            "status": "blocked",
            "reason": argument_error or "arguments_invalid",
            "execution": "not_started",
            "descriptor_id": descriptor_id,
            "action": action,
        }
    argument_digest = _sha256_bytes(_canonical_json(bounded_arguments))
    return {
        "schema": CATALOG_SCHEMA,
        "plugin_id": PLUGIN_ID,
        "frontdoor": FRONTDOOR_TOOLS[2],
        "read_only": True,
        "quarantine_override": "ALWAYS_BLOCK",
        "status": "accepted",
        "execution": "not_started",
        "descriptor_id": descriptor_id,
        "action": action,
        "arguments_sha256": argument_digest,
        "source_sha256": descriptor["source_sha256"],
        "note": "Read-only frontdoor returned a plan; no runtime, network, or filesystem mutation was performed.",
    }


# Transport adapters may use either the explicit catalog names or these
# concise manifest-facing aliases; both remain pure/read-only.
build_manifest = build_plugin_manifest
validate_manifest = validate_plugin_manifest
list_frontdoor = catalog_list
describe_frontdoor = catalog_describe
invoke_frontdoor = catalog_invoke


def frontdoor_call(
    manifest: Mapping[str, Any],
    tool_name: str,
    arguments: Mapping[str, Any] | None = None,
    *,
    source_resolver: Callable[[DescriptorSpec], Path | None] | None = None,
) -> dict[str, Any]:
    """Dispatch either canonical or STARFRAME alias names without side effects."""

    canonical = str(tool_name or "").strip()
    aliases = manifest.get("frontdoor_aliases") if isinstance(manifest.get("frontdoor_aliases"), Mapping) else {}
    canonical = str(aliases.get(canonical) or canonical)
    if canonical == FRONTDOOR_TOOLS[0]:
        group = arguments.get("group") if isinstance(arguments, Mapping) else None
        include = bool(arguments.get("include_quarantined")) if isinstance(arguments, Mapping) else False
        page = arguments.get("page", 1) if isinstance(arguments, Mapping) else 1
        page_size = arguments.get("page_size", MAX_PAGE_SIZE) if isinstance(arguments, Mapping) else MAX_PAGE_SIZE
        return catalog_list(
            manifest,
            group=group,
            include_quarantined=include,
            page=page,
            page_size=page_size,
            source_resolver=source_resolver,
        )
    if canonical == FRONTDOOR_TOOLS[1]:
        descriptor_id = arguments.get("descriptor_id") if isinstance(arguments, Mapping) else ""
        return catalog_describe(manifest, str(descriptor_id or ""), source_resolver=source_resolver)
    if canonical == FRONTDOOR_TOOLS[2]:
        if not isinstance(arguments, Mapping):
            return {"status": "blocked", "reason": "arguments_must_be_an_object", "execution": "not_started"}
        if "arguments" in arguments and not isinstance(arguments["arguments"], Mapping):
            return {"status": "blocked", "reason": "arguments_must_be_an_object", "execution": "not_started"}
        return catalog_invoke(
            manifest,
            str(arguments.get("descriptor_id") or ""),
            str(arguments.get("action") or ""),
            arguments.get("arguments"),
            source_resolver=source_resolver,
        )
    raise PluginManifestError("unknown catalog frontdoor")


__all__ = [
    "ALWAYS_BLOCK_CODES",
    "CATALOG_SCHEMA",
    "DEFAULT_INVENTORY_PROJECTION",
    "DESCRIPTOR_SCHEMA",
    "DescriptorNotFound",
    "DescriptorSpec",
    "FRONTDOOR_TOOLS",
    "frontdoor_call",
    "GROUPS",
    "PLUGIN_ID",
    "PLUGIN_SCHEMA",
    "PluginManifestError",
    "STARFRAME_FRONTDOOR_TOOLS",
    "build_plugin_manifest",
    "build_manifest",
    "catalog_describe",
    "catalog_invoke",
    "catalog_list",
    "describe_frontdoor",
    "invoke_frontdoor",
    "list_frontdoor",
    "project_descriptors",
    "read_quarantine_state",
    "validate_loopback_endpoint",
    "validate_manifest",
    "validate_plugin_manifest",
]
