from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
from unittest import mock

from skill_arbiter import process_policy_db
from skill_arbiter.process_policy_db import ProcessPolicyError


class ProcessPolicyDbTests(unittest.TestCase):
    def test_default_rg_policy_allows_one_bounded_instance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            payload = process_policy_db.status(path=db_path)

        policies = {row["executable"]: row for row in payload["policies"]}
        self.assertEqual(payload["integrity"], "ok")
        self.assertEqual(policies["rg.exe"]["action"], "kill_excess")
        self.assertEqual(policies["rg.exe"]["max_instances"], 1)
        self.assertEqual(policies["rg.exe"]["max_age_seconds"], 45)

    def test_denied_subprocess_is_blocked_and_audited(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.deny_executable("bad.exe", reason="test deny", path=db_path)

            with self.assertRaises(ProcessPolicyError):
                process_policy_db.enforce_subprocess_policy(["bad.exe", "--version"], path=db_path)

            payload = process_policy_db.status(path=db_path)

        self.assertTrue(any(row["event_type"] == "subprocess_blocked" for row in payload["recent_audit"]))

    def test_denied_subprocess_checks_process_stem_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.deny_executable("python.exe", reason="test deny", path=db_path)

            with self.assertRaises(ProcessPolicyError):
                process_policy_db.enforce_subprocess_policy(["python", "--version"], path=db_path)

    def test_allow_policy_overrides_denied_subprocess_stem_alias(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.deny_executable("python", reason="test deny", path=db_path)
            process_policy_db.set_executable_limit("python.exe", action="allow", reason="operator allow", path=db_path)

            process_policy_db.enforce_subprocess_policy(["python.exe", "--version"], path=db_path)

    def test_denied_exe_alias_overrides_default_exact_policy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.status(path=db_path)
            process_policy_db.deny_executable("rg.exe", reason="operator deny", path=db_path)

            with self.assertRaises(ProcessPolicyError):
                process_policy_db.enforce_subprocess_policy(["rg", "--files"], path=db_path)

    def test_default_policy_does_not_overwrite_operator_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.set_executable_limit(
                "rg.exe",
                max_instances=3,
                max_age_seconds=120,
                reason="operator override",
                source="test",
                path=db_path,
            )

            payload = process_policy_db.status(path=db_path)

        policies = {row["executable"]: row for row in payload["policies"]}
        self.assertEqual(policies["rg.exe"]["max_instances"], 3)
        self.assertEqual(policies["rg.exe"]["max_age_seconds"], 120)
        self.assertEqual(policies["rg.exe"]["reason"], "operator override")
        self.assertEqual(policies["rg.exe"]["source"], "test")

    def test_process_policy_rejects_wildcard_executables(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"

            with self.assertRaisesRegex(ValueError, "wildcard"):
                process_policy_db.deny_executable("sql*.exe", reason="too broad", path=db_path)

            payload = process_policy_db.status(path=db_path)

        self.assertNotIn("sql*.exe", {row["executable"] for row in payload["policies"]})

    def test_effective_policy_prefers_operator_override_for_same_process_stem(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.set_executable_limit(
                "rg.exe",
                max_instances=3,
                max_age_seconds=120,
                reason="operator override",
                source="test",
                path=db_path,
            )

            policies = process_policy_db.effective_process_policies(path=db_path)

        by_stem = {process_policy_db._process_stem(row["executable"]): row for row in policies}
        self.assertEqual(by_stem["rg"]["executable"], "rg.exe")
        self.assertEqual(by_stem["rg"]["max_instances"], 3)

    def test_legacy_policy_rows_are_preserved_during_schema_upgrade(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            with process_policy_db.connect(db_path) as connection:
                connection.execute(
                    """
                    CREATE TABLE executable_policy (
                      executable TEXT PRIMARY KEY,
                      action TEXT NOT NULL,
                      enabled INTEGER NOT NULL DEFAULT 1,
                      reason TEXT NOT NULL DEFAULT '',
                      source TEXT NOT NULL DEFAULT 'legacy',
                      created_at_ms INTEGER NOT NULL,
                      updated_at_ms INTEGER NOT NULL
                    )
                    """
                )
                connection.execute(
                    """
                    INSERT INTO executable_policy(executable, action, enabled, reason, source, created_at_ms, updated_at_ms)
                    VALUES('bad.exe', 'deny', 1, 'legacy deny', 'operator', 10, 11)
                    """
                )
                connection.commit()

            payload = process_policy_db.status(path=db_path)

        policies = {row["executable"]: row for row in payload["policies"]}
        self.assertEqual(policies["bad.exe"]["action"], "deny_and_kill")
        self.assertEqual(policies["bad.exe"]["reason"], "legacy deny")
        self.assertEqual(policies["bad.exe"]["source"], "operator")

    def test_kill_excess_keeps_single_young_instance(self) -> None:
        rows = [
            {"Id": 10, "AgeSeconds": 5},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            with mock.patch.object(process_policy_db, "_is_windows", return_value=True):
                with mock.patch.object(process_policy_db, "_powershell_process_rows", return_value=rows):
                    with mock.patch.object(process_policy_db.subprocess, "run") as run_mock:
                        payload = process_policy_db.enforce_denied_processes(path=db_path)

        self.assertEqual(payload["actions"], [])
        run_mock.assert_not_called()

    def test_kill_excess_targets_extra_instances(self) -> None:
        rows = [
            {"Id": 10, "AgeSeconds": 5},
            {"Id": 11, "AgeSeconds": 7},
            {"Id": 12, "AgeSeconds": 9},
        ]
        completed = mock.Mock(returncode=0, stdout="")
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            with mock.patch.object(process_policy_db, "_is_windows", return_value=True):
                with mock.patch.object(process_policy_db, "_powershell_process_rows", return_value=rows):
                    with mock.patch.object(process_policy_db.subprocess, "run", return_value=completed) as run_mock:
                        payload = process_policy_db.enforce_denied_processes(path=db_path)

        self.assertEqual(payload["actions"][0]["executable"], "rg.exe")
        self.assertEqual(payload["actions"][0]["kill_count"], 2)
        self.assertTrue(run_mock.called)

    def test_kill_excess_preserves_young_instance_when_old_instance_exists(self) -> None:
        rows = [
            {"Id": 10, "AgeSeconds": 99},
            {"Id": 11, "AgeSeconds": 5},
        ]

        kill_rows = process_policy_db._kill_excess_rows(rows, max_instances=1, max_age_seconds=45)

        self.assertEqual([row["Id"] for row in kill_rows], [10])

    def test_kill_excess_targets_over_age_single_instance(self) -> None:
        rows = [
            {"Id": 10, "AgeSeconds": 99},
        ]
        completed = mock.Mock(returncode=0, stdout="")
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            with mock.patch.object(process_policy_db, "_is_windows", return_value=True):
                with mock.patch.object(process_policy_db, "_powershell_process_rows", return_value=rows):
                    with mock.patch.object(process_policy_db.subprocess, "run", return_value=completed):
                        payload = process_policy_db.enforce_denied_processes(path=db_path)

        self.assertEqual(payload["actions"][0]["kill_count"], 1)
        self.assertEqual(payload["actions"][0]["stop_error"], "")

    def test_enforce_denied_processes_reports_stop_timeout(self) -> None:
        rows = [
            {"Id": 10, "AgeSeconds": 99},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            with mock.patch.object(process_policy_db, "_is_windows", return_value=True):
                with mock.patch.object(process_policy_db, "_powershell_process_rows", return_value=rows):
                    with mock.patch.object(
                        process_policy_db.subprocess,
                        "run",
                        side_effect=process_policy_db.subprocess.TimeoutExpired("powershell.exe", 5),
                    ):
                        payload = process_policy_db.enforce_denied_processes(path=db_path)

        self.assertEqual(payload["actions"][0]["kill_count"], 1)
        self.assertIn("timed out", payload["actions"][0]["stop_error"])

    def test_deny_blocks_launch_without_killing_existing_processes(self) -> None:
        rows = [
            {"Id": 10, "AgeSeconds": 99},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.deny_executable("blocked.exe", action="deny", reason="block future launches", path=db_path)
            with mock.patch.object(process_policy_db, "_is_windows", return_value=True):
                with mock.patch.object(
                    process_policy_db,
                    "_powershell_process_rows",
                    side_effect=lambda executable: rows if executable == "blocked.exe" else [],
                ):
                    with mock.patch.object(process_policy_db.subprocess, "run") as run_mock:
                        payload = process_policy_db.enforce_denied_processes(path=db_path)

        self.assertEqual(payload["actions"], [])
        self.assertEqual(payload["remaining"]["blocked.exe"], 1)
        run_mock.assert_not_called()

    def test_denied_process_counts_exclude_non_denied_policies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.set_executable_limit("allowed.exe", action="allow", path=db_path)
            process_policy_db.deny_executable("blocked.exe", action="deny", reason="block future launches", path=db_path)

            counts = process_policy_db.count_denied_processes(path=db_path)

        self.assertEqual(set(counts), {"blocked.exe"})

    def test_denied_process_counts_follow_effective_stem_policy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "policy.sqlite3"
            process_policy_db.deny_executable("python", action="deny", reason="block python", path=db_path)
            process_policy_db.set_executable_limit("python.exe", action="allow", reason="operator allow", path=db_path)

            with mock.patch.object(process_policy_db, "_powershell_process_count") as count_mock:
                counts = process_policy_db.count_denied_processes(path=db_path)

        self.assertEqual(counts, {})
        count_mock.assert_not_called()

    def test_powershell_process_rows_treats_timeout_as_empty_scan(self) -> None:
        with mock.patch.object(process_policy_db, "_is_windows", return_value=True):
            with mock.patch.object(
                process_policy_db.subprocess,
                "run",
                side_effect=process_policy_db.subprocess.TimeoutExpired("powershell.exe", 5),
            ):
                rows = process_policy_db._powershell_process_rows("rg.exe")

        self.assertEqual(rows, [])

    def test_powershell_process_rows_uses_powershell_safe_quoting(self) -> None:
        completed = mock.Mock(returncode=0, stdout="")
        with mock.patch.object(process_policy_db, "_is_windows", return_value=True):
            with mock.patch.object(process_policy_db.subprocess, "run", return_value=completed) as run_mock:
                process_policy_db._powershell_process_rows("we'rd.exe")

        command = run_mock.call_args.args[0][-1]
        self.assertIn("Get-Process -Name 'we''rd'", command)


if __name__ == "__main__":
    unittest.main()
