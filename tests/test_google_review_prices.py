"""Public Google review call holds. The offline plan must match single calls."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "socialcrawl" / "scripts"

# These modules live inside the published tree. Keep its bytes and file list
# unchanged when unittest imports this module during discovery.
with patch.object(sys, "dont_write_bytecode", True), patch.object(
    sys, "path", [str(SCRIPTS), *sys.path]
):
    import estimate
    import sclib


class GooglePriceTests(unittest.TestCase):
    def test_google_review_holds(self):
        cat = sclib.load_catalogue()
        for params, hold in [
            ({}, 5), ({"depth": "20"}, 3), ({"depth": 1, "label": "reports"}, 7),
            ({"depth": "21"}, 5), ({"depth": 101}, 10), ({"depth": "1000", "label": "injection"}, 54)
        ]:
            call = {"id": "google/business/reviews", "params": {"cid": "3545819340560108778", **params}}
            with self.subTest(params=params):
                self.assertEqual(estimate.quote_call(cat, call)["hold"], hold)

    def test_unknown_rule_remains_conservative(self):
        ep = {"id": "google/business/reviews", "method": "GET", "cost": {"min": 3, "max": 54, "rule": "changed"}}
        self.assertEqual(sclib.call_ceiling(ep, {"depth": 1}), 54)
