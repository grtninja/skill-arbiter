from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_script(name: str, relative_path: str):
    path = REPO_ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


skill_chain_audit = _load_script("skill_chain_audit_contract", "scripts/skill_chain_audit.py")
skill_chain_lean_pack = _load_script("skill_chain_lean_pack_contract", "scripts/skill_chain_lean_pack.py")
skill_game = _load_script("skill_game_contract", "scripts/skill_game.py")


MANDATORY_CORE = [
    "skill-hub",
    "request-loopback-resume",
    "skill-common-sense-engineering",
    "usage-watcher",
    "skill-cost-credit-governor",
    "skill-trust-ledger",
]


class ChainContractAlignmentTests(unittest.TestCase):
    def test_base_steps_include_mandatory_governance_core(self) -> None:
        steps = skill_chain_audit.build_base_steps(multitask_present=True)
        indexes = [steps.index(name) for name in MANDATORY_CORE]
        self.assertEqual(indexes, sorted(indexes))

    def test_governance_core_lean_steps_keep_mandatory_chain(self) -> None:
        lean = skill_chain_lean_pack.build_lean_steps(
            {
                "chain_id": "governance-core",
                "steps": [
                    "skill-hub",
                    "request-loopback-resume",
                    "multitask-orchestrator",
                    "skill-common-sense-engineering",
                    "usage-watcher",
                    "skill-cost-credit-governor",
                    "skill-cold-start-warm-path-optimizer",
                    "skill-trust-ledger",
                    "skills-cross-repo-radar",
                    "skill-auditor",
                    "skill-enforcer",
                ],
                "skills_covered": [
                    "skills-cross-repo-radar",
                    "skill-auditor",
                    "skill-enforcer",
                ],
            },
            max_domain_skills=4,
        )
        for name in MANDATORY_CORE:
            self.assertIn(name, lean)

    def test_skill_game_default_required_skills_include_resume_and_trust(self) -> None:
        self.assertIn("request-loopback-resume", skill_game.DEFAULT_REQUIRED_SKILLS)
        self.assertIn("skill-trust-ledger", skill_game.DEFAULT_REQUIRED_SKILLS)


if __name__ == "__main__":
    unittest.main()
