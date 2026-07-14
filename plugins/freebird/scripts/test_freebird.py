import json
import unittest
from pathlib import Path

import freebird


class ParseResetTest(unittest.TestCase):
    def test_parses_reset_epoch_from_limit_message(self):
        text = "Claude AI usage limit reached|1751500000"
        self.assertEqual(freebird.parse_reset_epoch(text), 1751500000)

    def test_returns_none_when_no_limit_hit(self):
        self.assertIsNone(freebird.parse_reset_epoch("run finished cleanly"))


class BuildCommandTest(unittest.TestCase):
    SETTINGS = "/tmp/freebird-settings.json"

    def test_first_command_uses_profile_and_skill_prompt(self):
        cmd = freebird.build_command("add feature x", resume=False, settings=self.SETTINGS)
        self.assertEqual(cmd[0], "claude")
        self.assertIn("--settings", cmd)
        self.assertIn(self.SETTINGS, cmd)
        self.assertNotIn("-c", cmd)
        prompt = cmd[cmd.index("-p") + 1]
        self.assertIn("freebird", prompt)
        self.assertIn("add feature x", prompt)

    def test_resume_command_continues_same_session_with_profile(self):
        cmd = freebird.build_command("add feature x", resume=True, settings=self.SETTINGS)
        self.assertIn("-c", cmd)
        self.assertIn("--settings", cmd)
        self.assertIn(self.SETTINGS, cmd)


class CodexCommandTest(unittest.TestCase):
    def test_first_command_runs_headless_in_os_sandbox(self):
        cmd = freebird.build_command("add feature x", resume=False,
                                     settings="", harness="codex")
        self.assertEqual(cmd[:2], ["codex", "exec"])
        self.assertIn("--sandbox", cmd)
        self.assertIn("workspace-write", cmd)
        prompt = cmd[-1]
        self.assertIn("freebird", prompt)
        self.assertIn("add feature x", prompt)

    def test_resume_is_a_fresh_exec_continuing_from_artifacts(self):
        cmd = freebird.build_command("add feature x", resume=True,
                                     settings="", harness="codex")
        self.assertEqual(cmd[:2], ["codex", "exec"])
        prompt = cmd[-1]
        self.assertIn("HANDOFF.md", prompt)
        self.assertIn("add feature x", prompt)


class RateLimitTextTest(unittest.TestCase):
    def test_detects_generic_rate_limit_text(self):
        self.assertTrue(freebird.looks_rate_limited("Rate limit reached; try later"))
        self.assertTrue(freebird.looks_rate_limited("usage limit hit"))
        self.assertFalse(freebird.looks_rate_limited("run finished cleanly"))


class RenderSettingsTest(unittest.TestCase):
    def test_placeholder_replaced_with_absolute_guard_path(self):
        rendered = freebird.render_settings(freebird.DEFAULT_TEMPLATE, freebird.GUARD)
        self.assertNotIn(freebird.GUARD_PLACEHOLDER, rendered)
        self.assertIn(str(freebird.GUARD), rendered)
        self.assertTrue(freebird.GUARD.is_absolute())

    def test_rendered_settings_is_valid_json_with_the_guard_in_the_hook(self):
        rendered = freebird.render_settings(freebird.DEFAULT_TEMPLATE, freebird.GUARD)
        data = json.loads(rendered)
        hook_cmd = data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertIn(str(freebird.GUARD), hook_cmd)
        self.assertNotIn(freebird.GUARD_PLACEHOLDER, hook_cmd)

    def test_guard_is_co_located_with_launcher(self):
        self.assertEqual(freebird.GUARD.parent, Path(__file__).resolve().parent)
        self.assertEqual(freebird.GUARD.name, "freebird_guard.py")


class PrintSettingsTest(unittest.TestCase):
    def test_print_settings_exits_zero(self):
        rc = freebird.main(["--print-settings", "some request"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
