"""The published skill covers the backend UPGRADE-LOG contract rows API-231
to API-314 (25/11/2026 to 27/11/2026).

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced (a path, a param, a field, a price, an error
reason), never by a sentence. Rows that change nothing an agent sends, reads
or pays for are listed in `NOT_SKILL_SURFACE` with the reason, so every id in
the range is accounted for by exactly one of the two.
"""

from __future__ import annotations

import json
import re
import unittest

from test_upgrade_log_sync import SkillCase, heading, read, ref, section


NOT_SKILL_SURFACE = {
    "API-260": "what the relevance judge reads before dropping a post; the `relevance=filter` request and its price are unchanged",
}

FIRST, LAST = 231, 314


def contract_tests() -> set[str]:
    ids: set[str] = set()
    for obj in globals().values():
        if isinstance(obj, type) and issubclass(obj, unittest.TestCase):
            for name in dir(obj):
                for m in re.finditer(r"api_((?:\d{3}_?)+)", name):
                    for n in re.findall(r"\d{3}", m.group(1)):
                        ids.add(f"API-{n}")
    return ids


def overview() -> str:
    return ref("api-overview.md")


def notes() -> str:
    """The hand-written endpoint notes in api-overview.md."""
    text = overview()
    start = text.find("## Endpoint Behaviour Notes")
    return text[start:] if start != -1 else ""


def note(endpoint: str) -> str:
    """The note rows that name one endpoint."""
    return "\n".join(l for l in notes().split("\n") if f"`{endpoint}`" in l)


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


class DryRunsAndQuotes(SkillCase):
    def test_api_231_discover_dry_run_returns_the_live_refusal(self) -> None:
        text = overview() + ref("prism.md")
        self.assertIn("data.refusal", text)
        self.assertIn("valid: false", text)
        self.assertIn("suggested_max_credits", text)
        self.assertIn("estimate.method", text)


class EmptyAnswersAreFree(SkillCase):
    def test_api_232_app_with_no_reviews_is_an_empty_list(self) -> None:
        for endpoint in ("app_store/app-reviews", "google_play/app-reviews"):
            self.assertSection("GET", endpoint, "has no reviews returns an empty list", "404")

    def test_api_234_naver_reviews_never_an_unverified_empty(self) -> None:
        self.assertSection("GET", "naver/place/reviews", "refunded 502 rather than an empty list")

    def test_api_233_tag_and_mention_searches_answer_empty_reason(self) -> None:
        for endpoint in (
            "twitter/search/hashtag", "twitter/search/mentions", "facebook/search/hashtag",
            "facebook/search/mentions", "instagram/search/mentions", "tiktok/search/mentions",
        ):
            self.assertSection("GET", endpoint, "empty_reason`, not a 404")
        self.assertSection("GET", "google/business/reviews", "`since`", "`query`", "empty_reason")

    def test_api_274_launch_with_no_echo_is_a_free_200(self) -> None:
        self.assertSection("GET", "prism/launch-echo", "computed.echo")
        self.assertRegex(section("GET", "prism/launch-echo"), r"`none`|\"none\"")

    def test_api_273_retweeters_unavailable_and_empty(self) -> None:
        self.assertSection("GET", "twitter/tweet/retweeters", "unavailable_accounts")
        self.assertIn("no_matches", note("twitter/tweet/retweeters"))

    def test_api_282_github_issue_slots(self) -> None:
        self.assertSection("GET", "github/repo/top-issues", "basis")
        self.assertSection("GET", "github/repo/dossier", "body_truncated", "10,000")


