"""The published skill covers the backend UPGRADE-LOG contract rows API-341
to API-362: the second upstream-data-completeness batch, deployed and smoked
29/11/2026 (backend commit ceb7610e2). No new endpoints.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a sentence. Most of the batch is in the
generated sections and schemas; what is not lives in the hand-written
"Endpoint Behaviour Notes" of api-overview.md, found by the endpoint it names.
"""

from __future__ import annotations

import unittest

import re

from test_upgrade_log_sync import ref, section
from test_upgrade_log_sync_udc_wave import NoteCase, note

import test_upgrade_log_sync_udc_wave as _wave

NOT_SKILL_SURFACE: dict[str, str] = {}

FIRST, LAST = 341, 362

TIKTOK_CAPTION_LANES = (
    "tiktok/post",
    "tiktok/profile/videos",
    "tiktok/search",
    "tiktok/search/top",
    "tiktok/search/hashtag",
    "tiktok/song/videos",
    "tiktok/collection/videos",
    "tiktok/location/posts",
)

INSTAGRAM_ROSTER_LANES = (
    "instagram/followers",
    "instagram/following",
    "instagram/post/likers",
    "instagram/comment/likers",
    "instagram/similar",
    "instagram/search/profiles",
)

YOUTUBE_CHANNEL_LANES = ("youtube/channel", "youtube/channel/about", "youtube/channel/videos")

LINKEDIN_COMPANY_LANES = _wave.LINKEDIN_COMPANY_LANES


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
    def test_each_id_is_tested_or_excused(self) -> None:
        tested = contract_tests()
        missing = [
            f"API-{n}" for n in range(FIRST, LAST + 1)
            if f"API-{n}" not in tested and f"API-{n}" not in NOT_SKILL_SURFACE
        ]
        self.assertEqual(missing, [])


class InstagramRows(NoteCase):
    def test_api_341_comment_flags(self) -> None:
        self.assertSection(
            "GET", "instagram/post/comments",
            "`comment.flags.pinned`", "`comment.flags.created_by_creator`",
            "`comment.ext.author_private`", "`comment.ext.author_id`", "`data._warnings` then names them",
        )

    def test_api_342_tagged_counts(self) -> None:
        self.assertSection(
            "GET", "instagram/tagged",
            "`post.engagement.shares`", "`post.engagement.saves`", "`post.ext.repost_count`",
            "`post.ext.location`", "`post.ext.usertags`", "`post.ext.sponsored_disclosed`",
            "`data._warnings` names it",
        )

    def test_api_343_hashtag_counts(self) -> None:
        self.assertSection(
            "GET", "instagram/search/hashtag",
            "`post.engagement.shares`", "`post.ext.repost_count`", "`post.ext.remix_count`", "`data._warnings` says so",
        )

    def test_api_344_reels_include_counts(self) -> None:
        self.assertSection(
            "GET", "instagram/search/reels",
            "`include=counts` adds 1 credit per reel whose counts it filled, at most 30 a page",
            "with `include=engagement` too each reel is looked up once",
            "`post.ext.remix_count`",
        )

    def test_api_345_reels_share_gap_warning(self) -> None:
        self.assertSection(
            "GET", "instagram/search/reels",
            "filled on a plain call only when the source that answered carries it, and `data._warnings` says so",
        )

    def test_api_346_roster_private_and_latest_story(self) -> None:
        # Two of the six sections name `private` only in the "+N more" list,
        # which does not say every row carries it, so a note states it.
        for endpoint in INSTAGRAM_ROSTER_LANES:
            with self.subTest(endpoint=endpoint):
                self.assertTrue(section("GET", endpoint), endpoint)
                self.assertIn("`author.private`", section("GET", endpoint) + note(endpoint))
            self.assertNote(endpoint, "`author.private` is on every row")
        for endpoint in ("instagram/post/likers", "instagram/search/profiles"):
            self.assertNote(endpoint, "author.ext.latest_story_at")


