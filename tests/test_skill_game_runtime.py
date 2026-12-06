from __future__ import annotations

import unittest

from skill_arbiter.skill_game_runtime import original_skill_levels, status_payload


class SkillGameRuntimeTests(unittest.TestCase):
    def test_original_skill_levels_are_loaded_from_progression_reference(self) -> None:
        levels = original_skill_levels()
        self.assertGreater(len(levels), 0)
        skill_arbiter_row = next((row for row in levels if row["name"] == "skill-arbiter"), None)
        self.assertIsNotNone(skill_arbiter_row)
        self.assertEqual(skill_arbiter_row["level"], 9)

    def test_status_payload_reports_original_skill_levels(self) -> None:
        payload = status_payload({"skills": [], "skill_count": 0, "incident_count": 0})
        self.assertIn("original_skill_levels", payload)
        self.assertIn("original_skill_count", payload)
        self.assertGreater(payload["original_skill_count"], 0)
        self.assertIn("agent_progression", payload)
        self.assertIn("quest_progression", payload)
        self.assertIn("priority_core_chain", payload)
        self.assertIn("priority_skill_ranking", payload)
        self.assertIn("active_participants", payload)
        self.assertIn("quest_bonus_rules", payload)
        self.assertEqual(payload["priority_core_chain"][0], "skill-hub")
        self.assertEqual(payload["priority_skill_ranking"][0]["name"], "skill-hub")
        self.assertIn("Continue", payload["active_participants"])
        self.assertEqual(payload["quest_bonus_rules"]["over_skill_threshold"], 10.0)
        self.assertEqual(payload["agent_progression"]["level"], payload["level"])


if __name__ == "__main__":
    unittest.main()
