"""The published skill covers the backend UPGRADE-LOG contract rows API-476
to API-520: the brand-report follow-ups, team accounts, the World Bank and
SAM.gov tenders, Google Maps in the bulk review job, the Instagram, Prism and
Quora customer brief, the Facebook private-page checks, Monitor cron time
zones and chat webhooks, and the LinkedIn endorsers fix. Deployed and smoked
01/12/2026 to 04/12/2026 (backend commits a65522401, 0dccc67da, d16e6776e,
917750c5e, 245db0ab4, 24fcf2557 and 4b73a43e3); registry fingerprint
d43ece42..., 95 platforms / 831 endpoints.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a whole sentence. Rows the skill does not
carry yet are listed in OPEN with the reason, and stay `owed` (or `decide`) in
the backend log. On 04/12/2026 the hand-written follow-up closed API-477,
API-479, API-480 and the listening insights beta (API-489 to API-492, announced
on the public changelog on 03/12/2026), so OPEN is empty.
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import ref

FIRST, LAST = 476, 520

NOT_SKILL_SURFACE: dict[str, str] = {
    "API-478": "Naver breakdown labels; the backend log marks it n/a for the skill",
    "API-493": "transcript language pick; the backend log marks it n/a for the skill",
    "API-495": "web/scrape reads one more page shape; n/a in the backend log",
    "API-497": "jobs/google/search country=kr is a free 400 that names the two lanes to use; the error says it all",
    "API-498": "the free sponsored verdict's judging; n/a in the backend log",
    "API-499": "reddit/search/comments switch_from judging; n/a in the backend log",
    "API-500": "yelp/business/reviews job item fix; n/a in the backend log",
    "API-501": "prism/reviews/bulk queue fairness; n/a in the backend log",
    "API-513": "Quora lanes return rows again; the price and limits the text states did not move",
    "API-517": "linkedin/profile/skills serves every skill while the primary is throttled; a behaviour fix, the text the skill generates was already right",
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
        upgrade_log_ids = {f"API-{n}" for n in range(FIRST, LAST + 1)} - {f"API-{n}" for n in (483, 484, 485, 486, 518, 519)}
        missing = sorted(i for i in upgrade_log_ids if i not in tested and i not in NOT_SKILL_SURFACE and i not in OPEN)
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

    def test_api_476_discover_202_eta_basis(self) -> None:
        self.assertIn_("api-overview.md", "eta_basis")

    def test_api_481_482_world_bank_tenders(self) -> None:
        self.assertIn_("economy.md", "GET /v1/economy/tenders ", "GET /v1/economy/tender ")

    def test_api_487_youtube_channel_tabs_50_a_page(self) -> None:
        self.assertIn_("youtube.md", "up to 50")

    def test_api_488_facebook_video_search_details_time(self) -> None:
        self.assertIn_("facebook.md", "7 to 10 seconds")

    def test_api_494_reddit_comment_post_url(self) -> None:
        self.assertIn_("reddit.md", "post_url")

    def test_api_496_g2_updated_at(self) -> None:
        self.assertIn_("g2.md", "updated_at")

    def test_api_502_monitor_standard_webhooks_headers(self) -> None:
        self.assertIn_("api-overview.md", "webhook-signature", "webhook-timestamp")

    def test_api_503_google_maps_on_the_bulk_review_job(self) -> None:
        self.assertIn_("prism.md", "`google_maps`", "Google Maps places", heading="POST /v1/prism/reviews/bulk ")
        self.assertIn_("pricing.md", "20 on Google Maps")

    def test_api_504_505_sam_gov_tenders(self) -> None:
        self.assertIn_("economy.md", "GET /v1/economy/us-tenders ", "GET /v1/economy/us-tender ")

    def test_api_506_instagram_profile_with_posts(self) -> None:
        self.assertIn_("instagram.md", "include=posts")

    def test_api_507_instagram_profile_search_follower_bounds(self) -> None:
        self.assertIn_("instagram.md", "min_followers", "max_followers")

    def test_api_508_prism_comments_since_until(self) -> None:
        self.assertIn_("prism.md", "Only comments published on or after")

    def test_api_509_post_stats_facebook_views(self) -> None:
        self.assertIn_("prism.md", "facebook_views")

    def test_api_510_511_facebook_retry_on_this_attempt(self) -> None:
        self.assertIn_("errors.md", "on this attempt")

    def test_api_512_facebook_account_status(self) -> None:
        self.assertIn_("errors.md", "account_status")

    def test_api_514_monitor_cron_timezone(self) -> None:
        self.assertIn_("monitors.md", "INVALID_TIMEZONE", "America/New_York")

    def test_api_515_linkedin_skill_endorsers(self) -> None:
        self.assertIn_("linkedin.md", "skills/endorsers")

    def test_api_516_linkedin_skill_endorsement_counts(self) -> None:
        self.assertIn_("linkedin.md", "endorsements")

    def test_api_520_monitor_chat_webhooks(self) -> None:
        self.assertIn_("monitors.md", 'webhook_format: "chat"')

    # Hand-written follow-up, 04/12/2026: the rows 2.7.0 and aafba50 left owed.

    def test_api_477_discover_resume_posts_expired(self) -> None:
        self.assertIn_("api-overview.md", "data.attached.posts_expired")

    def test_api_479_team_billing_block(self) -> None:
        self.assertIn_("api-overview.md", "`data.billing`", "`own_balance_set_aside`", "`source: \"personal\"`")

    def test_api_480_team_member_402(self) -> None:
        self.assertIn_("errors.md", "credits_added_by", "never offer a top-up", "leaving the team")

    def test_api_489_490_491_492_listening_insights_beta(self) -> None:
        self.assertIn_("listening.md", "/insights/summary", "/insights/posts", "/insights/comments", 'beta_version: \"2026-12\"', "rank_off", "yes / asked")


if __name__ == "__main__":
    unittest.main()
