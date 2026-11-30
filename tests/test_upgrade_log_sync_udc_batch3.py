"""The published skill covers the backend UPGRADE-LOG contract rows API-363
to API-427: the third upstream-data-completeness batch and the YouTube email
work, deployed and smoked 30/11/2026 (backend commits d46858346 and
c9af7c8a8). Fourteen new endpoints; 820 in all.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a sentence. Most of the batch is in the
generated sections and schemas; what is not lives in the hand-written
"Endpoint Behaviour Notes" of api-overview.md, found by the endpoint it names.
Facts the notes promise were checked live on 30/11/2026 (request ids below).
"""

from __future__ import annotations

import json
import re
import unittest

from test_upgrade_log_sync import endpoint_catalogue, ref, section
from test_upgrade_log_sync_udc_wave import NoteCase, note, notes

FIRST, LAST = 363, 427

NOT_SKILL_SURFACE: dict[str, str] = {
    "API-381": "rescue rows keep leaves the lead already fills; no new leaf, param or price",
    "API-383": "a backup's timeout floor; no price or leaf change",
    "API-388": "listening reads more of an X Article row before filtering, unbilled; no param, price or field",
    "API-390": "one backup's route and page size on page 1; the skill states no per-source page size",
    "API-396": "internal cost booking; no price or leaf change",
    "API-409": "corrected maps for leaves that already exist; no new leaf or param",
    "API-411": "a faster route for stories and highlights; no price or leaf change",
    "API-412": "internal cost booking; no price or leaf change",
    "API-417": "internal cost booking; no price or leaf change",
}

X_LIST_LANES = ("twitter/list/members", "twitter/list/followers", "twitter/community/members", "twitter/community/moderators")


def contract_tests() -> set[str]:
    ids: set[str] = set()
    for obj in globals().values():
        if isinstance(obj, type) and issubclass(obj, unittest.TestCase):
            for name in dir(obj):
                for m in re.finditer(r"api_((?:\d{3}_?)+)", name):
                    for n in re.findall(r"\d{3}", m.group(1)):
                        ids.add(f"API-{n}")
    return ids


def cost(endpoint: str) -> dict:
    return next(e["cost"] for e in endpoint_catalogue()["endpoints"] if e["id"] == endpoint and e["method"] == "GET")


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


class NewXEndpoints(NoteCase):
    def test_api_363_trends(self) -> None:
        self.assertSection("GET", "twitter/trends", "`country`", "`woeid`", "`limit`", "rank", "404")
        self.assertEqual((cost("twitter/trends")["min"], cost("twitter/trends")["max"]), (1, 1))

    def test_api_364_user_replies(self) -> None:
        self.assertSection("GET", "twitter/user/replies", "`handle`", "`cursor`", "in_reply_to_id", "in_reply_to_username")

    def test_api_365_tweet_thread(self) -> None:
        self.assertSection("GET", "twitter/tweet/thread", "`url`", "`id`", "oldest first", "_warnings", "404")

    def test_api_366_lists_and_communities(self) -> None:
        self.assertSection("GET", "twitter/list/members", "x.com/i/lists/", "`cursor`")
        self.assertSection("GET", "twitter/community/members", "x.com/i/communities/")
        self.assertSection("GET", "twitter/list/tweets", "`cursor`")
        for endpoint in X_LIST_LANES:
            with self.subTest(endpoint=endpoint):
                self.assertEqual((cost(endpoint)["model"], cost(endpoint)["max"]), ("metered", 4))
        self.assertEqual((cost("twitter/list/tweets")["model"], cost("twitter/list/tweets")["max"]), ("metered", 3))


class NewRedditEndpoints(NoteCase):
    def test_api_367_domain_posts(self) -> None:
        self.assertSection("GET", "reddit/domain/posts", "`domain`", "`sort`", "`timeframe`", "`after`", "reddit.com/domain/")

    def test_api_368_users_search(self) -> None:
        self.assertSection(
            "GET", "reddit/users/search",
            "`query`", "author.ext.accepting_followers", "author.ext.is_nsfw", "author.likes_count", "t2_",
        )


