"""The repository is installable from every channel the README names.

- Claude Code plugin marketplace: `/plugin marketplace add socialcrawl/skills`
  then `/plugin install socialcrawl@socialcrawl`. The marketplace and the
  plugin share the repo root (`"source": "./"`), and the plugin's skill is
  found by the default `skills/` scan at `skills/socialcrawl/SKILL.md`.
  Neither manifest sets `version`, so a git-hosted install tracks the commit
  SHA and every push reaches `/plugin marketplace update` without a bump.
- skills.sh / `npx skills`, OpenSkills and git clones read the same folders.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
PLUGIN_SKILL = ROOT / "skills" / "socialcrawl" / "SKILL.md"
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class ClaudeCodeMarketplace(unittest.TestCase):
    def test_marketplace_manifest_lists_the_plugin_at_the_repo_root(self) -> None:
        self.assertTrue(MARKETPLACE.is_file(), ".claude-plugin/marketplace.json is missing")
        m = load(MARKETPLACE)
        self.assertEqual(m["name"], "socialcrawl")
        self.assertTrue(m["owner"]["name"])
        self.assertTrue(m.get("description"))
        self.assertEqual(len(m["plugins"]), 1)
        entry = m["plugins"][0]
        self.assertEqual(entry["name"], "socialcrawl")
        self.assertEqual(entry["source"], "./")
        self.assertTrue(entry.get("description"))

    def test_plugin_manifest_is_valid_and_unversioned(self) -> None:
        self.assertTrue(PLUGIN.is_file(), ".claude-plugin/plugin.json is missing")
        p = load(PLUGIN)
        self.assertRegex(p["name"], NAME)
        self.assertEqual(p["name"], load(MARKETPLACE)["plugins"][0]["name"])
        self.assertTrue(p.get("description"))
        self.assertEqual(p.get("license"), "MIT")
        # A version string freezes users on it until it is bumped; without one
        # a git-hosted plugin is versioned by commit and every push ships.
        self.assertNotIn("version", p)
        self.assertNotIn("version", load(MARKETPLACE)["plugins"][0])

    def test_plugin_skill_is_the_canonical_skill(self) -> None:
        self.assertTrue(PLUGIN_SKILL.is_file())
        canonical = ROOT / ".agents" / "skills" / "socialcrawl" / "SKILL.md"
        self.assertEqual(PLUGIN_SKILL.read_bytes(), canonical.read_bytes())
        front = PLUGIN_SKILL.read_text(encoding="utf-8").split("---", 2)[1]
        self.assertRegex(front, r"(?m)^name: socialcrawl$")
        self.assertRegex(front, r"(?m)^description: \S")


class ReadmeNamesEveryChannel(unittest.TestCase):
    def setUp(self) -> None:
        self.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_plugin_install_commands(self) -> None:
        self.assertIn("/plugin marketplace add socialcrawl/skills", self.readme)
        self.assertIn("/plugin install socialcrawl@socialcrawl", self.readme)

    def test_plugin_updates_reach_users_by_themselves(self) -> None:
        self.assertIn("claude plugin update socialcrawl@socialcrawl", self.readme)
        block = re.search(r"```json\n(\{\n  \"extraKnownMarketplaces\".*?)\n```", self.readme, flags=re.S)
        self.assertIsNotNone(block, "README is missing the team auto-update settings snippet")
        settings = json.loads(block.group(1))
        entry = settings["extraKnownMarketplaces"][load(MARKETPLACE)["name"]]
        self.assertEqual(entry["source"], {"source": "github", "repo": "socialcrawl/skills"})
        self.assertIs(entry["autoUpdate"], True)
        plugin = f"{load(PLUGIN)['name']}@{load(MARKETPLACE)['name']}"
        self.assertIs(settings["enabledPlugins"][plugin], True)

    def test_other_installers(self) -> None:
        self.assertIn("npx skills add socialcrawl/skills", self.readme)
        self.assertIn("npx openskills install socialcrawl/skills", self.readme)


if __name__ == "__main__":
    unittest.main()
