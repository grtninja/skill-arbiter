import unittest

from scripts import skill_census_mcp


class SkillCensusMcpTests(unittest.TestCase):
    def test_tool_surface_separates_validation_import_and_analytics(self):
        tools = skill_census_mcp.tool_list()
        names = {tool["name"] for tool in tools}
        self.assertEqual(
            names,
            {
                "skill_census_validate_receipt",
                "skill_census_import_receipt",
                "skill_census_analytics",
            },
        )
        read_only = {
            tool["name"]: tool["annotations"]["readOnlyHint"] for tool in tools
        }
        self.assertTrue(read_only["skill_census_validate_receipt"])
        self.assertTrue(read_only["skill_census_analytics"])
        self.assertFalse(read_only["skill_census_import_receipt"])
        imported = next(
            tool for tool in tools if tool["name"] == "skill_census_import_receipt"
        )
        self.assertTrue(imported["annotations"]["idempotentHint"])

    def test_initialize_and_tools_list_use_supported_mcp_shapes(self):
        initialized = skill_census_mcp.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2026-07-28"},
            }
        )
        self.assertEqual(
            initialized["result"]["serverInfo"]["name"],
            "skill-arbiter-census",
        )
        listed = skill_census_mcp.handle_message(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
        )
        self.assertEqual(len(listed["result"]["tools"]), 3)


if __name__ == "__main__":
    unittest.main()
