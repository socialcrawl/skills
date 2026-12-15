"""The published skill covers the backend UPGRADE-LOG contract rows API-455
to API-475: the brand-report wave, deployed in 000d86beb and smoked
01/12/2026, plus the Discover dry-run `next_step` fix in 971b197c3.

Same contract as `test_upgrade_log_sync.py`: each test pins one `API-NNN` row
by the fact it introduced, never by a sentence. The endpoint lanes (466 to
475) are in the generated sections. The Discover run routes (455 to 465) are
not registry endpoints, so their facts live in the hand-written "Discover Runs"
part of `references/api-overview.md`, checked live with the dev key on
01/12/2026 (status read, `results.csv`, `comments.csv`, the `results.jsonl`
trailer, a `POST runs/{run_id}/comments` dry run and a Discover dry run).

Parts of rows that are not published, with the reason:
- API-463: comments landing per post, stage C's four slices of five posts and
  `include=interest` running after the searches are internal pacing with no
  param, field or price; the `x-client-tag` part is published and pinned.
- API-467: TikTok's `comment.url` is not published. Its `?comment_id=` link
  opens the post, not the comment, and DR-TT-126 sets it back to null; only
  Facebook's link is published.
"""

from __future__ import annotations

import re
import unittest

from test_upgrade_log_sync import endpoint_catalogue, read, ref, section
from test_upgrade_log_sync_udc_batch3 import cost
from test_upgrade_log_sync_udc_wave import NoteCase, note

FIRST, LAST = 455, 475

# Every row in this range teaches an agent something.
NOT_SKILL_SURFACE: dict[str, str] = {}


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


def discover_runs() -> str:
    """The "Discover Runs" part of api-overview.md, up to the schedules."""
    text = ref("api-overview.md")
    start = text.find("## Discover Runs (`/v1/prism/discover/runs/*`)")
    end = text.find("## Discover Schedules", start)
    return text[start:end] if start != -1 and end != -1 else ""


def route_row(route: str) -> str:
    """The table row of one run route (its first cell starts with the route)."""
    return next((l for l in discover_runs().split("\n") if l.startswith(f"| `{route}`")), "")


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


class RunCase(NoteCase):
    def assertRoute(self, route: str, *fragments: str) -> None:
        row = route_row(route)
        self.assertTrue(row, f"no Discover Runs row for {route}")
        for fragment in fragments:
            with self.subTest(route=route, fragment=fragment):
                self.assertIn(fragment, row)

    def assertRuns(self, *fragments: str) -> None:
        text = discover_runs()
        self.assertTrue(text, "no Discover Runs section")
        for fragment in fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)


