import sys
import tempfile
import unittest
from pathlib import Path

from release_notes import release_notes


class ReleaseNotesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in (".claude-plugin", "docs", "math-scout"):
            (self.root / name).mkdir()
        (self.root / ".claude-plugin/plugin.json").write_text('{"version": "4.6.0"}')
        (self.root / "math-scout/pyproject.toml").write_text('[project]\nversion = "0.7.0a1"\n')

    def test_mathbox_uses_only_the_released_section(self):
        (self.root / "docs/CHANGELOG.md").write_text(
            "## [Unreleased]\n\nPending.\n\n## [4.6.0] — 2026-11-30 — Two products\n\n"
            "### Added\n\n- Tagged releases.\n\n## [4.5.0] — 2026-11-24 — Previous\n\nOld.\n"
        )
        self.assertEqual(release_notes(self.root, "mathbox", "v4.6.0"),
                         ("v4.6.0 — Two products", "### Added\n\n- Tagged releases."))
        for tag in ("v4.5.0", "math-scout-v4.6.0"):
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "expected tag"):
                release_notes(self.root, "mathbox", tag)

    @unittest.skipIf(sys.version_info < (3, 11), "Scout requires Python 3.11+")
    def test_scout_tag_and_version_including_prereleases(self):
        (self.root / "math-scout/CHANGELOG.md").write_text(
            "## [Unreleased]\n\n## [0.7.0a1] — 2026-11-30\n\nFirst alpha.\n\n"
            "[Unreleased]: https://example.com/compare\n"
        )
        self.assertEqual(release_notes(self.root, "math-scout", "math-scout-v0.7.0a1"),
                         ("Math Scout 0.7.0a1", "First alpha."))
        for tag in ("v0.7.0a1", "math-scout-v0.7.0"):
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "expected tag"):
                release_notes(self.root, "math-scout", tag)

    def test_rejects_stale_missing_undated_or_empty_release(self):
        for sections in (
            "",
            "## [4.6.1] — 2026-12-01 — Next\nNew.\n## [4.6.0] — 2026-11-30 — Older\nOld.",
            "## [4.6.0] — 2026-02-30 — Invalid date\nA change.",
            "## [4.6.0] — 2026-11-30\nMissing theme.",
            "## [4.6.0] — 2026-11-30 — Empty\n\n[Unreleased]: https://example.com",
        ):
            with self.subTest(sections=sections), self.assertRaises(ValueError):
                (self.root / "docs/CHANGELOG.md").write_text("## [Unreleased]\n\n" + sections)
                release_notes(self.root, "mathbox", "v4.6.0")