class Router(NoteCase):
    def test_api_369_reviewed_aliases(self) -> None:
        for alias in ("instagram/posts", "x/search", "tiktok/video", "trustpilot/business/reviews"):
            self.assertNote(alias, "Content-Location", "call that path directly next time")
        self.assertNote("x/search", "account/credits", "/v1/credits/balance", "404 with suggestions")


class FacebookRows(NoteCase):
    def test_api_370_post_links_on_profile_lanes(self) -> None:
        self.assertSection("GET", "facebook/profile", "_warnings")
        self.assertSection("GET", "facebook/group/posts", "profile/posts")

    def test_api_371_video_file_never_the_cover(self) -> None:
        self.assertSection("GET", "facebook/post", "never the cover image", "post.content.thumbnail_url")

    def test_api_373_ad_library_total_and_ad_keys(self) -> None:
        for endpoint in ("facebook/adlibrary/company/ads", "facebook/adlibrary/search/ads"):
            self.assertNote(endpoint, "`data.total`")  # 50001 on req-pw62c0PAj56uJtuu
        posts = ref("schemas/PostList.md")
        self.assertIn("collation_count", posts)
        self.assertSection("GET", "facebook/adlibrary/search/companies", "instagram_username", "instagram_followers")
        self.assertIn("page_verification", ref("schemas/Author.md"))

    def test_api_378_marketplace(self) -> None:
        self.assertSection("GET", "facebook/marketplace/item", "include=vehicle", "condition")
        self.assertSection("GET", "facebook/marketplace/category", "`category_id`")
        self.assertSection("GET", "facebook/marketplace/search", "`category_id`")

    def test_api_397_top_comments_group_and_ai_label(self) -> None:
        self.assertSection("GET", "facebook/post", "top_comments")
        self.assertSection("GET", "facebook/group/posts", "post.ext.group")
        self.assertSection("GET", "facebook/search/posts", "ai_label")

    def test_api_398_reels_tab_fallback(self) -> None:
        self.assertSection("GET", "facebook/profile/reels", "play_count", "_warnings")

    def test_api_401_services_checkins_marketplace_events(self) -> None:
        self.assertSection("GET", "facebook/profile", "services", "checkins_count")
        self.assertSection("GET", "facebook/event/details", "ticket")

    def test_api_420_video_id_frame_and_captions(self) -> None:
        # req-VLAllfdLZtZlWBRS: video_id, captions_url and a media entry.
        self.assertNote("facebook/post", "post.ext.video_id", "`width` and `height`", "post.ext.captions_url")
        # The reels section lists video_id itself since the rebaseline.
        self.assertSection("GET", "facebook/profile/reels", "`post.ext` {video_id}")


class PrismRows(NoteCase):
    def test_api_372_vet_sample_drops_commenter_ids(self) -> None:
        self.assertSection("GET", "prism/creator-vet", "author_identity", "comment_sample")

    def test_api_421_ai_labelled_share(self) -> None:
        # account.signals.ai_labelled_share on req-OQD4XfMeLl1F9PGo.
        for endpoint in ("prism/creators", "prism/discover"):
            self.assertNote(endpoint, "account.signals.ai_labelled_share", "null when none")


class XRows(NoteCase):
    def test_api_374_followers_include_verified(self) -> None:
        self.assertSection(
            "GET", "twitter/user/followers",
            "`include=verified`", "`author.verified`", "refunded when the page could not be matched",
        )

    def test_api_377_profile_include_details(self) -> None:
        self.assertSection(
            "GET", "twitter/profile",
            "`include=details` adds 1 credit, refunded when the account could not be looked up",
        )
        authors = ref("schemas/Author.md")
        for leaf in ("verified_since", "highlights_count"):
            with self.subTest(leaf=leaf):
                self.assertIn(leaf, authors)

    def test_api_379_account_row_leaves(self) -> None:
        self.assertSection("GET", "twitter/user/followers", "listed_count", "professional_type", "bio_link")
        self.assertSection("GET", "twitter/search/users", "affiliate_label")

    def test_api_380_edit_history(self) -> None:
        posts = ref("schemas/PostList.md")
        for leaf in ("edit_history_ids", "is_edited"):
            with self.subTest(leaf=leaf):
                self.assertIn(leaf, posts)

    def test_api_382_replies_sort_likes(self) -> None:
        # "Ranked by likes": an ordering defect is being fixed (codebase-69,
        # 30/11), so the skill's own notes never call the page most-liked.
        self.assertSection("GET", "twitter/tweet/replies", "`sort=likes`", "2 credits", "`since_id`")
        self.assertEqual(cost("twitter/tweet/replies")["max"], 6)
        self.assertNotIn("most-liked", notes())

    def test_api_419_community_author_fields(self) -> None:
        self.assertSection("GET", "twitter/community/tweets", "bio")
        self.assertSection("GET", "twitter/profile/about", "affiliat")


