#!/usr/bin/env python3
"""Arbitrate Codex skills once per normalized skill name."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

try:
    from . import arbitrate_skills_legacy as _legacy
except ImportError:  # pragma: no cover - direct script execution
    _legacy_path = Path(__file__).with_name("arbitrate_skills_legacy.py")
    _legacy_spec = importlib.util.spec_from_file_location(f"{__name__}_legacy", _legacy_path)
    if _legacy_spec is None or _legacy_spec.loader is None:
        raise ImportError(f"unable to load legacy implementation from {_legacy_path}")
    _legacy = importlib.util.module_from_spec(_legacy_spec)
    sys.modules[_legacy_spec.name] = _legacy
    _legacy_spec.loader.exec_module(_legacy)


def normalize_skills(raw_skills: list[str]) -> list[str]:
    """Normalize, validate, and de-duplicate skills while preserving order."""

    skills: list[str] = []
    seen: set[str] = set()
    for skill in raw_skills:
        normalized = skill.strip()
        if not normalized:
            raise ValueError("Empty skill name is not allowed")
        _legacy.require_valid_skill_name(normalized)
        if normalized in seen:
            continue
        seen.add(normalized)
        skills.append(normalized)
    return skills


_legacy.normalize_skills = normalize_skills


class _LegacyModuleProxy(types.ModuleType):
    """Forward historical attributes and monkeypatches to the implementation."""

    def __getattr__(self, name: str):
        return getattr(_legacy, name)

    def __setattr__(self, name: str, value) -> None:
        if name.startswith("__") or name in {"_legacy", "normalize_skills"}:
            super().__setattr__(name, value)
            return
        setattr(_legacy, name, value)

    def __delattr__(self, name: str) -> None:
        if name.startswith("__") or name in {"_legacy", "normalize_skills"}:
            super().__delattr__(name)
            return
        delattr(_legacy, name)


if __name__ == "__main__":
    raise SystemExit(_legacy.main())

sys.modules[__name__].__class__ = _LegacyModuleProxy
