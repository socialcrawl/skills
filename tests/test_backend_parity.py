"""The skill matches the backend registry: every active endpoint, every
parameter, every price.

The source of truth is the backend's generated endpoint reference
(`docs/features/API/endpoint-reference.json` in the private codebase). Point
`SOCIALCRAWL_ENDPOINT_REFERENCE` at it before a sync; without it these checks
skip, because the file is not public.

    SOCIALCRAWL_ENDPOINT_REFERENCE=../codebase/docs/features/API/endpoint-reference.json \
        python -m unittest tests/test_backend_parity.py

Held surfaces (scripts/held_surfaces.py) are the one allowed difference: their
params are in the registry and must stay out of the published skill.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unittest
from pathlib import Path

from test_upgrade_log_sync import CANONICAL, read, ref, section

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import held_surfaces  # noqa: E402


REFERENCE = os.environ.get("SOCIALCRAWL_ENDPOINT_REFERENCE")

# Controls every labelled lane takes, documented once in api-overview.md's
# "Request Controls That Work Across Endpoints" table instead of in 65 sections.
SHARED_CONTROLS = ("dry_run", "judgments")

# A price the registry states as its minimum while the request sets the rest.
# The skill publishes the whole span; the registry's rule must say why.
REQUEST_SHAPED = {
    ("POST", "web/sessions"): "20 credits per browser-hour, minimum 5",
}


def load_reference() -> list[dict]:
    data = json.loads(Path(REFERENCE).read_text(encoding="utf-8"))
    return [e for e in data["endpoints"] if not e["disabled"]]


def endpoint_id(e: dict) -> str:
    return f"{e['platform']}/{e['resource']}"


def published_params(e: dict) -> set[str]:
    params = e["params"]["required"] + e["params"]["optional"]
    names = {p["name"] for p in params}
    if endpoint_id(e) in held_surfaces.HELD_CONTACT_WALK_ENDPOINTS:
        names -= held_surfaces.HELD_PARAMS
        # An `include` whose only value is the held `contacts` goes with it.
        for p in params:
            if p["name"] == "include" and set(re.findall(r"`([a-z_]+)`", p["description"] or "")) <= {held_surfaces.HELD_TOKEN}:
                names.discard("include")
    return names


@unittest.skipUnless(REFERENCE, "set SOCIALCRAWL_ENDPOINT_REFERENCE to the backend endpoint-reference.json")
class SkillMatchesTheBackendRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.backend = load_reference()
        catalogue = json.loads(read("assets/endpoints.json"))["endpoints"]
        cls.catalogue = {(e["method"], e["id"]): e for e in catalogue}
        cls.pricing = ref("pricing.md")

    def test_every_active_endpoint_and_nothing_else(self) -> None:
        backend = {(e["method"], endpoint_id(e)) for e in self.backend}
        self.assertEqual(sorted(backend - set(self.catalogue)), [], "in the registry, missing from the skill")
        self.assertEqual(sorted(set(self.catalogue) - backend), [], "in the skill, not active in the registry")

    def test_every_endpoint_has_a_section_and_a_pricing_row(self) -> None:
        missing_section, missing_row = [], []
        for e in self.backend:
            if not section(e["method"], endpoint_id(e)):
                missing_section.append(f"{e['method']} {endpoint_id(e)}")
            rows = (f"`{e['method']} /v1/{endpoint_id(e)}`", f"| `/v1/{endpoint_id(e)}` | {e['method']} |")
            if not any(r in self.pricing for r in rows):
                missing_row.append(f"{e['method']} {endpoint_id(e)}")
        self.assertEqual(missing_section, [])
        self.assertEqual(missing_row, [])

    def test_every_parameter_is_in_the_catalogue_and_the_section(self) -> None:
        gaps = []
        for e in self.backend:
            key = (e["method"], endpoint_id(e))
            entry = self.catalogue.get(key)
            if entry is None:
                continue
            listed = {p["name"] for p in entry["params"]}
            text = section(*key)
            for name in sorted(published_params(e)):
                if name not in listed:
                    gaps.append(f"{key[0]} {key[1]}: `{name}` missing from assets/endpoints.json")
                if name in SHARED_CONTROLS:
                    continue
                if f"`{name}`" not in text:
                    gaps.append(f"{key[0]} {key[1]}: `{name}` missing from its section")
        self.assertEqual(gaps, [])

    def test_shared_controls_are_documented_once(self) -> None:
        overview = ref("api-overview.md")
        controls = overview.split("## Request Controls That Work Across Endpoints", 1)[-1].split("\n## ", 1)[0]
        for name in SHARED_CONTROLS:
            self.assertIn(f"`{name}=", controls)

    def test_every_price_matches(self) -> None:
        wrong = []
        for e in self.backend:
            key = (e["method"], endpoint_id(e))
            entry = self.catalogue.get(key)
            if entry is None:
                continue
            cost, credit = entry["cost"], e["credit"]
            if cost["model"] == "per_unit":
                # Priced per unit (a search, a lookup); the registry's 0-10,000,000
                # band is a placeholder the skill deliberately does not print.
                self.assertTrue(cost.get("rule"), key)
                continue
            if key in REQUEST_SHAPED:
                self.assertIn(REQUEST_SHAPED[key], cost.get("rule") or "", key)
                self.assertIn(REQUEST_SHAPED[key], credit["description"] or "", key)
                continue
            if credit["range"]:
                expected = (credit["range"]["min"], credit["range"]["max"])
            else:
                flat = credit["costOverride"] if credit["costOverride"] is not None else credit["costStatic"]
                expected = (flat, flat)
            if (cost.get("min"), cost.get("max")) != expected:
                wrong.append(f"{key[0]} {key[1]}: skill {cost.get('min')}-{cost.get('max')}, registry {expected[0]}-{expected[1]}")
        self.assertEqual(wrong, [])

    def test_every_priced_rule_is_published(self) -> None:
        """The registry's own price sentence reaches the catalogue (held clauses stripped)."""
        missing = []
        for e in self.backend:
            key = (e["method"], endpoint_id(e))
            entry = self.catalogue.get(key)
            if entry is None or not e["credit"]["description"]:
                continue
            if entry["cost"]["model"] == "flat":
                continue  # a flat price is the number itself, checked above
            if not entry["cost"].get("rule"):
                missing.append(f"{key[0]} {key[1]}")
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
