import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from proactive_coding_orchestrator.planner import discover, plan


AGENTS = [{"id": "codex", "installed": True}, {"id": "agy", "installed": True},
          {"id": "claude", "installed": False}]


def result(agent, success, ms=100):
    return dict(agent=agent, stage="diagnose", success=success, duration_ms=ms)


class PlannerTests(unittest.TestCase):
    def test_discovery_ignores_relative_paths_and_never_starts_a_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ["agy", "cursor-agent"]:
                file = Path(tmp) / (name + ".exe" if os.name == "nt" else name)
                file.touch(mode=0o755)
            with patch.dict(os.environ, {"PATH": os.pathsep.join([".", tmp])}), \
                    patch("subprocess.Popen", side_effect=AssertionError):
                rows = discover()
        self.assertEqual({a["id"] for a in rows if a["installed"]}, {"agy", "cursor"})
        self.assertTrue({"gemini", "claude", "opencode", "copilot", "aider", "codex"}
                        <= {a["id"] for a in rows})
        self.assertTrue(all(set(a) == {"id", "label", "installed"} for a in rows))

    def test_missing_agents_do_not_prevent_preview_or_imply_authorization(self):
        for kind, ids in [("ci", ["analyze", "diagnose", "verify"]),
                          ("review", ["review", "draft"]),
                          ("task", ["plan", "implement", "verify"])]:
            stages = plan(kind, "dynamic", [], {}, [])
            self.assertEqual([s["id"] for s in stages], ids)
            for s in stages:
                self.assertIsNone(s["agent"])
                self.assertFalse(s["installed"])
                self.assertTrue(s["requires_approval"])

    def test_dynamic_uses_per_stage_success_first_then_speed_and_excludes_missing(self):
        history = [result("codex", False, 1), result("agy", True), result("claude", True, 1)]
        stages = plan("ci", "dynamic", AGENTS, {}, history)
        self.assertEqual([s["agent"] for s in stages], ["codex", "agy", "codex"])
        self.assertIn("1/1", stages[1]["reason"])
        history[0] = result("codex", True, 200)
        self.assertEqual(plan("ci", "dynamic", AGENTS, {}, history)[1]["agent"], "agy")
        self.assertEqual(plan("ci", "template", AGENTS, {}, history)[1]["agent"], "codex")

    def test_custom_allows_a_missing_agent_but_labels_it(self):
        choice = {"agent": "claude", "model": "vendor/model:1.0", "effort": "high"}
        review, draft = plan("review", "custom", AGENTS, {"review": choice}, [])
        self.assertFalse(review["installed"])
        self.assertTrue(review["requires_approval"])
        self.assertEqual({k: review[k] for k in choice}, choice)
        self.assertEqual(draft["agent"], "codex")

    def test_rejects_unknown_or_unsafe_overrides(self):
        for overrides in [{"post": {}}, {"review": {"command": "git push"}},
                          {"review": {"model": "--dangerous"}}, {"review": {"agent": "shell"}},
                          {"review": {"effort": "unlimited"}}, {"review": {"agent": []}},
                          {"review": None}, []]:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                plan("review", "custom", AGENTS, overrides, [])
        for kind, mode in [("post", "custom"), ("ci", "automatic"), ("review", "template")]:
            with self.assertRaises(ValueError):
                plan(kind, mode, AGENTS, {"review": {"agent": "agy"}}, [])