class PrismComposites(SkillCase):
    def test_api_235_failed_legs_named_in_warnings(self) -> None:
        self.assertRegex(ref("prism.md"), r"leg[^\n]*`_warnings`|`_warnings`[^\n]*leg")
        self.assertIn("refund floor", overview() + ref("prism.md"))

    def test_api_236_today_moves_to_yesterday(self) -> None:
        self.assertSection("GET", "prism/brand-mentions", "coverage", "partial_failure", "yesterday")
        self.assertSection("GET", "prism/demand-signals", "yesterday")
        self.assertRegex(note("prism/demand-signals") + note("prism/crisis-radar"), r"last day")

    def test_api_238_answers_json_mode(self) -> None:
        self.assertSection("GET", "prism/answers", "stream=false", "application/json", "premium_credits")
        self.assertIn("Idempotency-Key", note("prism/answers"))

    def test_api_239_ai_visibility_params_and_fields(self) -> None:
        self.assertSection(
            "GET", "prism/ai-visibility",
            "`aliases`", "`exclude_names`", "visibility_interval", "prompts_not_run", "Grok",
        )

    def test_api_240_earned_media_owned_domains(self) -> None:
        self.assertSection("GET", "prism/earned-media", "`brand_domains`", "excluded_owned_media")

    def test_api_241_launch_echo_leads_comment_leads(self) -> None:
        self.assertRegex(note("prism/launch-echo"), r"hyphen")
        self.assertRegex(note("prism/leads"), r"off-topic")
        self.assertSection("GET", "prism/comment-leads", "`offer`")

    def test_api_242_creator_vet_author_identity(self) -> None:
        self.assertSection("GET", "prism/creator-vet", "`author_identity`", "hash")

    def test_api_247_overlap_insufficient_and_named_refusals(self) -> None:
        self.assertSection("GET", "prism/audience-overlap", "insufficient", "`author_identity`")
        self.assertIn("names its parameter", note("prism/reputation"))

    def test_api_249_prism_comments_reddit_post(self) -> None:
        self.assertSection("GET", "prism/comments", "data.post", "deleted")

    def test_api_275_creator_card_identity_check(self) -> None:
        self.assertSection("GET", "prism/creator-card", "verify", "unverified_followers", "linked_handles")

    def test_api_276_find_accounts_name_match(self) -> None:
        self.assertSection("GET", "prism/find-accounts", "0.65", "name_match")

    def test_api_277_handle_audit_set_apart(self) -> None:
        self.assertSection("GET", "prism/handle-audit", "set_apart", "subject_guard")

    def test_api_278_share_of_voice_web_scope(self) -> None:
        self.assertSection("GET", "prism/share-of-voice", "`web_keywords`", "`web_exclude`")

    def test_api_280_format_lift_pages(self) -> None:
        self.assertSection("GET", "prism/format-lift", "`pages`", "pages_read", "classified")


class WalksPagingAndLabels(SkillCase):
    def test_api_237_page_error_resume_and_unknown_total(self) -> None:
        text = overview()
        self.assertIn("page_error", text)
        self.assertRegex(text, r"`total` is `null`")

    def test_api_255_reddit_deep_read_bills_judging(self) -> None:
        self.assertSection("GET", "reddit/search", "per started 25 rows", "`relevance_threshold`")
        self.assertIn("never drops a row", note("reddit/search"))

    def test_api_256_g2_cap_covers_labelled_page(self) -> None:
        self.assertSection("GET", "g2/reviews", "`max_credits`", "incentivized")

    def test_api_257_label_retry_after_seconds(self) -> None:
        text = overview()
        self.assertIn("retry_after_seconds", text)
        self.assertIn("labels_unjudged", text)
        self.assertIn("relevance_unjudged", text)

    def test_api_258_reddit_and_threads_comment_labels(self) -> None:
        for endpoint in ("reddit/profile/comments", "threads/post/comments"):
            self.assertSection("GET", endpoint, "`label`", "spam")

    def test_api_262_walk_reports_dates_gaps_and_depth(self) -> None:
        text = overview()
        for field in (
            "end_reason", "source_depth", "oldest_published_at", "newest_published_at",
            "`gaps`", "rows_dropped_by_relevance",
        ):
            with self.subTest(field=field):
                self.assertIn(field, text)
        self.assertRegex(text, r"defaults? to 50 pages")

    def test_api_263_lanes_that_do_not_walk(self) -> None:
        self.assertIn("does not walk pages in one call", overview())

    def test_api_313_walk_request_id_on_the_ledger(self) -> None:
        text = overview()
        self.assertIn("walk_request_id", text)
        self.assertIn("metadata.walk_request_id", text)


