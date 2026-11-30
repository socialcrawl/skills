"""The published skill covers the backend UPGRADE-LOG contract rows API-315
to API-340: the first upstream-data-completeness wave, deployed 29/11/2026
(backend commits 10b7b0703 and 49ce3219a; API-321 is the DR-RD-67 hotfix in
479638720).

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced (a path, a param, a leaf, a price, an error), never
by a sentence. A fact the generated per-endpoint section does not carry yet
lives in the hand-written "Endpoint Behaviour Notes" of api-overview.md,
found by the endpoint it names.
"""

from __future__ import annotations

import json
import re
import unittest

from test_upgrade_log_sync import SkillCase, endpoint_catalogue, read, ref, section


NOT_SKILL_SURFACE: dict[str, str] = {}

FIRST, LAST = 315, 340

X_POST_LANES = (
    "twitter/tweet",
    "twitter/user/tweets",
    "twitter/search/tweets",
    "twitter/user/media",
    "twitter/tweet/replies",
    "twitter/community/tweets",
)

AUTHOR_LANES = ("twitter/tweet", "twitter/user/tweets", "twitter/search/tweets", "twitter/user/media")

AUTHOR_STATS_LANES = ("twitter/user/tweets", "twitter/search/tweets", "twitter/user/media")

REDDIT_POST_LANES = (
    "reddit/subreddit",
    "reddit/post",
    "reddit/search",
    "reddit/search/media",
    "reddit/subreddit/search",
    "reddit/profile/posts",
)

FACEBOOK_PAGE_LANES = ("facebook/profile", "facebook/profile/posts", "facebook/profile/reels")

INSTAGRAM_POST_LANES = ("instagram/post", "instagram/post/comments", "instagram/post/stats")