class RedditRows(NoteCase):
    def test_api_347_community_size_and_icon(self) -> None:
        for schema in ("schemas/Post.md", "schemas/PostList.md"):
            text = ref(schema)
            for leaf in ("`post.ext.subreddit_subscribers`", "`post.ext.subreddit_icon_url`"):
                with self.subTest(schema=schema, leaf=leaf):
                    self.assertIn(leaf, text)
            self.assertIn("Null on a post to a person's own profile page", text)

    def test_api_348_post_type_on_every_search_row(self) -> None:
        for endpoint in ("reddit/search", "reddit/subreddit/search"):
            self.assertNote(endpoint, "post.ext.post_type", "null only when the row does not say")


class TikTokRows(NoteCase):
    def test_api_349_caption_files(self) -> None:
        for schema in ("schemas/Post.md", "schemas/PostList.md"):
            text = ref(schema)
            with self.subTest(schema=schema):
                self.assertIn("`post.ext.captions`", text)
                self.assertIn("language, auto_generated, format, url, expires_at", text)
        for endpoint in TIKTOK_CAPTION_LANES:
            with self.subTest(endpoint=endpoint):
                self.assertTrue(section("GET", endpoint), endpoint)


class YouTubeRows(NoteCase):
    def test_api_350_is_short(self) -> None:
        # Batch 3's section names the include blocks, not every leaf; the
        # Post schema pins is_short to youtube/video.
        self.assertTrue(section("GET", "youtube/video"))
        self.assertIn("| `post.ext.is_short` | boolean\|null | youtube/video: true when the video is a YouTube Short. |", ref("schemas/Post.md"))

    def test_api_351_transcript_languages(self) -> None:
        self.assertSection(
            "GET", "youtube/video/transcript",
            "`include=languages`", "`data.available_languages`", "`auto_generated`",
        )

    def test_api_352_segment_keys_and_speech_rate(self) -> None:
        self.assertSection("GET", "youtube/video/transcript", "offset number", "speechRate number")
        self.assertNote(
            "youtube/video/transcript",
            "`offset`", "`duration`", "`lang`", "`wordCount`", "words per minute", "`startMs`",
        )

    def test_api_353_subtitles_language(self) -> None:
        self.assertSection("GET", "youtube/video/subtitles", "- `language` (optional, string)")

    def test_api_354_subtitles_track_flags(self) -> None:
        self.assertSection("GET", "youtube/video/subtitles", "`is_auto_generated`", "`is_translation`")

    def test_api_355_video_link_on_channel_lanes(self) -> None:
        for endpoint in YOUTUBE_CHANNEL_LANES:
            self.assertNote(endpoint, "watch?v=", "youtu.be/", "/shorts/", "/live/", "free 400")

    def test_api_356_popular_for_small_channels(self) -> None:
        self.assertSection(
            "GET", "youtube/channel/videos",
            "most viewed first, and data._warnings says so", "400 INVALID_REQUEST at 0 credits",
        )

    def test_api_357_channel_owner_comments(self) -> None:
        self.assertIn("`comment.ext.is_channel_owner`", ref("schemas/CommentList.md"))
        self.assertSection("GET", "youtube/video/comments", "is_channel_owner")
        self.assertTrue(section("GET", "youtube/video/comment/replies"))


class LinkedInRows(NoteCase):
    def test_api_358_url_or_company_id(self) -> None:
        for endpoint in LINKEDIN_COMPANY_LANES:
            self.assertSection(
                "GET", endpoint,
                "`company_id` (optional, string)", "`url` (optional, string)",
                "Provide at least one of `company_id`, `url`.",
            )


class EngineRows(NoteCase):
    def test_api_359_nsfw_and_ai_labelled(self) -> None:
        s = section("GET", "prism/discover")
        for fragment in ("- `nsfw` (optional", "- `ai_labelled` (optional", "kept by exclude and dropped by only"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, s)

    def test_api_360_engine_reads(self) -> None:
        self.assertNote(
            "prism/discover",
            "`link_domains`", "Reddit link post", "`media_type`", "`/pg/`", "graph id",
            "LinkedIn country hosts", "`x.com/i/`", "X Article",
        )

    def test_api_361_account_joined_at(self) -> None:
        self.assertNote("prism/discover", "`view=accounts`", "`account.joined_at`", "YYYY-MM-DD")

    def test_api_362_language_fallback(self) -> None:
        for endpoint in ("prism/creators", "prism/discover"):
            self.assertNote(endpoint, "`account.languages`", "`post.ext.content_language`", "`und`")


if __name__ == "__main__":
    unittest.main()
