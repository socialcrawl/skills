"""Contract facts for API-583 through API-596, including the review discount."""

import re
import unittest

from test_upgrade_log_sync import ref

FIRST, LAST = 583, 596
NOT_SKILL_SURFACE = {"API-585": "Capacity routing only. No customer-visible change."}
OPEN = {}


class ReleasedFacts(unittest.TestCase):
    def test_each_id_is_tested_excused_or_open(self):
        tested = {int(n) for name in dir(self) if name.startswith("test_api_")
                  for n in re.findall(r"\d{3}", name)}
        missing = {f"API-{n}" for n in range(FIRST, LAST + 1) if n not in tested}
        self.assertEqual(missing, set(NOT_SKILL_SURFACE) | set(OPEN))

    def test_place_guide_is_present_once(self):
        self.assertEqual(ref("api-overview.md").count("## Google Maps and Yelp"), 1)

    def test_api_583_588_589_590_google_info(self):
        for field in ["place.verified", "temporarily_closed", "closed_forever",
                      "knowledge_graph_id", "address_parts", "photo_count", "last_checked"]:
            self.assertIn(field, ref("google.md"))
        for field in ["place.ext.hours", "place.ext.people_also_search[].rating"]:
            self.assertIn(field, ref("api-overview.md"))

    def test_api_584_facebook_access_check(self):
        for item in ["facebook/profile/posts", "verification_unavailable", "Retry-After: 900"]:
            self.assertIn(item, ref("errors.md"))

    def test_api_596_google_verifier_outage(self):
        self.assertIn("a free 503", ref("google.md"))
        self.assertIn("Retry-After", ref("google.md"))

    def test_api_586_587_verified_empty_and_missing(self):
        self.assertIn("zero_unverified", ref("prism.md"))
        google = ref("google.md")
        self.assertRegex(google, r"no reviews.{0,65}empty list.{0,35}no charge")
        self.assertRegex(google, r"place id.{0,50}404")

    def test_api_591_592_593_place_and_review_details(self):
        for field in ["author_photos_count", "author_contribution_count", "uploaded_at"]:
            self.assertIn(field, ref("api-overview.md"))
        for field in ["weekly_hours", "published_at_local", "address_parts"]:
            self.assertIn(field, ref("yelp.md"))

    def test_api_594_595_depth_and_date_evidence(self):
        self.assertRegex(ref("google.md"), r"1 through 20 for 3 credits")
        for platform in ["google", "yelp"]:
            self.assertIn("data.review_dates", ref(f"{platform}.md"))
        self.assertIn("first_review_at", ref("google.md"))
        self.assertIn("last_review_at", ref("api-overview.md"))
