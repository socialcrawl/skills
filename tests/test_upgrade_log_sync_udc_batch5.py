"""The published skill covers the backend UPGRADE-LOG contract rows API-440
to API-444: follow-ups to the fourth upstream-data-completeness batch,
deployed and smoked 30/11/2026 (backend commits 6c72625a0 and 00d9f442e).
No new endpoints and no registry change; 820 in all.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a sentence. What the generated sections
do not state lives in the hand-written "Endpoint Behaviour Notes".
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import section
from test_upgrade_log_sync_udc_batch4 import not_returned
from test_upgrade_log_sync_udc_wave import NoteCase, note

FIRST, LAST = 440, 444

NOT_SKILL_SURFACE: dict[str, str] = {
    # The registry text already said direct replies; the hotfix made it true.
    "API-440": "sort=likes ordering fix; the text already said direct replies",
    # A free empty page that ends the walk; no param, field or listed price.
    "API-441": "a repeated page is free and ends the walk; nothing to learn",
}

# The lanes whose own section now says what [] and null mean (API-444).
SPONSOR_TAG_SECTIONS = (
    "instagram/profile/posts",
    "instagram/profile/reels",
    "instagram/search/reels",
    "instagram/search/hashtag",
    "instagram/highlight/detail",
    "instagram/stories",
)
NO_PARTNER = "`[]` means no paid partner"
UNNAMED_PARTNER = "null means a paid partnership whose partners the record does not name"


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
    def test_each_id_is_tested_or_excused(self) -> None:
        tested = contract_tests()
        missing = [
            f"API-{n}" for n in range(FIRST, LAST + 1)
            if f"API-{n}" not in tested and f"API-{n}" not in NOT_SKILL_SURFACE
        ]
        self.assertEqual(missing, [])


class FieldHealthRows(NoteCase):
    def test_api_442_measured_fields_left_the_not_returned_lists(self) -> None:
        # The re-measure found these filled, so no section lists them as
        # missing any more.
        left = {
            "twitter/profile": ("verification_type", "affiliates_count"),
            "twitter/profile/about": (
                "verification_type", "affiliate_label", "affiliate_username", "bio_link", "author.private",
            ),
            "facebook/post": (
                "post.author.verified", "duration_seconds", "media_urls", "thumbnail_url", "engagement.views",
            ),
        }
        for endpoint, fields in left.items():
            listed = not_returned(endpoint)
            for field in fields:
                with self.subTest(endpoint=endpoint, field=field):
                    self.assertNotIn(field, listed)
        # The profile/about note is about which source answers, not the list.
        self.assertNote("twitter/profile/about", "read a null there as unknown")


class PrismRows(NoteCase):
    def test_api_443_lookup_reads_a_link_inside_a_github_repo(self) -> None:
        self.assertSection(
            "GET", "prism/lookup",
            "A GitHub link to anything inside a repo", "read as that repository", "`_warnings`",
        )


class InstagramRows(NoteCase):
    def test_api_444_sponsor_tags_empty_and_null_told_apart(self) -> None:
        for endpoint in SPONSOR_TAG_SECTIONS:
            self.assertSection("GET", endpoint, "`post.ext.sponsor_tags`", NO_PARTNER, UNNAMED_PARTNER)
            with self.subTest(endpoint=endpoint):
                self.assertNotIn("sponsor_tags", note(endpoint))
        # post/stats names the field in its own section since 01/12/2026, so
        # the one note row that carried its meanings was retired (API-444 asked
        # for that, and the registry text now says it).
        self.assertSection("GET", "instagram/post/stats", "`post.ext.sponsor_tags`", NO_PARTNER, UNNAMED_PARTNER)
        self.assertNotIn("sponsor_tags", note("instagram/post/stats"))

    def test_api_444_paid_flag_lane_list(self) -> None:
        from test_upgrade_log_sync import ref

        row = next(l for l in ref("schemas/Post.md").split("\n") if l.startswith("| `post.ext.sponsored_disclosed`"))
        for lane in ("search/hashtag", "highlight/detail", "tagged", "stories"):
            with self.subTest(lane=lane):
                self.assertIn(f"`/v1/instagram/{lane}`", row)


if __name__ == "__main__":
    unittest.main()