class RedditRows(NoteCase):
    def test_api_375_media_and_alt_text(self) -> None:
        self.assertSection("GET", "reddit/post", "`ext.media` lists the post's media", "poster_url")
        self.assertSection("GET", "reddit/profile/posts", "`ext.media` lists the post's media")
        self.assertIn("post.ext.media", ref("schemas/Post.md"))

    def test_api_376_include_media(self) -> None:
        for endpoint in ("reddit/subreddit", "reddit/search"):
            self.assertSection("GET", endpoint, "include=media")
        self.assertEqual(cost("reddit/subreddit")["max"], 30)

    def test_api_385_comment_author_karma(self) -> None:
        self.assertSection("GET", "reddit/search/comments", "author_karma", "author_joined_at")

    def test_api_386_profile_include_activity(self) -> None:
        self.assertSection("GET", "reddit/profile", "include=activity", "posts_count", "comments_count", "is_employee")
        self.assertEqual((cost("reddit/profile")["model"], cost("reddit/profile")["max"]), ("metered", 2))

    def test_api_387_subreddit_include_community(self) -> None:
        self.assertSection("GET", "reddit/subreddit/details", "include=community", "topics", "allowed_post_types", "is_quarantined")


class ThreadsRows(NoteCase):
    def test_api_384_threads_leaves(self) -> None:
        self.assertSection("GET", "threads/post", "include=related", "reply_control")
        comments = ref("schemas/CommentList.md")
        for leaf in ("reply_level", "liked_by_creator"):
            with self.subTest(leaf=leaf):
                self.assertIn(leaf, comments)


class InstagramRows(NoteCase):
    def test_api_389_popular_engagement(self) -> None:
        self.assertSection("GET", "instagram/search/popular", "include=engagement")

    def test_api_391_transcript_segments(self) -> None:
        self.assertSection("GET", "instagram/media/transcript", "include=segments")
        self.assertSection("GET", "facebook/post/transcript", "include=segments", "64")
        self.assertEqual((cost("facebook/post/transcript")["model"], cost("facebook/post/transcript")["max"]), ("metered", 64))

    def test_api_392_subtitles(self) -> None:
        self.assertSection("GET", "instagram/post/stats", "subtitles_url", "subtitles_locale", "spoken_language")

    def test_api_393_sponsor_tags_and_ai_label(self) -> None:
        self.assertSection("GET", "instagram/profile/posts", "sponsor_tags", "ai_label")
        self.assertSection("GET", "instagram/search/reels", "sponsor_tags")
        self.assertSection("GET", "instagram/highlight/detail", "sponsored_disclosed")

    def test_api_394_transcript_description(self) -> None:
        self.assertSection("GET", "instagram/media/transcript", "include=description", "17")

    def test_api_395_profile_posts_counts(self) -> None:
        self.assertSection("GET", "instagram/profile/posts", "include=counts")

    def test_api_399_profile_reposts(self) -> None:
        self.assertSection("GET", "instagram/profile/reposts", "`handle`", "`user_id`", "`cursor`")

    def test_api_400_search_hashtags(self) -> None:
        self.assertSection("GET", "instagram/search/hashtags", "`query`")

    def test_api_402_switched_off_source_cursor(self) -> None:
        self.assertNote("cursor", "free 400", "start again from the first page")

    def test_api_403_music_and_usertags(self) -> None:
        self.assertSection("GET", "instagram/profile/posts", "music_id", "usertags", "include=audio", "include=tags")
        self.assertSection("GET", "instagram/reels/trending", "music_id")

    def test_api_404_broadcast_channels(self) -> None:
        self.assertSection("GET", "instagram/profile", "broadcast_channels", "account_type")

    def test_api_405_aspect_ratio_and_edits(self) -> None:
        self.assertSection("GET", "instagram/profile/posts", "aspect_ratio", "is_edited", "alt_text")
        self.assertSection("GET", "instagram/tagged", "aspect_ratio")

    def test_api_410_story_link_on_post(self) -> None:
        self.assertSection("GET", "instagram/post", "story")
        self.assertSection("GET", "instagram/post/stats", "story")


