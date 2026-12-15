"""The published skill covers the backend UPGRADE-LOG contract rows API-566
to API-571: X search fills the author's follower count on rows a backup
source sent without one when `author_stats=required` is set, and a page that
still has a null follower count says on how many rows in `data._warnings`
(API-566); the LinkedIn location filters take a country or city by name
(API-568). Deployed 07/12/2026 to 08/12/2026 (backend commits 91ffc26d2,
fbbcd395f, 884751746, production 433e961c2); registry fingerprint
4e4ea508..., 95 platforms / 837 endpoints.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a whole sentence.
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import ref

FIRST, LAST = 566, 571

NOT_SKILL_SURFACE: dict[str, str] = {
    "API-567": "Instagram follower walks drop repeated accounts; data.walk.duplicates was already published, the generated text did not change",
    "API-569": "utility/estimate quotes 0 for a stored prism page; a runtime quote, the generated text did not change",
    "API-571": "prism/discover data.run.next_step names the free cursor page; a runtime line, the generated text did not change",
}

# Not in this sync. Each stays open in the backend log with this reason.
OPEN: dict[str, str] = {
    "API-570": "prism/discover accepts max_credits=0 on a stored-run page; the registry's max_credits text does not say so yet",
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


class Rows(unittest.TestCase):
    def test_api_566_x_search_follower_count_filled_and_counted(self) -> None:
        text = section("twitter.md", "GET /v1/twitter/search/tweets ")
        self.assertTrue(text, "twitter.md has no search/tweets section")
        for fragment in (
            "looks up each author whose row arrived without a follower count",
            "saying on how many rows post.ext.author_followers is null",
            "Read a null count as unknown, not as zero",
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_api_568_linkedin_location_filters_take_a_place_name(self) -> None:
        for heading, param in (
            ("GET /v1/linkedin/search/people ", "geocode_location"),
            ("GET /v1/linkedin/search/jobs ", "geocode"),
            ("GET /v1/linkedin/search/companies ", "geocode"),
            ("GET /v1/linkedin/company/employees-count ", "geocode"),
        ):
            text = section("linkedin.md", heading)
            with self.subTest(endpoint=heading):
                self.assertTrue(text, f"linkedin.md has no {heading.strip()} section")
                line = next((l for l in text.splitlines() if l.startswith(f"- `{param}` ")), "")
                for fragment in (
                    "a country name or ISO code (`Brazil`, `BR`)",
                    "a city or region as LinkedIn names it (`São Paulo, Brazil`)",
                    "Comma-separated for several, up to 10",
                    "`_warnings` names the place used",
                ):
                    self.assertIn(fragment, line)
        self.assertIn("`geocode_location=Brazil`", section("linkedin.md", "GET /v1/linkedin/search/people "))


if __name__ == "__main__":
    unittest.main()
