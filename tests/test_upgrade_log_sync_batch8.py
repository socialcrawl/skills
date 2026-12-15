"""The published skill covers the backend UPGRADE-LOG contract rows API-521
to API-535: the LinkedIn walk ends, the Xiaohongshu xsec_token links, the
Facebook page-posts answers (hidden Page by pageId, no posts, include=author,
the 503 reason, new-format Pages), the Instagram download_media fix, Bluesky
replies in one call and the author opt-out flag, signed web crawl and monitor
webhooks, the Instagram following page size and the Threads empty-window
check. Deployed 04/12/2026 to 05/12/2026 (backend commits 795f8753d,
176bbb837, be97aab38, 2bd860a8d, b397b9357, 18b4fa033, production
382de600e); registry fingerprint 7378120c..., 95 platforms / 832 endpoints.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a whole sentence.
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import ref

FIRST, LAST = 521, 535

NOT_SKILL_SURFACE: dict[str, str] = {
    "API-521": "linkedin/profile/skills ends its walk on the last page; a has_more fix, the generated text did not change",
    "API-522": "linkedin/profile/skills/endorsers waits 40 s; a time budget, the generated text did not change",
    "API-523": "the LinkedIn member sections end their walk on a full last page; a has_more fix, the generated text did not change",
    "API-529": "new-format Facebook Pages read by pageId; same request, price and rows, n/a in the backend log",
    "API-530": "instagram/post download_media with trim=true restores the documented links; n/a in the backend log",
    "API-535": "threads/search checks an empty dated first page once more; n/a in the backend log",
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

    def test_api_524_xiaohongshu_xsec_token(self) -> None:
        self.assertIn_("xiaohongshu.md", "post.ext.xsec_token")

    def test_api_525_526_facebook_hidden_page_and_no_posts(self) -> None:
        self.assertIn_("errors.md", "by `url` or `pageId`", "empty_reason: no_matches")

    def test_api_527_facebook_posts_include_author(self) -> None:
        self.assertIn_("facebook.md", "engagement,author")
        self.assertIn_("cost-gate.md", "`include=author`")

    def test_api_528_facebook_posts_503_reason(self) -> None:
        self.assertIn_("errors.md", "`posts_not_read`", "`posts_unconfirmed`", "error.details.reason")

    def test_api_531_bluesky_post_comments(self) -> None:
        self.assertIn_("bluesky.md", "10 levels deep", heading="GET /v1/bluesky/post/comments ")
        self.assertIn_("index.md", "| Bluesky | 6 |")

    def test_api_532_bluesky_author_opted_out(self) -> None:
        self.assertIn_("bluesky.md", "author_opted_out")
        self.assertIn_("schemas/CommentList.md", "comment.ext.author_opted_out")

    def test_api_533_signed_web_webhooks(self) -> None:
        self.assertIn_("web.md", "crawl.started", "crawl.page", "monitor.check.completed", "monitor.page", "webhook.secret", "x-socialcrawl-signature")

    def test_api_534_instagram_following_page_size(self) -> None:
        # Reworded when API-567 (08/12/2026) made each walk one row per account.
        self.assertIn_("instagram.md", "a page of about 200 accounts")


if __name__ == "__main__":
    unittest.main()