class TikTokRows(NoteCase):
    def test_api_406_profile_identity(self) -> None:
        self.assertSection("GET", "tiktok/profile", "`sec_uid`")
        self.assertIn("`author.ext.account_type`", ref("schemas/Author.md"))
        # Nike, Inc. on req-eFE8YfFL2pbxl76e.
        self.assertNote("tiktok/profile", "author.ext.company_name")

    def test_api_407_locations(self) -> None:
        self.assertSection("GET", "tiktok/search/locations", "location_id")
        self.assertIn("post.ext.place", ref("schemas/PostList.md"))

    def test_api_408_ad_library_audience(self) -> None:
        self.assertSection("GET", "tiktok/adlibrary/ad", "objective", "industry", "targeting")
        self.assertIn("ad.subject", ref("schemas/PostList.md"))

    def test_api_422_counts_approximate(self) -> None:
        self.assertSection("GET", "tiktok/post", "include=exact_counts", "counts_approximate")

    def test_api_423_transcript_caption_file(self) -> None:
        self.assertEqual((cost("tiktok/post/transcript")["min"], cost("tiktok/post/transcript")["max"]), (10, 10))

    def test_api_424_cross_platform_handles_and_slides(self) -> None:
        posts = ref("schemas/PostList.md")
        for leaf in ("author_instagram_handle", "collaborators", "mentioned_user_ids"):
            with self.subTest(leaf=leaf):
                self.assertIn(leaf, posts)
        self.assertSection("GET", "tiktok/song/videos", "author_instagram_handle")


class YouTubeRows(NoteCase):
    def test_api_413_video_include_details(self) -> None:
        self.assertSection("GET", "youtube/video", "include=details", "chapters", "music_credits", "caption_languages", "outbound_links")
        self.assertEqual(cost("youtube/video")["max"], 3)

    def test_api_418_community_linked_video(self) -> None:
        self.assertSection("GET", "youtube/community-post", "linked_video", "counts_approximate")

    def test_api_425_button_only_email(self) -> None:
        self.assertSection(
            "GET", "youtube/channel/about",
            "- `email_source` (optional, enum: button)", "public_email_revealed_at", "0 credits",
        )
        self.assertIn("public_email_revealed_at", ref("schemas/Author.md"))

    def test_api_426_unique_emails(self) -> None:
        self.assertSection(
            "GET", "youtube/channel/about",
            "- `unique_emails` (optional, enum: true)", "charges each address once per account", "public_email_repeat",
        )

    def test_api_427_jobs_csv_export(self) -> None:
        self.assertSection("GET", "prism/jobs/{job_id}", "`/export`", "free", "public_email_repeat")


class LinkedInRows(NoteCase):
    def test_api_414_profile_posts_depth(self) -> None:
        self.assertSection("GET", "linkedin/profile/posts", "accepts up to 100")

    def test_api_415_document_and_poll(self) -> None:
        self.assertSection("GET", "linkedin/company/posts", "post.ext.document", "post.ext.poll")

    def test_api_416_related_pages(self) -> None:
        self.assertSection("GET", "linkedin/company", "include=related")
        self.assertSection("GET", "linkedin/company/by-domain", "phone")


class HeldSurfaceStaysOut(NoteCase):
    def test_contact_walk_stays_held_on_the_new_rows(self) -> None:
        # API-425's "Not with include=contacts" clause goes with the hold.
        self.assertNotIn("include=contacts", section("GET", "youtube/channel/about"))
        about = next(e for e in endpoint_catalogue()["endpoints"] if e["id"] == "youtube/channel/about")
        self.assertNotIn("contacts", json.dumps(about))


if __name__ == "__main__":
    unittest.main()