class DiscoverRunRoutes(RunCase):
    def test_api_455_status_read(self) -> None:
        self.assertRoute(
            "GET /v1/prism/discover/runs/{run_id}/status",
            "(`next.poll_url`)", "a few KB however large the run", "no rows and no summary",
            "`wait_s` works as on the run read", "`/v1/prism/creators/runs/{run_id}/status`",
        )
        self.assertRuns("Poll `data.next.poll_url`, the light status read")
        self.assertIn("a run you poll at `data.next.poll_url`", read("SKILL.md"))

    def test_api_456_notify_url(self) -> None:
        self.assertSection(
            "POST", "prism/discover",
            "`notify_url`", "an https URL on a public host", "one signed POST each time the run settles",
            "completed, partial, paused, failed or cancelled", "run_id, status, stopped_because and credits_spent",
            "x-socialcrawl-signature", "data.notify.secret",
        )
        self.assertEqual(param("prism/discover", "notify_url", "POST")["type"], "string")
        self.assertNotIn("notify_url", {p["name"] for p in entry("prism/discover")["params"]})

    def test_api_457_named_stages_and_time_left(self) -> None:
        self.assertRuns(
            "`data.run.progress.stages`", "`reading_comments`", "`waiting`", "`stopped` or `done`",
            "`current_stage`", "read `stages`, not the older letter-keyed `stage`",
            "`rows_judging`", "`rows_held`", "`rows_collected`", "`note`", "`eta_s`", "`eta_basis`",
            "`posts_selected`", "`posts_walked`", "`posts_attached`", "`stored_unattached_pages`", "`count_bases`",
            "Every answer of these routes carries `credits_remaining`",
        )

    def test_api_458_read_overrides_and_extra_summaries(self) -> None:
        self.assertRoute(
            "GET /v1/prism/discover/runs/{run_id}",
            "`format` (`evidence`, `compact` or `text`) and `fields`", "shape this read only",
            "`summary` is `full` (default), `kept`", "or `none`",
            "`summary_extra=by_week,top_terms`", "the stance split and mean sentiment",
            "the 20 hashtags and 20 words", "`partial: true`",
        )
        self.assertRuns("`did_you_mean`", "`allowed`")
        # The old line forbade `fields` on every run route.
        self.assertNotIn("send no `dry_run` or `fields` here", discover_runs())

    def test_api_459_kind_on_every_export_line(self) -> None:
        self.assertRoute(
            "GET /v1/prism/discover/runs/{run_id}/results.jsonl",
            "Every line names what it is in `kind`", "`post`", "`account`", "`warning`", "`removed`",
            '`{"kind":"trailer","complete":true,"status":"completed"}`', '"next_cursor"',
            "U+2028, U+2029 and U+0085", "`engagement.percentile`",
        )
        self.assertNotIn('The last line is `{"complete":true}`', discover_runs())

    def test_api_460_csv_exports(self) -> None:
        self.assertRoute(
            "GET /v1/prism/discover/runs/{run_id}/results.csv",
            "`language_source`", "`country_known`", "`author_display_name`", "`stance_best`",
            "one `question.<id>` column per question", "RFC 4180", "UTF-8 byte order mark",
            "starts with an apostrophe", "`X-Run-Complete: false`", "`X-Next-Cursor`",
            "a free 400 `csv_posts_only`", "creator runs included",
        )
        self.assertRoute(
            "GET /v1/prism/discover/runs/{run_id}/comments.csv",
            "`post_id` (the row's `id`)", "`comment_id`", "same parameters, cursor and headers as `results.csv`",
        )

    def test_api_461_comments_for_a_finished_run(self) -> None:
        self.assertRoute(
            "POST /v1/prism/discover/runs/{run_id}/comments",
            "a settled posts run", "`top_posts`", "`per_post`", "`platforms`", "`labels`", "`max_credits`",
            "`dry_run` (a free quote", "Answers `202`", "stored pages replay free",
            "`409 run_running`", "`409 run_has_unsent_work`",
        )

    def test_api_462_attach_stored_pages_and_cancel_count(self) -> None:
        self.assertRoute(
            "POST /v1/prism/discover/runs/{run_id}/resume",
            '`{ "attach_stored_only": true }`', "sends nothing, bills nothing and keeps the run's status",
            "`data.attached`",
        )
        self.assertRoute(
            "DELETE /v1/prism/discover/runs/{run_id}",
            "Stored comment pages on no row yet", "`include=interest` calls not run", "`next_step`",
        )

    def test_api_463_run_charges_keep_the_client_tag(self) -> None:
        tag_row = next(l for l in ref("api-overview.md").split("\n") if l.startswith("| `x-client-tag: <name>` header |"))
        self.assertIn("A Prism discover run keeps the tag of the request that started it", tag_row)
        self.assertIn("searches, comment pages and judging", tag_row)
        self.assertNotIn("a Prism discover run's searches, scheduled monitor runs", tag_row)
        # The backend's client-tag docs test reads this row for both words.
        self.assertRegex(tag_row, r"(?i)discover")
        self.assertRegex(tag_row, r"(?i)monitor")
        skill = read("SKILL.md")
        self.assertNotIn("a run's own searches are not tagged", skill)
        self.assertIn("which the run's searches, comment pages and judging keep", skill)

    def test_api_464_row_fields(self) -> None:
        self.assertRuns(
            "`language_source` (`detected`, `platform`, or `requested`", "`author.display_name` and `author.url`",
            "`username: null`", "`container`", "`judgments.stance` carries `best` and `scores` beside `label`",
            "`geo.country.known` is true when the country's confidence is 0.3 or more", "`summary.geo.known`",
            "warns how many kept rows have no date",
        )

    def test_api_465_recommended_cap(self) -> None:
        self.assertRuns(
            "`recommended_max_credits` (the expected cost x 2, between the minimum and `suggested_max_credits`)",
            "its `next_step` leads with it", "`max_credits_below_estimate`", "`plan=omit` leaves `plan` out",
        )


