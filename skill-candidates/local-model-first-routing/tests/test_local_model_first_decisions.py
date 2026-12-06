import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("route", ROOT / "scripts" / "decide_local_route.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class DecisionFixtures(unittest.TestCase):
    def test_legacy_fixtures_remain_classified_without_production_behavior(self):
        for case in json.loads((ROOT / "references" / "decision-fixtures.json").read_text(encoding="utf-8")):
            with self.subTest(case=case["id"]):
                case["backward_compat_fixture"] = True
                case["operator_intent_verified"] = True
                result = m.decide(case)
                self.assertEqual("local_first" if result["selected_route_family"] == "local" else "hosted", case["local_result"])
                self.assertTrue(result["operator_intent_verified"])

    def test_selected_local_model_is_preserved_when_low_vram_blocks_execution(self):
        case = {
            "task_class": "bounded_qc",
            "operator_intent_verified": True,
            "tool_compatible": True,
            "windows_root_ready": True,
            "model_resident": False,
            "gpu_resource_lease": False,
            "continuity_suitable": True,
            "vram_margin_sufficient": False,
            "current_load_compatible": False,
            "operator_selection": {
                "model_id": "operator-local-large", "route": "http://127.0.0.1:9000/v1",
                "route_family": "local", "requested_tier": "admitted_local_worker",
                "reasoning_effort": "high", "workstation_mode": "low-vram",
            },
        }
        result = m.decide(case)
        self.assertEqual(result["selected_model"], "operator-local-large")
        self.assertEqual(result["selected_route_state"], "selected_route_blocked")
        self.assertIn("model_resident", result["selected_route_blockers"])
        self.assertIn("workstation_mode_low-vram_requires_resource_review", result["selected_route_blockers"])
        self.assertEqual(result["fallback_order"], [])

    def test_selected_hosted_remote_is_preserved_without_local_substitution(self):
        case = {
            "task_class": "review", "operator_intent_verified": True,
            "hosted_capabilities_compatible": True,
            "operator_selection": {
                "model_id": "operator-hosted-remote", "route": "hosted://remote",
                "route_family": "hosted", "requested_tier": "operator_selected_remote",
                "reasoning_effort": "high", "workstation_mode": "gaming-safe",
            },
        }
        result = m.decide(case)
        self.assertEqual(result["selected_model"], "operator-hosted-remote")
        self.assertEqual(result["selected_route_state"], "selected_route_ready")

    def test_missing_local_evidence_fails_closed(self):
        case = {
            "task_class": "bounded_qc",
            "operator_intent_verified": True,
            "operator_selection": {
                "model_id": "operator-local", "route": "local://worker",
                "route_family": "local", "requested_tier": "admitted_local_worker",
                "reasoning_effort": "high", "workstation_mode": "active-work",
            },
        }
        result = m.decide(case)
        self.assertEqual(result["selected_route_state"], "selected_route_blocked")
        self.assertEqual(set(result["selected_route_blockers"]), set(m.LOCAL_FIELDS))

    def test_truthy_string_local_evidence_is_malformed_and_blocked(self):
        case = {
            "task_class": "bounded_qc",
            "operator_intent_verified": True,
            **{field: True for field in m.LOCAL_FIELDS},
            "model_resident": "false",
            "operator_selection": {
                "model_id": "operator-local", "route": "local://worker",
                "route_family": "local", "requested_tier": "admitted_local_worker",
                "reasoning_effort": "high", "workstation_mode": "active-work",
            },
        }
        result = m.decide(case)
        self.assertEqual(result["selected_route_state"], "selected_route_blocked")
        self.assertIn("model_resident", result["selected_route_blockers"])

    def test_hosted_capability_evidence_must_be_explicit_true(self):
        case = {
            "task_class": "review", "operator_intent_verified": True,
            "operator_selection": {
                "model_id": "remote", "route": "hosted://remote", "route_family": "hosted",
                "requested_tier": "operator_selected_remote", "reasoning_effort": "high",
                "workstation_mode": "active-work",
            },
        }
        self.assertEqual(m.decide(case)["selected_route_state"], "selected_route_blocked")
        case["hosted_capabilities_compatible"] = "true"
        self.assertEqual(m.decide(case)["selected_route_state"], "selected_route_blocked")

    def test_production_route_requires_operator_selection(self):
        with self.assertRaisesRegex(m.LocalRoutePolicyError, "operator_selection"):
            m.decide({"task_class": "inventory", "operator_intent_verified": True})

    def test_operator_intent_requires_literal_true(self):
        base = {
            "task_class": "review",
            "hosted_capabilities_compatible": True,
            "operator_selection": {
                "model_id": "remote", "route": "hosted://remote", "route_family": "hosted",
                "requested_tier": "operator_selected_remote", "reasoning_effort": "high",
                "workstation_mode": "active-work",
            },
        }
        for value in (None, False, "true", 1):
            case = dict(base)
            if value is not None:
                case["operator_intent_verified"] = value
            with self.subTest(value=value), self.assertRaisesRegex(
                m.LocalRoutePolicyError, "operator intent"
            ):
                m.decide(case)
        base["operator_intent_verified"] = True
        self.assertEqual(m.decide(base)["selected_route_state"], "selected_route_ready")


if __name__ == "__main__":
    unittest.main()
