"""The published skill covers the backend UPGRADE-LOG contract rows API-445
to API-454: the fifth upstream-data-completeness batch, deployed and smoked
30/11/2026 and 01/12/2026 (backend commits e86e92d2d, faf748395, 61109109b
and 1c269cd0d). Six new endpoints (`facebook/post/comments/full`,
`tiktokshop/user/sales` and four TikTok Shop affiliate lanes).
`google_trends/regions`, the seventh new endpoint in the 827, is API-473
(`test_upgrade_log_sync_brand_report.py`).

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a sentence. What the generated sections
carry is pinned there. `include=insights` on `prism/profiles` (API-451) is
live with no hold, so its published contacts are part of it; the contact walk
(API-074, `include=contacts` on the profile endpoints) stays held.
"""

from __future__ import annotations

import json
import re
import unittest

from test_upgrade_log_sync import CANONICAL, endpoint_catalogue, ref, section
from test_upgrade_log_sync_udc_batch3 import cost
from test_upgrade_log_sync_udc_wave import NoteCase

FIRST, LAST = 445, 454

NOT_SKILL_SURFACE: dict[str, str] = {
    # The section already says a local page under 20 videos is topped up and
    # that such a call can take about 38 seconds at the same price; the 11 s
    # overlap of a slow first round is internal timing with no param or price.
    "API-445": "tiktok/trending top-up timing; the text states no per-round timing and the price is unchanged",
    # The discover run's comment chunks finishing in time and the sweep that
    # releases a cancelled run's held credits: no param, field or price, and
    # the text promises no figure.
    "API-453": "discover comments-stage chunk timing and the cancelled-run sweep; behaviour only",
}