LINKEDIN_COMPANY_LANES = (
    "linkedin/company/posts",
    "linkedin/company/people",
    "linkedin/company/jobs",
    "linkedin/company/job-count",
    "linkedin/company/insights",
    "linkedin/company/affiliated-pages",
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


def notes() -> str:
    text = ref("api-overview.md")
    start = text.find("## Endpoint Behaviour Notes")
    if start == -1:
        return ""
    end = text.find("\n## ", start + 1)
    return text[start: end if end != -1 else len(text)]


def led_note(endpoint: str) -> str:
    """The note rows whose endpoint cell (the first column) names one endpoint."""
    return "\n".join(
        l for l in notes().split("\n")
        if l.startswith("| ") and f"`{endpoint}`" in l.split(" | ", 1)[0]
    )


def note(endpoint: str) -> str:
    """The note rows that name one endpoint."""
    return "\n".join(l for l in notes().split("\n") if f"`{endpoint}`" in l)


class NoteCase(SkillCase):
    def assertLedNote(self, endpoint: str, *fragments: str) -> None:
        text = led_note(endpoint)
        self.assertTrue(text, f"no Endpoint Behaviour Notes row is led by `{endpoint}`")
        for fragment in fragments:
            with self.subTest(endpoint=endpoint, fragment=fragment):
                self.assertIn(fragment, text)

    def assertNote(self, endpoint: str, *fragments: str) -> None:
        text = note(endpoint)
        self.assertTrue(text, f"no Endpoint Behaviour Notes row names `{endpoint}`")
        for fragment in fragments:
            with self.subTest(endpoint=endpoint, fragment=fragment):
                self.assertIn(fragment, text)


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


class XArticles(NoteCase):
    def test_api_315_article_endpoint(self) -> None:
        self.assertSection(
            "GET", "twitter/article",
            "1 credit", "`url`", "`id`", "x.com/i/article",
            "article_text", "article_markdown", "article_blocks", "404",
        )

    def test_api_315_article_in_the_catalogue_at_one_credit(self) -> None:
        catalogue = {e["id"]: e for e in endpoint_catalogue()["endpoints"]}
        self.assertIn("twitter/article", catalogue)
        self.assertEqual(catalogue["twitter/article"]["cost"]["min"], 1)
        self.assertEqual(catalogue["twitter/article"]["cost"]["max"], 1)

    def test_api_316_tweet_carries_the_body_for_free(self) -> None:
        self.assertSection("GET", "twitter/tweet", "article=false", "article_unavailable", "no extra cost")

    def test_api_317_tweet_takes_an_article_link(self) -> None:
        self.assertSection("GET", "twitter/tweet", "x.com/i/article", "_warnings")


class XCardsAndAuthors(NoteCase):
    def test_api_318_card_is_in_the_generated_schemas(self) -> None:
        # Batch 2 (ceb7610e2) generates the card shape, so the notes row retired.
        posts = ref("schemas/PostList.md")
        for fragment in ("`post.ext.card`", "broadcast", "site_username", "summary_large_image", "`post.ext.card.url`"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, posts)
        self.assertIn("`post.ext.card`", ref("schemas/Post.md"))
        self.assertIn("`comment.ext.card`", ref("schemas/CommentList.md"))
        self.assertNotIn("post.ext.card", notes())

    def test_api_319_author_leaves_on_the_four_lanes_that_carry_them(self) -> None:
        # Scope corrected in the upgrade log 29/11/2026 after the example
        # captures: bio and join date on four lanes, listed count and
        # professional type on three, none on community rows or reply rows.
        for endpoint in AUTHOR_LANES:
            self.assertLedNote(endpoint, "post.ext.author_bio", "post.ext.author_joined_at")
        for endpoint in AUTHOR_STATS_LANES:
            self.assertLedNote(endpoint, "post.ext.author_listed_count", "post.ext.author_professional_type")
        self.assertLedNote("twitter/tweet", "null on a backup")
        for endpoint in ("twitter/community/tweets", "twitter/tweet/replies"):
            with self.subTest(endpoint=endpoint):
                self.assertNotIn("post.ext.author_bio", led_note(endpoint))
        self.assertLedNote("twitter/tweet", "`twitter/community/tweets` rows", "comment rows of `twitter/tweet/replies`")
        self.assertIn("post.ext.author_joined_at", ref("schemas/PostList.md"))

    def test_api_320_profile_leaves_are_not_promised_on_a_backup(self) -> None:
        # Batch 2 generates which source fills each leaf on twitter/profile.
        self.assertSection(
            "GET", "twitter/profile",
            "`author.ext.verification_type` and `author.ext.media_count` are filled whichever source answers",
            "null when some backups answer",
        )
        # The rebaselined lists (codebase-40, hotfix after batch 3) dropped
        # them; twitter/profile's still names bio_link, which @WhiteHouse
        # fills (req-vjaKFyoZqSFMYDJa). profile/about's text still does not
        # say which source fills each leaf.
        self.assertNote("twitter/profile", "`author.ext.bio_link`", "`http://wh.gov`")
        self.assertNote(
            "twitter/profile/about",
            "author.ext.verification_type", "author.ext.affiliates_count",
            "author.ext.affiliate_label", "author.ext.media_count",
        )
        for endpoint in ("twitter/profile", "twitter/profile/about"):
            with self.subTest(endpoint=endpoint):
                self.assertNotIn("predate", note(endpoint))
                self.assertNotIn("no sampled account", note(endpoint))
        self.assertNote("twitter/profile/about", "can be null when a backup answers")


class SearchWarnings(SkillCase):
    """The Reddit-only pagination warning left the other platforms. It was a
    runtime `_warnings` line, never skill text, so the check is that no other
    platform's search section talks about Reddit paging."""

    def test_api_321_no_reddit_paging_caveat_off_reddit(self) -> None:
        s = section("GET", "tiktok/search")
        self.assertTrue(s)
        self.assertNotIn("Reddit pagination", s)


class RedditRows(NoteCase):
    def test_api_322_comment_edit_time(self) -> None:
        for endpoint in ("reddit/post/comments", "reddit/search/comments"):
            self.assertSection("GET", endpoint, "edited_at")

    def test_api_323_post_leaves_on_every_post_lane(self) -> None:
        # Re-scoped 29/11/2026, published with batch 3 (d46858346): the leaves
        # only a backup sent are null whichever source answers.
        self.assertSection(
            "GET", "reddit/subreddit",
            "`ext.locked`, `ext.archived`, `ext.crosspost_count`, `ext.removed`, `ext.removed_by` and "
            "`flags.pinned` are not reported on this endpoint and are null",
            "never 0",
        )
        self.assertSection(
            "GET", "reddit/post",
            "`ext.locked`, `ext.archived`, `ext.award_count` and `ext.crosspost_count` are not reported on this endpoint and are null",
            "`flags.nsfw`",
        )
        # award_count too: null on 24 of 24 rows (req-VxoYFa4lB48UyHBj, 30/11).
        self.assertSection(
            "GET", "reddit/profile/posts",
            "`ext.locked`, `ext.archived`, `ext.award_count` and `ext.crosspost_count` are not reported here and are null",
        )
        # The search lanes keep them where the source sends them.
        self.assertSection("GET", "reddit/search", "`ext.locked`", "filled when the source that answered reports them", "never 0")
        self.assertSection("GET", "reddit/search", "Never filled", "`post.ext.locked`", "`post.ext.archived`")
        self.assertNotIn("never 0", note("reddit/search"))
        # Batch 3 generates the subreddit post_type and award_count, so that
        # half of the note retired; the other lanes' text is still silent.
        self.assertSection("GET", "reddit/subreddit", "`ext.post_type`", "`ext.award_count` are filled on nearly every row")
        self.assertNotIn("`reddit/subreddit`", notes())
        for endpoint in REDDIT_POST_LANES:
            if endpoint != "reddit/subreddit":
                self.assertNote(endpoint, "post.ext.post_type", "post.ext.link_domain")

    def test_api_324_titled_empty_thread_is_retried_not_cached(self) -> None:
        for endpoint in ("reddit/post", "reddit/post/comments"):
            self.assertNote(endpoint, "never cached", "next source")


class TikTokRows(NoteCase):
    def test_api_325_video_row_flags(self) -> None:
        for endpoint in ("tiktok/post", "tiktok/search", "tiktok/profile/videos"):
            self.assertNote(
                endpoint,
                "post.ext.created_by_ai", "post.ext.ran_as_ad",
                "post.ext.content_language", "post.ext.region",
                "null when the source sends no label",
            )

    def test_api_326_rows_already_exact_are_not_billed(self) -> None:
        self.assertSection("GET", "tiktok/search", "+1 a row made exact", "counts_approximate: false")
        self.assertNote("tiktok/search", "include=exact_counts", "counts_approximate: false", "no credit")


class YouTubeRows(NoteCase):
    def test_api_327_live_state_on_advanced_search(self) -> None:
        self.assertNote("youtube/search/advanced", "post.ext.live_broadcast", "`none`", "`live`", "`upcoming`")

    def test_api_328_channel_language(self) -> None:
        self.assertNote("youtube/channel", "author.ext.default_language")

    def test_api_329_email_route_and_no_false_queue(self) -> None:
        s = section("GET", "youtube/channel/about")
        for fragment in ("public_email_via", "public_email_verified", "bannerExternalUrl"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, s)
        self.assertNotIn("backup_queued", s)
        # Batch 2 generates what the two email leaves mean.
        authors = ref("schemas/Author.md")
        self.assertIn("`button` is the address behind the channel's View email address button", authors)
        self.assertIn("null when it was not checked on this call", authors)
        self.assertNotIn("`about` or `button`", note("youtube/channel/about"))
        self.assertNote("youtube/channel/about", "never as queued")


class FacebookRows(NoteCase):
    def test_api_330_page_links_are_served(self) -> None:
        for endpoint in FACEBOOK_PAGE_LANES:
            self.assertNote(endpoint, "fb.com", "/pages/", "/pg/", "http://")

    def test_api_331_profile_posts_shares(self) -> None:
        # Batch 2 generates it, so the notes row retired.
        self.assertSection("GET", "facebook/profile/posts", "its share count on `post.engagement.shares`")
        self.assertNotIn("post.engagement.shares", note("facebook/profile/posts"))

    def test_api_332_comments_from_any_post_link(self) -> None:
        self.assertNote("facebook/post/comments", "Reel", "feedback_id", "first try")

    def test_api_333_replies_return(self) -> None:
        self.assertSection("GET", "facebook/post/comment/replies", "expansion_token")

    def test_api_334_video_file_on_the_post(self) -> None:
        # Batch 3 generates the video-file rule (API-371), and the rebaselined
        # "not returned today" list no longer names media_urls, so the note
        # retired.
        s = section("GET", "facebook/post")
        self.assertIn("`post.content.media_urls` is the video file", s)
        self.assertIn("never the cover image", s)
        self.assertNotIn("`post.content.media_urls`", s.split("so not returned today:", 1)[-1].split(chr(10), 1)[0])
        self.assertNotIn("media_urls", note("facebook/post"))


class InstagramRows(NoteCase):
    def test_api_335_wrong_kind_link_names_the_endpoint(self) -> None:
        for endpoint in INSTAGRAM_POST_LANES:
            self.assertNote(endpoint, "free 400", "instagram/profile?handle=")
        self.assertNote("instagram/post", "/p/<code>/<word>/")


class LinkedInRows(NoteCase):
    def test_api_336_links_linkedin_uses(self) -> None:
        self.assertNote("linkedin/company", "organization-guest", "/school/", "`&`", "numeric company link")

    def test_api_337_member_and_company_links_cross_over(self) -> None:
        for endpoint in ("linkedin/profile", "linkedin/company"):
            self.assertNote(endpoint, "member link", "company link", "_warnings")

    def test_api_338_company_endpoints_look_the_id_up(self) -> None:
        # Batch 2 declares `url` and rewords `company_id`, so the notes row retired.
        for endpoint in LINKEDIN_COMPANY_LANES:
            self.assertSection(
                "GET", endpoint,
                "`url` (optional, string)", "a company page link, or its slug",
                "Provide at least one of `company_id`, `url`.",
            )
            with self.subTest(endpoint=endpoint):
                self.assertNotIn("looked up", note(endpoint))

    def test_api_339_ads_search_window(self) -> None:
        self.assertSection("GET", "linkedin/ads/search", "startDate", "endDate", "one year", "yesterday")

    def test_api_340_ad_impressions_band(self) -> None:
        self.assertNote(
            "linkedin/ad", "post.ext.ad.impressions", "`label`", "`min`", "`max`", "`by_country`",
            "post.content.media_urls",
        )


if __name__ == "__main__":
    unittest.main()
