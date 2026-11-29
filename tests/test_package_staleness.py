"""`build_skill.py --check` decides whether socialcrawl.skill is current by
what the package holds, not by its compressed bytes.

Deflate output differs between zlib builds (Python 3.14 on Windows ships
zlib-ng; CI's Python 3.12 uses stock zlib), so the same files packed on two
machines gave two different zips and CI called a fresh package stale on
23/11/2026 and 29/11/2026.
"""

from __future__ import annotations

import io
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_skill  # noqa: E402


def pack(files: dict[str, bytes], level: int) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=level) as z:
        for name, content in files.items():
            info = zipfile.ZipInfo(f"socialcrawl/{name}", build_skill.FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=level)
    return out.getvalue()


FILES = {"SKILL.md": b"---\nname: socialcrawl\n---\n" + b"text " * 400, "references/a.md": b"a" * 900}


class PackageStaleness(unittest.TestCase):
    def test_same_files_packed_by_another_compressor_are_current(self) -> None:
        fast, best = pack(FILES, 1), pack(FILES, 9)
        self.assertNotEqual(fast, best)
        self.assertTrue(build_skill.package_is_current(fast, best))

    def test_a_changed_file_is_stale(self) -> None:
        changed = dict(FILES, **{"references/a.md": b"b" * 900})
        self.assertFalse(build_skill.package_is_current(pack(changed, 9), pack(FILES, 9)))

    def test_an_extra_or_missing_file_is_stale(self) -> None:
        extra = dict(FILES, **{"references/b.md": b"x"})
        self.assertFalse(build_skill.package_is_current(pack(extra, 9), pack(FILES, 9)))
        self.assertFalse(build_skill.package_is_current(pack(FILES, 9), pack(extra, 9)))

    def test_a_broken_package_is_stale(self) -> None:
        self.assertFalse(build_skill.package_is_current(b"not a zip", pack(FILES, 9)))

    def test_entries_are_in_the_same_order_on_every_platform(self) -> None:
        # Windows paths sort case-insensitively (assets/ before SKILL.md),
        # Linux paths by codepoint, so the order is fixed on the string.
        names = list(build_skill.tree_files(build_skill.CANONICAL))
        self.assertEqual(names, sorted(names))
        held = build_skill.package_entries(build_skill.PACKAGE.read_bytes())
        self.assertEqual([e[0] for e in held], [f"socialcrawl/{n}" for n in sorted(names)])

    def test_the_built_package_is_current(self) -> None:
        self.assertTrue(
            build_skill.package_is_current(build_skill.PACKAGE.read_bytes(), build_skill.package_bytes())
        )


if __name__ == "__main__":
    unittest.main()