class ErrorsAndTimeouts(SkillCase):
    def test_api_245_linkedin_ads_dates_refused(self) -> None:
        self.assertSection("GET", "linkedin/ads/search", "`startDate`", "`endDate`", "free 400")

    def test_api_246_paid_promotions_not_applied(self) -> None:
        self.assertSection("GET", "youtube/channel/videos", "`is_paid_promotions`", "not applied")

    def test_api_248_rank_scans_stopped_short(self) -> None:
        for endpoint in ("bing/rank", "duckduckgo/rank"):
            self.assertSection("GET", endpoint, "refunded 503", "found: false")

    def test_api_254_x_transcript_second_listen(self) -> None:
        self.assertSection("GET", "twitter/tweet/transcript", "transcript_unconfirmed", "second listen")

    def test_api_261_tiktok_no_captions_is_not_video_gone(self) -> None:
        self.assertRegex(note("tiktok/post/transcript"), r"no_captions[^\n]*video_gone|video_gone[^\n]*no_captions")

    def test_api_286_hackernews_tags_and_unknown_profile(self) -> None:
        self.assertSection("GET", "hackernews/search", "`tags`", "author_")
        self.assertIn("404", note("hackernews/profile"))

    def test_api_288_linkedin_404_suggestion(self) -> None:
        self.assertIn("details.suggestion", note("linkedin/profile"))

    def test_api_293_tiktok_video_route(self) -> None:
        self.assertSection("GET", "tiktok/post", "download_media", "download_media_urls")
        self.assertIn("retry_with", note("tiktok/post"))

    def test_api_297_extended_reviews_client_timeout(self) -> None:
        self.assertRegex(note("google/business/extended-reviews"), r"110 s")

    def test_api_300_youtube_transcript_video_gone(self) -> None:
        self.assertSection("GET", "youtube/video/transcript", "video_gone")

    def test_api_301_web_scrape_broken_certificate(self) -> None:
        self.assertRegex(note("web/scrape"), r"certificate[^\n]*url_unreachable")

    def test_api_304_306_envelope_before_the_platform_timeout(self) -> None:
        errors = ref("errors.md")
        self.assertIn("54 s", errors)
        self.assertIn("Retry-After: 5", errors)
        self.assertIn("500 ms", errors)

    def test_api_305_reddit_huge_threads_and_old_cursors(self) -> None:
        text = note("reddit/post/comments")
        self.assertIn("1,000", text)
        self.assertIn("free 400", text)


class PlatformFields(SkillCase):
    def test_api_243_language_names_and_period_words(self) -> None:
        self.assertSection("GET", "google/keyword-volume", "'English'")
        self.assertSection("GET", "producthunt/leaderboard", "day, week, month and year")

    def test_api_244_walmart_sorts_routed(self) -> None:
        self.assertSection("GET", "walmart/reviews", "rating_high_low", "rating_low_high", "recent")

    def test_api_250_subreddit_rules_status(self) -> None:
        self.assertSection("GET", "reddit/subreddit/details", "rules_status", "not_reported")

    def test_api_251_linkedin_comments_read_from(self) -> None:
        self.assertSection("GET", "linkedin/post/comments", "read_from")

    def test_api_252_ad_text_kind_and_templates(self) -> None:
        self.assertSection("GET", "google/company/ads", "text_kind", "advertiser_id")
        self.assertIn("text_is_template", note("facebook/adlibrary/company/ads"))

    def test_api_253_on_page_micromarkup(self) -> None:
        self.assertIn("has_micromarkup", note("on_page/page"))

    def test_api_259_reddit_comments_totals(self) -> None:
        self.assertSection("GET", "reddit/post/comments", "comments_total", "replies_not_loaded")

    def test_api_264_reply_walk_outside_thread(self) -> None:
        self.assertIn("outside_thread", note("twitter/tweet/replies"))

    def test_api_265_x_search_windows_to_the_second(self) -> None:
        self.assertSection("GET", "twitter/search/tweets", "to the second")
        self.assertRegex(note("youtube/search/advanced"), r"window[^\n]*free")

    def test_api_266_x_walks_never_repeat_a_post(self) -> None:
        self.assertIn("already_seen", note("twitter/search/tweets"))
        self.assertIn("twitter/user/tweets", note("twitter/search/tweets"))

    def test_api_267_vs_creator_peers(self) -> None:
        self.assertSection("GET", "twitter/search/tweets", "peers", "creator_baseline")

    def test_api_268_exact_handle_first(self) -> None:
        self.assertRegex(section("GET", "twitter/search/users"), r"first")

    def test_api_269_270_retweets_and_quoted_posts(self) -> None:
        self.assertSection("GET", "twitter/search/tweets", "retweeted_post", "quoted_post")
        self.assertSection("GET", "twitter/user/tweets", "quoted_post")

    def test_api_272_article_preview(self) -> None:
        self.assertIn("article_preview", ref("twitter.md"))

    def test_api_279_facebook_ads_advertiser_match(self) -> None:
        self.assertSection(
            "GET", "facebook/adlibrary/company/ads", "advertiser_match", "advertiser_candidates", "`pageId`",
        )

    def test_api_281_profile_full_pages(self) -> None:
        for endpoint in ("instagram/profile/full", "linkedin/profile/full"):
            self.assertSection("GET", endpoint, "`pages`")

    def test_api_283_github_issue_types(self) -> None:
        self.assertSection("GET", "github/repo/issues", "`type`", "total", "429")

    def test_api_285_npm_downloads(self) -> None:
        self.assertSection("GET", "npm/package", "downloads_weekly", "downloads_monthly")

    def test_api_287_producthunt_launches_partial(self) -> None:
        self.assertSection("GET", "producthunt/product", "launches_partial", "include_launches")

    def test_api_290_linkedin_ugcpost_urls(self) -> None:
        self.assertSection("GET", "linkedin/post", "ugcPost")

    def test_api_291_linkedin_company_posts_page_size(self) -> None:
        self.assertSection("GET", "linkedin/company/posts", "`max_pages`")
        self.assertRegex(section("GET", "linkedin/company/posts"), r"\b10\b")

    def test_api_292_reddit_profile_partial_history(self) -> None:
        self.assertSection("GET", "reddit/profile/posts", "partial_history")

    def test_api_294_web_scrape_served(self) -> None:
        self.assertSection("GET", "web/scrape", "served")

    def test_api_295_reels_missing_views(self) -> None:
        self.assertSection("GET", "instagram/search/reels", "date_posted", "view count")

    def test_api_296_x_search_operators(self) -> None:
        self.assertSection("GET", "twitter/search/tweets", "-filter:replies", "conversation_id:")

    def test_api_298_bing_market_mapping(self) -> None:
        self.assertIn("`market`", note("bing/search"))

    def test_api_299_linkedin_activity_null_time(self) -> None:
        self.assertIn("null", note("linkedin/profile/activity"))

    def test_api_302_youtube_handle_takes_a_link(self) -> None:
        self.assertRegex(note("youtube/channel/videos"), r"link sent as `handle`")

    def test_api_303_instagram_embed_links(self) -> None:
        self.assertIn("/embed/", note("instagram/post"))
        self.assertSection("GET", "instagram/post/stats", "embed")


