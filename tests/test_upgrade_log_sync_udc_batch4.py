"""The published skill covers the backend UPGRADE-LOG contract rows API-428
to API-439: the fourth upstream-data-completeness batch, deployed and smoked
30/11/2026 (backend commit e86e92d2d). No new endpoints; 820 in all.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a sentence. What the generated sections
do not state lives in the hand-written "Endpoint Behaviour Notes".
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import read, section
from test_upgrade_log_sync_udc_wave import NoteCase, note

FIRST, LAST = 428, 439

NOT_SKILL_SURFACE: dict[str, str] = {
    # More replies a page from the main source (7 against 5 in the test);
    # no param, price or field. Whether reply rows carry author ids is open
    # (DR-FB-108, codebase-b0), so the skill adds no claim about it.
    "API-438": "more replies a page; no param, price or field change",
}

SPONSOR_TAG_LANES = (
    "instagram/post/stats",
    "instagram/profile/posts",
    "instagram/profile/reels",
    "instagram/search/reels",
    "instagram/search/hashtag",
    "instagram/highlight/detail",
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


def not_returned(endpoint: str) -> str:
    """The section's "not returned today" list ('' when it has none)."""
    s = section("GET", endpoint)
    if "so not returned today:" not in s:
        return ""
    return s.split("so not returned today:", 1)[1].split("\n", 1)[0]


class EveryRowIsAccountedFor(unittest.TestCase):
    def test_each_id_is_tested_or_excused(self) -> None:
        tested = contract_tests()
        missing = [
            f"API-{n}" for n in range(FIRST, LAST + 1)
            if f"API-{n}" not in tested and f"API-{n}" not in NOT_SKILL_SURFACE
        ]
        self.assertEqual(missing, [])


class InstagramRows(NoteCase):
    def test_api_428_sponsor_tags_empty_only_without_sponsors(self) -> None:
        # From API-444 the sections say it themselves, post/stats included
        # since its description was reworded (01/12/2026), which retired the
        # one note row that carried it.
        for endpoint in SPONSOR_TAG_LANES:
            with self.subTest(endpoint=endpoint):
                text = section("GET", endpoint)
                self.assertIn("`post.ext.sponsor_tags`", text)
                self.assertIn("`[]` means no paid partner", text)

    def test_api_429_stories_include_branded(self) -> None:
        self.assertSection(
            "GET", "instagram/stories",
            "include=branded", "sponsored_disclosed", "sponsor_tags", "ai_label",
        )


class TikTokRows(NoteCase):
    def test_api_430_location_posts_by_name(self) -> None:
        self.assertSection("GET", "tiktok/location/posts", "`query`", "location_id", "_warnings", "400")


class LinkedInRows(NoteCase):
    def test_api_431_repost_quote_is_null(self) -> None:
        self.assertSection("GET", "linkedin/post/reposts", "`post.ext.is_repost_quote` is null")

    def test_api_432_second_source_on_empty(self) -> None:
        self.assertSection("GET", "linkedin/post/reposts", "a second source answers with the same rows")
        self.assertSection("GET", "linkedin/post/reposters", "a second source answers with the same members")

    def test_api_433_reposts_rows_carry_the_original(self) -> None:
        self.assertSection("GET", "linkedin/post/reposts", "ORIGINAL post's", "`post.ext.reaction_counts`")

    def test_api_434_search_posts_author_filters(self) -> None:
        self.assertSection(
            "GET", "linkedin/search/posts",
            "`author_company_ids`", "`author_industry`", "next_cursor", "company pages",
        )

    def test_api_435_since_is_the_search_window(self) -> None:
        self.assertSection("GET", "linkedin/search/posts", "`since`")

    def test_api_436_reposts_totals(self) -> None:
        for endpoint in ("linkedin/post/reposts", "linkedin/post/reposters"):
            self.assertSection("GET", endpoint, "data.total")


class FacebookRows(NoteCase):
    def test_api_439_empty_reply_page_warning(self) -> None:
        # The runtime note now says a complete token's empty page means the
        # replies are hidden or the comment is itself a reply
        # (req-ZONrdUiQvtFpaR2x); the section names the note and both cases.
        self.assertSection(
            "GET", "facebook/post/comment/replies",
            "`stale_expansion_token` note in `_warnings`",
            "a comment whose replies are hidden",
            "a reply whose answers this endpoint does not list",
            "`/v1/facebook/post/comments/full` lists every comment and reply at every level",
        )
        self.assertNotIn("facebook/post/comment/replies", read("references/api-overview.md").split("## Endpoint Behaviour Notes", 1)[1])


class DocsCorrection(NoteCase):
    def test_api_437_measured_fields_are_not_listed_as_missing(self) -> None:
        # The example in the row: bio_link left twitter/profile's list.
        self.assertIn("`author.ext.affiliate_label`", not_returned("twitter/profile"))
        self.assertNotIn("bio_link", not_returned("twitter/profile"))
        # So the note about that list retired; only profile/about's caveat stays.
        self.assertEqual(note("twitter/profile"), "")
        self.assertTrue(note("twitter/profile/about"))


if __name__ == "__main__":
    unittest.main()
