"""A held sentence is dropped alone: a param text whose later sentences open
with a quotation mark keeps them (prism/profiles `include`, 01/12/2026)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import held_surfaces as hs  # noqa: E402

INCLUDE = (
    '- `include` (optional, string) - Optional. A comma-separated set of "posts", "about", "comments" and "insights". '
    '"posts" adds the first page of posts to every ok row. '
    '"about" reads an Instagram handle through its About panel and adds `country` to a row. '
    '"comments" implies "posts" and reads the comments of each handle\'s top posts. '
    '"insights" adds `author.ext.insights` (growth, medians and the creator\'s published addresses as `contacts`, '
    'shaped as `author.ext.contacts[]`): 1 credit a creator.'
)


class QuotedSentencesSurvive(unittest.TestCase):
    def test_about_and_comments_stay_and_the_contact_sentence_goes(self) -> None:
        out = hs.drop_held_sentences(INCLUDE)
        self.assertIn('"about" reads an Instagram handle', out)
        self.assertIn('"comments" implies "posts"', out)
        self.assertIn('"posts" adds the first page of posts', out)
        self.assertNotIn("author.ext.contacts", out)
        self.assertNotIn('"insights" adds', out)

    def test_published_prism_profiles_include_keeps_about_and_comments(self) -> None:
        from test_upgrade_log_sync import section

        text = section("POST", "prism/profiles")
        self.assertIn('"about" reads an Instagram handle', text)
        self.assertIn('"comments" implies "posts"', text)
        # prism/profiles is outside the API-074 hold (API-451 insights, no hold),
        # so its "insights" sentence is published whole.
        self.assertIn('"insights" (youtube, tiktok and instagram) adds `author.ext.insights`', text)
        # The hold itself stays on the profile endpoints it covers.
        self.assertNotIn("include=contacts", section("GET", "instagram/profile"))


if __name__ == "__main__":
    unittest.main()
