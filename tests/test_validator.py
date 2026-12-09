"""Unit tests for tools/validator.py."""

from __future__ import annotations

from pathlib import Path
import unittest

from tools.validator import validate_repository, validate_song_text


VALID_PD_SONG = """\
{title: Test Hymn}
{author: John Doe}
{year: 1850}
{language: en}
{license: Public Domain}
{source: Historical Hymnal (1850)}
{key: G}
{tempo: 80}
{time: 4/4}
{verse_order: V1 C}

{start_of_verse: Verse 1}
[G]Line one [C]here
[D7/F#]Line two [G]there
{end_of_verse}

{start_of_chorus: Chorus}
[G]Chorus [D]line
{end_of_chorus}
"""


class TestValidator(unittest.TestCase):
    def test_valid_pd_song_has_no_issues(self) -> None:
        song, issues = validate_song_text(
            VALID_PD_SONG,
            file_path=Path("001-test-hymn.cho"),
            collection_id="en_test",
            expected_language="en",
        )
        self.assertIsNotNone(song)
        self.assertEqual(issues, [])

    def test_rejects_missing_license(self) -> None:
        text = VALID_PD_SONG.replace("{license: Public Domain}\n", "")
        _, issues = validate_song_text(text, file_path=Path("001-test.cho"))
        self.assertTrue(any("Missing required {license}" in i.message for i in issues))

    def test_rejects_unapproved_license(self) -> None:
        text = VALID_PD_SONG.replace("Public Domain", "All Rights Reserved")
        _, issues = validate_song_text(text, file_path=Path("001-test.cho"))
        self.assertTrue(any("Unapproved license" in i.message for i in issues))

    def test_rejects_ccli_commercial_marker(self) -> None:
        text = VALID_PD_SONG + "\n# CCLI Song #12345\n"
        _, issues = validate_song_text(text, file_path=Path("001-test.cho"))
        self.assertTrue(any("prohibited commercial copyright" in i.message for i in issues))

    def test_rejects_post_1928_public_domain_year(self) -> None:
        text = VALID_PD_SONG.replace("{year: 1850}", "{year: 1935}")
        _, issues = validate_song_text(text, file_path=Path("001-test.cho"))
        self.assertTrue(any("must be < 1929" in i.message for i in issues))

    def test_accepts_cc_by_4_0_without_pre_1929_year(self) -> None:
        text = (
            VALID_PD_SONG.replace("{license: Public Domain}", "{license: CC-BY-4.0}")
            .replace("{year: 1850}", "{year: 2025}")
            .replace("{source: Historical Hymnal (1850)}", "{source: https://example.org/song}")
        )
        _, issues = validate_song_text(text, file_path=Path("001-cc.cho"))
        self.assertEqual(issues, [])

    def test_rejects_invalid_chord_syntax(self) -> None:
        text = VALID_PD_SONG.replace("[D7/F#]", "[H99invalid]")
        _, issues = validate_song_text(text, file_path=Path("001-bad-chord.cho"))
        self.assertTrue(any("Invalid chord syntax" in i.message for i in issues))

    def test_rejects_unclosed_bracket(self) -> None:
        text = VALID_PD_SONG.replace("[G]Line one", "[GLine one")
        _, issues = validate_song_text(text, file_path=Path("001-unclosed.cho"))
        self.assertTrue(any("Unclosed '['" in i.message for i in issues))

    def test_rejects_unknown_verse_order_tag(self) -> None:
        text = VALID_PD_SONG.replace("{verse_order: V1 C}", "{verse_order: V1 B}")
        _, issues = validate_song_text(text, file_path=Path("001-bad-order.cho"))
        self.assertTrue(any("unknown stanza tag 'B'" in i.message for i in issues))

    def test_repository_collections_have_zero_errors_and_warnings(self) -> None:
        repo_collections = Path(__file__).resolve().parent.parent / "collections"
        issues = validate_repository(repo_collections)
        self.assertEqual(
            issues,
            [],
            msg="Repository validation failed:\n" + "\n".join(i.format() for i in issues),
        )


if __name__ == "__main__":
    unittest.main()
