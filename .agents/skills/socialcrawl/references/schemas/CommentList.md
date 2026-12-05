# CommentList fields

Every field the 34 field-mapped endpoints returning `CommentList` can carry, with paths exactly as returned (relative to the row; each endpoint's **Response** line says where its rows sit). One endpoint fills only some of them: its own section lists its top fields, fill rates, never-filled fields and opt-in fields.

| Field | Type | Meaning |
|---|---|---|
| `comment.author.avatar_url` | string\|null | URL to comment author profile picture (on some endpoints only when the fallback source serves) |
| `comment.author.display_name` | string\|null | Comment author display name |
| `comment.author.url` | string |  |
| `comment.author.username` | string\|null | Comment author username (null when tombstoned) |
| `comment.author.verified` | boolean\|null | Whether the account carries TikTok's verification badge. The source sends a badge label rather than a flag, and the API writes false when no label is present, so false can also mean the source sent no verification signal. (on some endpoints only when the fallback source serves) |
| `comment.engagement.likes` | number\|null | Like / upvote count |
| `comment.engagement.replies` | number\|null | Reply / child-comment count. `0` when the upstream structurally reports the count and the comment has no replies; `null` only when the upstream does not surface a reply count at all. (on some endpoints only when the fallback source serves) |
| `comment.ext.author_channel_id` | string\|null | The commenter's YouTube channel id. (only when the fallback source serves) |
| `comment.ext.author_followers` | number\|null | The commenter's follower count as embedded in this row. Snapshot as of whenever the replies source saw the account, not a live figure. On X this is present on every `tweet/replies` row. |
| `comment.ext.author_following` | number\|null | The commenter's following count as embedded in this row. Same snapshot caveat as `author_followers`. |
| `comment.ext.author_headline` | string\|null | The commenter's profile headline. LinkedIn only. |
| `comment.ext.author_id` | string\|null | The commenter's platform-native numeric user id, where the upstream exposes one. (with `include=author_ids` on some endpoints) |
| `comment.ext.author_joined_at` | string\|null | (on some endpoints only when the fallback source serves) |
| `comment.ext.author_karma` | number\|null | (on some endpoints only when the fallback source serves) |
| `comment.ext.author_language` | string\|null | TikTok: the commenter's app language, for example `es`; filled by the first source, null on the backups. |
| `comment.ext.author_location` | string\|null | Location the commenter set on their profile, as free text. X only. |
| `comment.ext.author_opted_out` | boolean |  |
| `comment.ext.author_posts_count` | number\|null | The commenter's post count as embedded in this row. Same snapshot caveat as `author_followers`. |
| `comment.ext.author_profile_token` | string\|null | Facebook's `pfbid0...` profile token for a commenter with no public numeric id, case sensitive and the same on every page that lists them; null when the commenter has a numeric id (`comment.ext.author_id`). Never a username. Facebook only. (seen in a sample response) |
| `comment.ext.author_region` | string\|null | TikTok: the commenter's account region, for example `MX`; filled by the first source, null on the backups. |
| `comment.ext.author_sec_uid` | string\|null | TikTok's stable secUid for the commenter, the id TikTok's own user lookups take. TikTok. |
| `comment.ext.author_type` | string\|null | Whether the commenter is a member (user) or a page (company). LinkedIn only. |
| `comment.ext.author_url` | string\|null | URL of the commenter's channel or profile page. On Facebook it is Facebook's own profile link when the source sends one, else `https://www.facebook.com/profile.php?id=` with the numeric id, which `/v1/facebook/profile` accepts; null for a commenter known only by `comment.ext.author_profile_token`. |
| `comment.ext.author_urn` | string\|null | The commenter's LinkedIn member URN (ACoAA...), the id the profile lookups take; null for a page. LinkedIn only. |
| `comment.ext.card` | object\|null | The link card or live broadcast card on an X reply, in the same shape as post.ext.card. Null when the reply has none or the source that answered sends no card. X only. (seen in a sample response) |
| `comment.ext.content_language` | string\|null | ISO 639-1 language tag for this comment, when the source reports one. X writes `zxx` / `und` for no linguistic content; those collapse to null. (on some endpoints only when the fallback source serves) |
| `comment.ext.controversiality` | number\|null | Reddit's controversiality flag, 1 when up and down votes are roughly balanced and 0 otherwise. |
| `comment.ext.creator_liked` | boolean\|null | TikTok: true when the video's creator liked the comment. |
| `comment.ext.depth` | number\|null | Comment nesting depth as the source reports it: 0 on a top-level comment, 1 on a direct reply, and so on. On Reddit, present when the thread arrived flat and was re-nested into `replies[]`, so you can verify that nesting independently. On `/v1/facebook/post/comments/full`, the level Facebook shows the row at (0, 1 or 2; deeper answers show at 2 and `parent_id` names the exact comment they answer). |
| `comment.ext.edited_at` | string\|null | When the comment was last edited, as an ISO 8601 UTC time. Null if it never was. (on some endpoints only when the fallback source serves) |
| `comment.ext.expansion_token` | string\|null | Facebook comment expansion/paginator token: feeds `/v1/facebook/post/comment/replies` |
| `comment.ext.feedback_id` | string\|null | Facebook comment feedback id: feeds `/v1/facebook/post/comment/replies` (on some endpoints only when the fallback source serves) |
| `comment.ext.has_previous_replies` | boolean\|null | Whether the thread has more replies than comment.replies carries. LinkedIn only. |
| `comment.ext.ip_location` | string\|null | Province the commenter posted from. Xiaohongshu only, not a profile location. |
| `comment.ext.is_channel_owner` | boolean\|null | `/v1/youtube/video/comments` and `/v1/youtube/video/comment/replies`: true when the video's own channel wrote the comment, false otherwise. (only when the fallback source serves) |
| `comment.ext.is_edited` | boolean\|null | Whether the comment was edited. |
| `comment.ext.is_submitter` | boolean\|null | Whether the commenter also wrote the post they are replying under: Reddit's OP badge and LinkedIn's Author badge. |
| `comment.ext.language` | string\|null | TikTok: the comment's own language code, for example `en`. |
| `comment.ext.media` | array\|null | The stickers, GIFs, photos and videos attached to the comment, in order; null when it has none. A comment that is only a sticker or a GIF has `text: null` and its attachment here. Facebook only. |
| `comment.ext.post_author` | string\|null | Username of the author of the parent post. (on some endpoints only when the fallback source serves) |
| `comment.ext.post_comment_count` | number\|null | Number of comments on the parent post. (on some endpoints only when the fallback source serves) |
| `comment.ext.post_flair` | string\|null | Link flair of the parent post. (on some endpoints only when the fallback source serves) |
| `comment.ext.post_published_at` | string\|null | When the parent post was published. (on some endpoints only when the fallback source serves) |
| `comment.ext.post_score` | number\|null | Score of the parent post. (on some endpoints only when the fallback source serves) |
| `comment.ext.post_title` | string\|null | Title of the parent post, so a comment found by search can be read in context. (on some endpoints only when the fallback source serves) |
| `comment.ext.post_url` | string\|null | URL of the parent post. |
| `comment.ext.preview_replies` | array\|null | The first few replies, inline, as the source sends them. (seen in a sample response) |
| `comment.ext.previous_replies_token` | string\|null | Cursor to load the earlier replies of a LinkedIn comment thread. |
| `comment.ext.published_at_epoch` | number\|null | Raw Unix epoch for `published_at` (present only when the upstream sent a numeric epoch that was normalised to the ISO 8601 string). (seen in a sample response) |
| `comment.ext.quote_count` | number\|null | How many quote-posts this comment has, when the source reports it. On X a reply is a tweet, so this is the same figure `post.ext.quote_count` carries on tweet endpoints. |
| `comment.ext.quoted_post` | object\|null | The post this reply quotes. It is a different post by a different author. (seen in a sample response) |
| `comment.ext.reaction_counts` | array\|null | Reaction counts by type. |
| `comment.ext.removed_by` | string\|null |  |
| `comment.ext.replies_token` | string\|null | YouTube reply continuation token: pass to `/v1/youtube/video/comment/replies?continuationToken=` (only when the fallback source serves) |
| `comment.ext.reply_level` | number\|null |  |
| `comment.ext.saves` | number\|null | Bookmark / save count for this comment, when the source reports it. On X this is `legacy.bookmark_count`. |
| `comment.ext.stackoverflow` | object\|null | Stack Overflow answer or comment detail. |
| `comment.ext.subreddit` | string\|null | Name of the subreddit the comment was made in. |
| `comment.ext.subreddit_subscribers` | number\|null | Subscriber count of that subreddit. (on some endpoints only when the fallback source serves) |
| `comment.ext.text_original` | string\|null | The comment body without HTML escaping. YouTube only. (seen in a sample response) |
| `comment.ext.updated_at` | string\|null | When the comment was last edited, as an ISO 8601 time. YouTube only. (seen in a sample response) |
| `comment.ext.urn` | string\|null | LinkedIn member urn of the commenter. |
| `comment.ext.viewer_rating` | string\|null | Whether the requesting viewer liked the comment: like or none. YouTube only. (seen in a sample response) |
| `comment.ext.views` | number\|null | View count for this comment, when the source reports it. On X a reply is a tweet and the count is public on posts from ~2022 onward. |
| `comment.flags.deleted` | boolean | Whether the comment is tombstoned (always present, even when false) |
| `comment.flags.liked_by_creator` | boolean\|null | `/v1/instagram/post/comments` only: true when the post's creator liked (hearted) the comment, false when not, null when the source that served the call could not tell. Absent on every other endpoint. |
| `comment.flags.pinned` | boolean\|null | Pinned flag (null when platform does not surface) (on some endpoints only when the fallback source serves) |
| `comment.id` | string | Platform-specific comment ID (always a string) |
| `comment.parent_id` | string\|null | Parent comment ID for nested replies, or null for top-level comments |
| `comment.post_id` | string\|null | ID of the post this comment belongs to |
| `comment.published_at` | string\|number\|null | Comment creation timestamp as an ISO 8601 UTC string. When the upstream sent a Unix epoch it is converted here and the raw epoch is preserved under `comment.ext.published_at_epoch` for one deprecation cycle. |
| `comment.replies` | array\|null | Nested reply tree: array of child comments, each itself a full Comment object with its own `replies`. Populated on threaded platforms (Reddit); absent on flat-comment platforms, which thread only via `parent_id`. (seen in a sample response) |
| `comment.text` | string\|null | Comment body. Tombstone sentinels ([deleted] / [removed]) are collapsed to null upstream: customers never see them. |
| `comment.url` | string\|null | Direct URL to the comment on the source platform |
| `computed.country.confidence` | number |  |
| `computed.country.source` | string |  |
| `computed.country.value` | string |  |
| `computed.labels_evidence` | object\|null | When 1, every labelled row also carries computed.labels_evidence.<preset> = { quote, sentence_index }: the sentence in the row that most clearly shows the label, copied verbatim. (with `label_evidence=1`) |
| `computed.labels.complaint` | object\|null | Each comment gains computed.labels with probabilities (0 to 1), so you choose the cut-off; a comment that could not be judged carries labels: null. |
| `computed.labels.injection` | object\|null | injection flags text that addresses an AI system and tries to direct it (flagged, p); it never drops or rewrites a row. (with `label=injection`) |
| `computed.labels.low_quality` | object\|null | Each comment gains computed.labels with probabilities (0 to 1), so you choose the cut-off; a comment that could not be judged carries labels: null. (with `label=low_quality`) |
| `computed.labels.purchase_intent` | object\|null | Each comment gains computed.labels with probabilities (0 to 1), so you choose the cut-off; a comment that could not be judged carries labels: null. |
| `computed.labels.question` | object\|null | Each comment gains computed.labels with probabilities (0 to 1), so you choose the cut-off; a comment that could not be judged carries labels: null. |
| `computed.labels.sentiment` | object\|null | Each comment gains computed.labels with probabilities (0 to 1), so you choose the cut-off; a comment that could not be judged carries labels: null. |
| `computed.labels.spam` | object\|null | Each comment gains computed.labels with probabilities (0 to 1), so you choose the cut-off; a comment that could not be judged carries labels: null. (with `label=spam`) |
| `computed.labels.toxic` | object\|null | Each comment gains computed.labels with probabilities (0 to 1), so you choose the cut-off; a comment that could not be judged carries labels: null. (with `label=toxic`) |
| `computed.language` | string\|null |  |
| `computed.relevance` | object\|null | Without this param every row already carries computed.relevance against your query, free ({ p, sense, depth, spam }: is this row about what your query means, or a different thing that shares its words?), and nothing is dropped or reordered. |
