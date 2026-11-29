"""The held-surface strip writes LF, whatever the platform.

`Path.write_text` turns "\\n" into os.linesep, so on Windows the 14 files the
strip rewrote came out CRLF. git stored them as LF, but socialcrawl.skill was
packed from the working tree and carried the CRLF copies, and CI (a LF
checkout) called the package stale on 29/11/2026.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import held_surfaces  # noqa: E402

HELD_SECTION = (
    "# Example\n\n"
    "## GET /v1/example/profile - 1 credit (standard)\n\n"
    "Returns a profile. `include=contacts` adds the contacts walk.\n\n"
    "**Query params**\n\n"
    "- `handle` (required) - Handle.\n"
    "- `include` (optional, enum: contacts) - `contacts` walks the links.\n"
)


class StripWritesLF(unittest.TestCase):
    def test_a_rewritten_file_has_no_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "references").mkdir()
            target = root / "references" / "example.md"
            target.write_bytes(HELD_SECTION.encode("utf-8"))
            changed = held_surfaces.strip_tree(root)
            self.assertIn("references/example.md", changed)
            self.assertNotIn(b"\r\n", target.read_bytes())

    def test_the_published_tree_has_no_crlf(self) -> None:
        canonical = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "socialcrawl"
        crlf = [
            p.relative_to(canonical).as_posix()
            for p in sorted(canonical.rglob("*"))
            if p.is_file() and p.suffix in (".md", ".json", ".ts", ".py") and b"\r\n" in p.read_bytes()
        ]
        self.assertEqual(crlf, [])


if __name__ == "__main__":
    unittest.main()