AFFILIATE_LANES = (
    "tiktokshop/affiliates/search",
    "tiktokshop/product/affiliates",
    "tiktokshop/shop/affiliates",
    "tiktokshop/affiliates/similar",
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


def entry(endpoint: str, method: str = "GET") -> dict:
    return next(e for e in endpoint_catalogue()["endpoints"] if e["id"] == endpoint and e["method"] == method)


def param(endpoint: str, name: str, method: str = "GET") -> dict:
    return next(p for p in entry(endpoint, method)["params"] if p["name"] == name)


class EveryRowIsAccountedFor(unittest.TestCase):
    def test_each_id_is_tested_or_excused(self) -> None:
        tested = contract_tests()
        missing = [
            f"API-{n}" for n in range(FIRST, LAST + 1)
            if f"API-{n}" not in tested and f"API-{n}" not in NOT_SKILL_SURFACE
        ]
        self.assertEqual(missing, [])

    def test_no_id_is_both_tested_and_excused(self) -> None:
        self.assertEqual(sorted(contract_tests() & set(NOT_SKILL_SURFACE)), [])


class TikTokRows(NoteCase):
    def test_api_446_transcripts_up_to_ten_minutes_and_pidgin(self) -> None:
        self.assertSection(
            "GET", "tiktok/post/transcript",
            "'pcm'", "Nigerian Pidgin", "never translated", "up to 10 minutes",
            "up to 10 minutes (600 seconds)", "video_too_long", "`max_seconds`", "free and deterministic",
        )
        c = cost("tiktok/post/transcript")
        self.assertEqual((c["model"], c["min"], c["max"]), ("flat", 10, 10))

    def test_local_feed_price_unchanged_by_the_excused_row(self) -> None:
        # Excused above for its timing; the facts around it stay pinned.
        self.assertSection("GET", "tiktok/trending", "`feed=local`", "5 credits per page", "never falls back to the global feed")


class FacebookRows(NoteCase):
    def test_api_447_comments_full_endpoint(self) -> None:
        self.assertSection(
            "GET", "facebook/post/comments/full",
            "every comment and every reply", "at every depth", "`comment.parent_id`", "`comment.ext.depth`",
            "300 by default", "`async=true`", "up to 5,000", "`GET /v1/prism/jobs/{job_id}`",
            "1 credit per 4 rows", "at least 3",
            "`data.truncated`", "`thread_cut`", "an empty or failed call is free",
        )
        c = cost("facebook/post/comments/full")
        self.assertEqual((c["model"], c["min"], c["max"]), ("metered", 3, 1350))
        limit = param("facebook/post/comments/full", "limit")
        self.assertEqual(limit["type"], "integer")
        self.assertIn("1-5000", section("GET", "facebook/post/comments/full"))
        self.assertEqual(param("facebook/post/comments/full", "include")["enum"], ["author_ids"])
        # Listed in the index and the pricing table, and its schema row says what depth means here.
        self.assertIn("GET facebook/post/comments/full", ref("index.md"))
        self.assertIn("| `/v1/facebook/post/comments/full` | GET |", ref("pricing.md"))
        self.assertIn("`/v1/facebook/post/comments/full`", ref("schemas/CommentList.md"))
        self.assertIn("Facebook shows the row at (0, 1 or 2", ref("schemas/CommentList.md"))

    def test_api_454_author_ids_on_the_comment_lanes(self) -> None:
        # Priced into the 1-55 ceiling the pricing table shows; 100 a call on comments/full.
        for endpoint in ("facebook/post/comments", "facebook/post/comment/replies"):
            self.assertSection("GET", endpoint, "`include=author_ids`", "1 credit per id found", "at most 50 a page")
            self.assertEqual(param(endpoint, "include")["enum"], ["author_ids"])
            self.assertEqual(cost(endpoint)["max"], 55)

    def test_api_448_limit_caps_the_rows(self) -> None:
        self.assertSection(
            "GET", "facebook/post/comments/full",
            "`limit` caps the rows (comments plus replies)", "stopped at `limit`", "`ceil(limit / 4)`",
        )
        # A 140-row thread is billed by the rows returned, whatever the limit.
        self.assertSection("GET", "facebook/post/comments/full", "a 140-row thread costs 35 credits whatever the limit")


class TikTokShopRows(NoteCase):
    def test_api_449_user_sales(self) -> None:
        self.assertSection(
            "GET", "tiktokshop/user/sales",
            "`author.ext.shop_sales`", "`author.ext.shop_products`", "`gmv_usd_7d`", "`gmv_usd_30d`", "`gmv_usd_90d`",
            "`lifetime_gmv_usd`", "`units_sold`", "`gpm_usd`", "`data_through`", "at most 100 products",
            "US, GB and SG", "`markets`", "`period_days`", "default 30",
            "returns 404 at 0 credits", "`503 SERVICE_UNAVAILABLE`", "36 credits when figures are returned",
        )
        c = cost("tiktokshop/user/sales")
        self.assertEqual((c["model"], c["min"], c["max"]), ("flat", 36, 36))
        self.assertEqual(param("tiktokshop/user/sales", "markets")["csv"], {"max": 3, "enum": ["US", "GB", "SG"]})
        self.assertEqual(param("tiktokshop/user/sales", "period_days")["enum"], ["7", "30", "90"])
        for schema in ("Author.md", "AuthorList.md"):
            for leaf in ("author.ext.shop_sales", "author.ext.shop_products"):
                with self.subTest(schema=schema, leaf=leaf):
                    self.assertIn(f"| `{leaf}` |", ref(f"schemas/{schema}"))

    def test_api_450_affiliate_lanes(self) -> None:
        for lane in AFFILIATE_LANES:
            with self.subTest(lane=lane):
                self.assertSection(
                    "GET", lane,
                    "107 credits per creator returned", "limit x 107", "1,070 at the default limit of 10",
                    "an answer with no creators costs nothing", "`503` with `Retry-After` at 0 credits",
                    "`author.ext.shop_sales`", "`author.ext.shop_products`",
                )
                c = cost(lane)
                self.assertEqual((c["model"], c["min"], c["max"]), ("metered", 0, 2675))
                limit = param(lane, "limit")
                self.assertEqual(limit["type"], "integer")
                self.assertIn("1-25", section("GET", lane))
                self.assertIn(f"| `/v1/{lane}` | GET |", ref("pricing.md"))
                self.assertIn(f"GET {lane}", ref("index.md"))
        # The four ways in.
        self.assertSection("GET", "tiktokshop/affiliates/search", "`category_ids`", "`min_gmv_usd`", "`min_gpm_usd`",
                           "`min_growth_pct`", "`min_followers`", "`min_median_play_count`", "`active_within_days`",
                           "`exclude_promoters_of_products`", "`exclude_promoters_of_shops`", "`sort_by`")
        self.assertSection("GET", "tiktokshop/product/affiliates", "`url`", "`product_id`", "at least one of `url`, `product_id`")
        self.assertSection("GET", "tiktokshop/shop/affiliates", "`url`", "`shop_id`", "at least one of `url`, `shop_id`")
        self.assertSection("GET", "tiktokshop/affiliates/similar", "`query` (required)", "3 to 500 characters")
        # Four lanes, one shared price rule. Rule ids are positional in the
        # catalogue (r11 became r10 on 05/12/2026 when an earlier shared rule
        # went away), so pin the one shared id by its text, not its number.
        refs = {entry(l)["cost"].get("rule_ref") for l in AFFILIATE_LANES}
        self.assertEqual(len(refs), 1)
        rules = json.loads((CANONICAL / "assets" / "endpoints.json").read_text(encoding="utf-8"))["cost_rules"]
        self.assertIn("107 credits per creator returned", rules[next(iter(refs))])


class PrismRows(NoteCase):
    def test_api_451_profiles_include_insights(self) -> None:
        text = section("POST", "prism/profiles")
        # How to ask for it, what it holds, the row status and the price. The
        # insights' `contacts` are part of API-451 (live, no hold), so the
        # sentences naming them are published; the contact walk is not.
        for fragment in (
            "Add `insights` to `include`", "to add `author.ext.insights` to every ok row",
            "over 90 days", "median views, likes and comments", "gender, primary and spoken languages",
            "the last post date", "and `contacts`: the addresses the creator publishes",
            "`insights_status`", "`ok`", "`not_found`", "`capacity`", "`failed`", "`pending`",
            "`insights_retry_after_seconds`", 'include: "insights" (youtube, tiktok and instagram handles only)',
            "1 credit when its insights are added", "35 more for a creator whose contacts come back",
            "36 credits a handle", "a row whose insights are not added costs nothing more",
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)
        self.assertIn("Addresses behind YouTube's View email address button are not part of insights", text)
        self.assertEqual(entry("prism/profiles", "POST")["cost"]["max"], 126375)
        # The walk's own surface stays out of this section.
        for held in ("include=contacts", "contact_lookup", "contact walk"):
            with self.subTest(held=held):
                self.assertNotIn(held, text)


class YouTubeRows(NoteCase):
    def test_api_452_button_email_fields(self) -> None:
        self.assertSection(
            "GET", "youtube/channel/about",
            "`author.ext.public_email_in_description`", "`author.ext.public_email_fresh`",
            "both are null when the read that answered does not report them",
        )
        self.assertEqual(cost("youtube/channel/about")["min"], 25)
        for field, meaning in (
            ("author.ext.public_email_in_description", "also written in the channel's own description"),
            ("author.ext.public_email_fresh", "read live for this request"),
        ):
            row = next(l for l in ref("schemas/Author.md").split("\n") if l.startswith(f"| `{field}`"))
            with self.subTest(field=field):
                self.assertIn("boolean\\|null", row)
                self.assertIn("youtube/channel/about", row)
                self.assertIn(meaning, row)


if __name__ == "__main__":
    unittest.main()
