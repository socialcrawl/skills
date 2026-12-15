"""The published skill covers the backend UPGRADE-LOG contract row API-582:
TikTok video rows carry `post.ext.whatsapp_share_count`, TikTok's count of
shares to WhatsApp, on eight endpoints, and not on `tiktok/post`. Deployed
12/12/2026 (backend commit 433f8e879, production 36f701107); 95 platforms /
837 endpoints, registry fingerprint unchanged (a new response field).

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a whole sentence.
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import read, ref

FIRST, LAST = 582, 582

NOT_SKILL_SURFACE: dict[str, str] = {}

# Not in this sync. Each stays open in the backend log with this reason.
OPEN: dict[str, str] = {}

ENDPOINTS = (
    "tiktok/search",
    "tiktok/search/top",
    "tiktok/search/hashtag",
    "tiktok/profile/videos",
    "tiktok/playlist/videos",
    "tiktok/user/liked",
    "tiktok/location/posts",
    "tiktok/effect/videos",
)


def contract_tests() -> set[str]:
    ids: set[str] = set()
    for obj in globals().values():
        if isinstance(obj, type) and issubclass(obj, unittest.TestCase):
            for name in dir(obj):
                for m in re.finditer(r"api_((?:\d{3}_?)+)", name):
                    for n in re.findall(r"\d{3}", m.group(1)):
                        ids.add(f"API-{n}")
    return ids


class EveryRowIsAccountedFor(unittest.TestCase):
    def test_each_id_is_tested_excused_or_open(self) -> None:
        tested = contract_tests()
        ids = {f"API-{n}" for n in range(FIRST, LAST + 1)}
        missing = sorted(i for i in ids if i not in tested and i not in NOT_SKILL_SURFACE and i not in OPEN)
        self.assertEqual(missing, [])


class Rows(unittest.TestCase):
    def test_api_582_tiktok_rows_carry_the_whatsapp_share_count(self) -> None:
        schema = ref("schemas/PostList.md")
        line = next((l for l in schema.splitlines() if "`post.ext.whatsapp_share_count`" in l), "")
        self.assertTrue(line, "PostList.md has no row for post.ext.whatsapp_share_count")
        self.assertIn("WhatsApp", line)
        self.assertIn("engagement.shares", line)
        for endpoint in ENDPOINTS:
            with self.subTest(endpoint=endpoint):
                self.assertIn(f"/v1/{endpoint}", line)
        # Not claimed for the single video lookup.
        self.assertNotIn("/v1/tiktok/post`", line)
        for asset in ("assets/socialcrawl-types.ts", "assets/socialcrawl_types.py"):
            with self.subTest(asset=asset):
                self.assertIn("whatsapp_share_count", read(asset))


if __name__ == "__main__":
    unittest.main()
