"""A SAM.gov tender row's `contacts` field is not the held contact walk
(API-074): the economy/us-tenders sentence that lists the row fields is
published whole (04/12/2026, the 2.7.0 sync dropped it)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import held_surfaces as hs  # noqa: E402

ROW_FIELDS = (
    "Results come back under `data.items[]`, each with `id`, `solicitation_number`, `title`, `agency`, "
    "`buyer` (office, primary contact, email, phone), every named contact in `contacts`, `deadline`."
)


class TenderContactsAreNotTheWalk(unittest.TestCase):
    def test_us_tenders_keeps_its_row_fields_sentence(self) -> None:
        text = f"## GET /v1/economy/us-tenders - 1 credit (standard)\n\nSearches SAM.gov. {ROW_FIELDS}\n"
        self.assertIn("every named contact in `contacts`", hs.strip_markdown(text))

    def test_us_tender_keeps_its_contacts(self) -> None:
        text = f"## GET /v1/economy/us-tender - 1 credit (standard)\n\nOne notice. {ROW_FIELDS}\n"
        self.assertIn("`solicitation_number`", hs.strip_markdown(text))

    def test_the_hold_still_strips_include_contacts_elsewhere(self) -> None:
        text = "## GET /v1/instagram/profile - 1 credit (standard)\n\nAdd `include=contacts` for the walk.\n"
        self.assertNotIn("include=contacts", hs.strip_markdown(text))

    def test_published_economy_reference_lists_the_row_fields(self) -> None:
        ref = Path(__file__).resolve().parents[1] / ".agents/skills/socialcrawl/references/economy.md"
        self.assertIn("every named contact in `contacts`", ref.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