class NewEndpoints(SkillCase):
    def test_api_271_307_tweet_quotes(self) -> None:
        self.assertSection("GET", "twitter/tweet/quotes", "`url`", "coverage", "counter", "unmatched", "`cursor`")
        self.assertIn(" - 0-1 credits", heading("GET", "twitter/tweet/quotes"))
        self.assertRegex(section("GET", "twitter/tweet/quotes"), r"free")

    def test_api_284_github_star_history(self) -> None:
        self.assertSection("GET", "github/repo/star-history", "`url`", "cumulative_stars", "coverage")
        self.assertIn(" - 1 credit", heading("GET", "github/repo/star-history"))

    def test_api_289_linkedin_post_reposters(self) -> None:
        self.assertSection("GET", "linkedin/post/reposters", "`url`", "`cursor`", "total")
        self.assertIn(" - 5 credits", heading("GET", "linkedin/post/reposters"))


class TikTokSoundsAndTrends(SkillCase):
    def test_api_308_trending_local_country(self) -> None:
        self.assertSection("GET", "tiktok/trending", "`country`", "dropped_other", "row_filtered")

    def test_api_309_transcript_spoken_language(self) -> None:
        self.assertSection("GET", "tiktok/post/transcript", "pcm", "video_too_long", "10 credits")

    def test_api_310_sound_filter(self) -> None:
        for endpoint in ("tiktok/search", "tiktok/search/top", "tiktok/search/hashtag"):
            self.assertSection("GET", endpoint, "`sound`")
        self.assertSection("GET", "tiktok/song/videos", "`min_views`", "`max_pages`", "popularity")

    def test_api_311_song_matched_song_id(self) -> None:
        self.assertSection("GET", "tiktok/song", "matched_song_id")

    def test_api_312_adoption_by_country(self) -> None:
        for endpoint in ("tiktok/song/videos", "tiktok/search/hashtag"):
            self.assertSection("GET", endpoint, "adoption")


class CountryJoins(SkillCase):
    def test_api_314_include_country_on_threads_bluesky_facebook(self) -> None:
        self.assertSection("GET", "threads/search", "author_country", "2 credits per author")
        self.assertSection("GET", "bluesky/search", "author_country", "author_location", "langs")
        self.assertSection("GET", "bluesky/user/posts", "langs")
        self.assertSection("GET", "facebook/search/posts", "author_country", "1 credit per author")


class CatalogueCarriesTheNewEndpoints(SkillCase):
    def test_new_endpoints_are_in_the_catalogue_with_a_price(self) -> None:
        catalogue = {e["id"]: e for e in json.loads(read("assets/endpoints.json"))["endpoints"]}
        for endpoint in ("twitter/tweet/quotes", "github/repo/star-history", "linkedin/post/reposters"):
            with self.subTest(endpoint=endpoint):
                self.assertIn(endpoint, catalogue)
                self.assertIn("cost", catalogue[endpoint])


if __name__ == "__main__":
    unittest.main()
