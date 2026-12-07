"""The published skill covers the backend UPGRADE-LOG contract rows API-536
to API-565: web search by meaning, news by meaning, similar pages, research
and list jobs, the second web index behind `web/search` and `web/scrape`,
Google result dates, Bluesky author follower counts, X follower walks that go
on, the YouTube channel email that no longer waits, Instagram new follows and
date windows that no longer end a walk early, with the emptied page free.
Deployed 05/12/2026 to 06/12/2026 (backend commits 8a9bba8fb, da0a333d2,
production 72effcbce); registry fingerprint d52a695a..., 95 platforms / 837
endpoints.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a whole sentence.
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import read, ref

FIRST, LAST = 536, 565

NOT_SKILL_SURFACE: dict[str, str] = {
    "API-548": "X search races a second source after 3 s; a routing change, the generated text did not change",
    "API-549": "the X search all-sources-failed 503 body; a runtime error message, the generated text did not change",
    "API-550": "the X search route budget and partial index page; the generated text did not change",
    "API-551": "more author fields filled on X search rows from a backup source; same fields, the generated text did not change",
    "API-553": "three TikTok calls stop failing under load; the generated text did not change",
    "API-554": "web page URLs are sent as written; the generated text did not change",
    "API-555": "Google AI Overview waits for a slow answer; the 503 and Retry-After were already published",
    "API-557": "a database blip is a refunded 503; a runtime error, the generated text did not change",
    "API-559": "instagram/search/profiles asks again with a shorter phrase and says so in _warnings; the generated text did not change",
    "API-562": "the linkedin/company/posts source_depth warning names post search by company; a runtime warning line",
}

# Not in this sync. Each stays open in the backend log with this reason.
OPEN: dict[str, str] = {
    "API-536": "listening streams: references/listening.md is hand-written and does not describe it yet",
    "API-537": "listening mentions author fields: references/listening.md does not describe them yet",
    "API-539": "listening search_scope: references/listening.md does not describe it yet",
    "API-540": "listening backfill: references/listening.md does not describe it yet",
    "API-541": "listening empty platforms: references/listening.md does not describe it yet",
    "API-542": "listening place groups: references/listening.md does not describe them yet",
    "API-543": "listening YouTube advanced price: references/listening.md does not describe it yet",
    "API-544": "listening Facebook prices: references/listening.md does not describe them yet",
    "API-545": "web monitors' fresh first read: the monitors description has not changed in the registry yet",
    "API-546": "listening Google News price: references/listening.md does not describe it yet",
    "API-547": "listening Amazon reviews: references/listening.md does not describe it yet",
    "API-560": "held: Google AI Overview's second source is not announced until the owner rules",
}


def contract_tests() -> set[str]:
    ids: set[str] = set()
    for obj in globals().values():
        if isinstance(obj, type) and issubclass(obj, unittest.TestCase):
            for name in dir(obj):
                for m in re.finditer(r"api_((?:\d{3}_?)+)", name):
                    for n in re.findall(r"\d{3}", m.group(1)):
                        ids.add(f"API-{n}")
    return ids


def section(file: str, heading: str) -> str:
    text = ref(file)
    start = text.find(f"\n## {heading}")
    if start < 0:
        return ""
    end = text.find("\n## ", start + 4)
    return text[start : end if end > 0 else len(text)]


class EveryRowIsAccountedFor(unittest.TestCase):
    def test_each_id_is_tested_excused_or_open(self) -> None:
        tested = contract_tests()
        ids = {f"API-{n}" for n in range(FIRST, LAST + 1)}
        missing = sorted(i for i in ids if i not in tested and i not in NOT_SKILL_SURFACE and i not in OPEN)
        self.assertEqual(missing, [])

    def test_no_id_is_in_two_lists(self) -> None:
        tested = contract_tests()
        self.assertEqual(sorted(tested & set(NOT_SKILL_SURFACE)), [])
        self.assertEqual(sorted(tested & set(OPEN)), [])
        self.assertEqual(sorted(set(NOT_SKILL_SURFACE) & set(OPEN)), [])


class Rows(unittest.TestCase):
    def assertIn_(self, file: str, *fragments: str, heading: str | None = None) -> None:
        text = section(file, heading) if heading else ref(file)
        self.assertTrue(text, f"{file} {heading or ''} is empty")
        for fragment in fragments:
            with self.subTest(file=file, fragment=fragment):
                self.assertIn(fragment, text)

    def test_api_538_bluesky_search_author_followers(self) -> None:
        self.assertIn_("bluesky.md", "`post.ext.author_followers`", heading="GET /v1/bluesky/search ")

    def test_api_552_x_follower_walk_goes_on(self) -> None:
        self.assertIn_("twitter.md", "a second source answers the same page with its cursor")

    def test_api_556_youtube_channel_email_does_not_wait(self) -> None:
        self.assertIn_("youtube.md", "The call does not wait for it")

    def test_api_558_instagram_following_mark_new(self) -> None:
        self.assertIn_("instagram.md", "mark_new=true")

    def test_api_561_date_window_emptied_page_free(self) -> None:
        self.assertIn("emptied while the list goes on", read("SKILL.md"))
        self.assertIn_("api-overview.md", "a page the window emptied leads on to the next page")

    def test_api_563_web_search_by_meaning_similar_research_lists(self) -> None:
        self.assertIn_(
            "web.md",
            "GET /v1/web/search/semantic",
            "GET /v1/web/search/news",
            "GET /v1/web/similar",
            "POST /v1/web/research",
            "POST /v1/web/lists",
        )

    def test_api_564_second_web_index(self) -> None:
        self.assertIn_("web.md", "a further web index can answer it")

    def test_api_565_google_result_dates(self) -> None:
        self.assertIn_("google.md", "Google prints a date before its snippet")


if __name__ == "__main__":
    unittest.main()
