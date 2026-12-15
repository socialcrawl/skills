"""The published skill covers the backend UPGRADE-LOG contract rows API-572
to API-581: Instagram following lists name confirmed unfollows (API-573), our
own outage 503s and the key release (API-574, API-575), Amazon reviews past
the first 10 with `depth`, `sort` and `rating` (API-576 to API-578), and
Threads account posts paging back to the first post with `cursor` (API-581).
Deployed 08/12/2026 to 11/12/2026 (backend commits 884751746, 433e961c2,
902ef5c09, c57c6d5ba, 0bf48825b, production 2a583ac43); 95 platforms / 837
endpoints.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a whole sentence.
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import ref, section

FIRST, LAST = 572, 581

NOT_SKILL_SURFACE: dict[str, str] = {
    "API-572": "LinkedIn place names also resolve inside Ask AI; in tree, not deployed, and the generated param text does not change",
    "API-579": "tiktok/profile reuses a region read in the last 7 days; same params and fields, only the latency moves",
    "API-580": "a Reddit call that cannot be served in a burst fails sooner; same 503 and refund, only the wait shrinks",
}

# Not in this sync. Each stays open in the backend log with this reason.
OPEN: dict[str, str] = {}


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
    def assertSection(self, endpoint: str, *fragments: str) -> None:
        s = section("GET", endpoint)
        self.assertTrue(s, f"no section for GET /v1/{endpoint}")
        for fragment in fragments:
            with self.subTest(endpoint=endpoint, fragment=fragment):
                self.assertIn(fragment, s)

    def test_api_573_instagram_following_names_confirmed_unfollows(self) -> None:
        self.assertSection("instagram/following", "`unfollowed`", "`unconfirmed_count`", "then `cursor` if it stops")
        self.assertIn("a search of the list cannot find it", ref("instagram.md"))

    def test_api_574_575_outage_503s_and_the_key_release(self) -> None:
        errors = ref("errors.md")
        for fragment in ("`idempotency_store_unavailable`", "`balance_unreadable`", "nothing was billed",
                         "freed within a few seconds of our database answering again"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, errors)

    def test_api_576_577_578_amazon_reviews_depth_sort_rating(self) -> None:
        self.assertSection(
            "amazon/reviews",
            "Send `depth` (up to 100) to read more in one call",
            "`sort=recent` for the newest first",
            "`rating` (1 to 5, positive or critical)",
            "There is no page 2: depth replaces paging",
            "(on the default view only)",
        )

    def test_api_581_threads_user_posts_page_back_with_cursor(self) -> None:
        self.assertSection(
            "threads/user/posts",
            "Each older page through `cursor` is 15 posts for 1 credit, and an empty last page is free",
            "for the next 15 older posts",
            "Not with a `limit` above 15",
            "**Paging** cursor",
        )
        self.assertNotIn("Neither source exposes a cursor", section("GET", "threads/user/posts"))
        cohorts = ref("cohorts.md")
        self.assertIn("| threads | `threads/user/posts` | 1 | up to `max_pages_per_identity` |", cohorts)
        self.assertNotIn("bluesky, threads, twitch", cohorts)


if __name__ == "__main__":
    unittest.main()