class CommentLanes(NoteCase):
    def test_api_466_thread_counts_language_and_links(self) -> None:
        self.assertSection(
            "GET", "prism/comments",
            "`data.post.comment_count`", "`comment_count_includes_replies`", "`data.scope` is `with_replies`",
            "Each comment and reply carries `computed.language`",
            "is asked again inside the call", "makes its resume free of the flat price",
        )
        for endpoint in ("prism/comments", "prism/post-comments"):
            self.assertNote(endpoint, "`permalink.php?story_fbid=`", "`/groups/<group>/permalink/<post>/`")
        self.assertNote("prism/comments", "`RATE_LIMITED`", "`UPSTREAM_ERROR`", "`next_cursor` resumes the scan")

    def test_api_467_facebook_comment_link(self) -> None:
        self.assertSection(
            "GET", "facebook/post/comments",
            "`comment.url` is the post's link with `?comment_id=`", "which opens the post on that comment",
        )
        # TikTok's link is withdrawn (see the module docstring): the section
        # lists the field as never filled and never describes a comment link.
        tiktok = section("GET", "tiktok/post/comments")
        self.assertRegex(tiktok, r"Never filled: (?:`[^`]+`, )*`comment\.url`")
        self.assertNotIn("`comment.url` is", tiktok)
        self.assertNotIn("?comment_id=", tiktok)
        self.assertNotIn("comment.url", note("tiktok/post/comments"))


class PlatformLanes(NoteCase):
    def test_api_468_audience_countries(self) -> None:
        self.assertSection(
            "GET", "tiktok/user/audience",
            "countries (country_code, country, count and a numeric share from 0 to 1)",
            "n (the followers sampled)", "basis (what the sample is)", "Beside the raw audienceLocations",
        )
        self.assertEqual(cost("tiktok/user/audience")["min"], 5)

    def test_api_469_search_users_badge(self) -> None:
        self.assertNote(
            "tiktok/search/users",
            "`author.verified`", "organisation badge as well as the personal one",
            "null when a row carries no badge field",
        )

    def test_api_470_ad_library_company_order(self) -> None:
        self.assertSection(
            "GET", "facebook/adlibrary/search/companies",
            "a name equal to your query first, then verified pages, then followers",
            "`_warnings` says where the source ranked the row that now leads",
        )

    def test_api_471_amazon_review_total(self) -> None:
        self.assertSection(
            "GET", "amazon/reviews",
            # API-576 (09/12/2026) reworded these: the default view is "the 10 Amazon shows without
            # sign-in", and `depth` replaced paging ("There is no page 2: depth replaces paging").
            "`data.total` is the product's full review count", "the 10 Amazon shows without sign-in",
            "There is no page 2",
        )

    def test_api_472_explore_several_places(self) -> None:
        self.assertSection(
            "GET", "google_trends/explore",
            "up to 10 comma-separated places in `location`", "`{ by_location }`",
            "`{ location, status, series, averages }`", "5 credits per place that returns data",
            "`no_data`", "not charged",
        )
        self.assertEqual(param("google_trends/explore", "location")["csv"], {"max": 10})
        c = cost("google_trends/explore")
        self.assertEqual((c["model"], c["min"], c["max"]), ("metered", 5, 50))

    def test_api_473_regions_endpoint(self) -> None:
        self.assertSection(
            "GET", "google_trends/regions",
            "5 credits (advanced)", "`regions`", "`value_type`", "`index`", "`share`", "`top_keyword`",
            "returns 404 at 0 credits", "`keywords` (required)", "`location`", "`resolution`",
        )
        c = cost("google_trends/regions")
        self.assertEqual((c["model"], c["min"], c["max"]), ("flat", 5, 5))
        self.assertEqual(param("google_trends/regions", "resolution")["enum"], ["country", "region", "metro", "city"])
        self.assertIn("| `/v1/google_trends/regions` | GET |", ref("pricing.md"))
        self.assertIn("GET google_trends/regions", ref("index.md"))

    def test_api_474_naver_series_and_breakdown(self) -> None:
        self.assertSection(
            "GET", "naver/search-trend",
            "`data.series` carries the same series in the /v1/google_trends/explore shape",
            "Set `breakdown` to `gender`, `device` or `age`", "`segment` and a readable `segment_label`",
            "5 credits per segment request that returns data",
        )
        self.assertSection(
            "GET", "naver/shopping-insight/keyword",
            "Set `breakdown` to split every keyword by `device`, `gender`, or `age`",
            "one request per keyword at 5 credits each", "`segment_label`",
        )
        for endpoint in ("naver/search-trend", "naver/shopping-insight/keyword"):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(param(endpoint, "breakdown")["enum"], ["device", "gender", "age"])
                self.assertEqual(cost(endpoint)["model"], "metered")

    def test_api_475_find_accounts_facebook(self) -> None:
        self.assertSection(
            "GET", "prism/find-accounts",
            "Facebook (`facebook/search/pages`", "are searched only when named in `platforms`",
        )
        self.assertIn("facebook", param("prism/find-accounts", "platforms")["csv"]["enum"])
        # The Ad Library company search points a brand name here, with the price.
        self.assertSection("GET", "facebook/adlibrary/search/companies", "`platforms=facebook`, 1 credit plus 1 judged")


if __name__ == "__main__":
    unittest.main()
