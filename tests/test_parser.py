"""Unit tests for tools/parser.py."""

from __future__ import annotations

from pathlib import Path
import unittest

from tools.parser import ParseError, extract_chords, parse_chordpro, strip_chords


SAMPLE_CHO = """\
# Sample hymn with inline chords
{title: Amazing Grace}
{subtitle: New Britain}
{author: John Newton}
{composer: William Walker (arr.)}
{key: G}
{tempo: 72}
{time: 3/4}
{year: 1779}
{language: en}
{license: Public Domain}
{source: Olney Hymns (1779)}
{tags: grace, salvation, Grace}
{verse_order: V1 C}

{start_of_verse: Verse 1}
[G]Amazing [G7]grace, how [C]sweet the [G]sound,
That saved a wretch like [D]me!
{end_of_verse}

{start_of_chorus: Chorus}
[G]Praise [C]God from whom all [D]blessings [G]flow.
{end_of_chorus}
"""


class TestParser(unittest.TestCase):
    def test_parse_full_song_with_chords(self) -> None:
        song = parse_chordpro(
            SAMPLE_CHO,
            file_path=Path("001-amazing-grace.cho"),
            collection_id="en_classic_hymns",
        )
        self.assertEqual(song.id, "en_classic_hymns_amazing_grace")
        self.assertEqual(song.slug, "amazing-grace")
        self.assertEqual(song.number, 1)
        self.assertEqual(song.title, "Amazing Grace")
        self.assertEqual(song.subtitle, "New Britain")
        self.assertEqual(song.authors, ["John Newton"])
        self.assertEqual(song.composers, ["William Walker (arr.)"])
        self.assertEqual(song.musical_key, "G")
        self.assertEqual(song.tempo, 72)
        self.assertEqual(song.time_signature, "3/4")
        self.assertEqual(song.year, 1779)
        self.assertEqual(song.language, "en")
        self.assertEqual(song.license, "Public Domain")
        self.assertEqual(song.tags, ["grace", "salvation"])
        self.assertEqual(song.verse_order, ["V1", "C"])
        self.assertEqual(len(song.verses), 2)

        v1 = song.verses[0]
        self.assertEqual(v1.id, "v1")
        self.assertEqual(v1.tag, "V1")
        self.assertEqual(v1.label, "Verse 1")
        self.assertIn("[G]Amazing", v1.raw_lyrics)
        self.assertEqual(
            v1.clean_lyrics,
            "Amazing grace, how sweet the sound,\nThat saved a wretch like me!",
        )

        c1 = song.verses[1]
        self.assertEqual(c1.id, "c1")
        self.assertEqual(c1.tag, "C")

    def test_lyric_only_song(self) -> None:
        text = """\
{title: Simple Psalm}
{author: Anonymous}
{year: 1650}
{language: en}
{license: Public Domain}
{source: Scottish Psalter (1650)}

{start_of_verse: Verse 1}
The Lord is my shepherd, I shall not want.
{end_of_verse}
"""
        song = parse_chordpro(text, file_path=Path("simple-psalm.cho"))
        self.assertIsNone(song.number)
        self.assertEqual(song.verses[0].raw_lyrics, song.verses[0].clean_lyrics)
        self.assertEqual(extract_chords(song.verses[0].raw_lyrics), [])

    def test_strip_and_extract_chords(self) -> None:
        line = "[G]Amazing [G7]grace, [C/E]how [Dsus4]sweet"
        self.assertEqual(strip_chords(line), "Amazing grace, how sweet")
        self.assertEqual(extract_chords(line), ["G", "G7", "C/E", "Dsus4"])

    def test_unclosed_section_raises(self) -> None:
        bad = "{title: Broken}\n{start_of_verse: Verse 1}\nHello world\n"
        with self.assertRaises(ParseError):
            parse_chordpro(bad)

    def test_mismatched_section_raises(self) -> None:
        bad = "{title: Broken}\n{start_of_verse: Verse 1}\nHello\n{end_of_chorus}\n"
        with self.assertRaises(ParseError):
            parse_chordpro(bad)

    def test_lyrics_outside_section_raises(self) -> None:
        bad = "{title: Broken}\nOrphan lyric line\n"
        with self.assertRaises(ParseError):
            parse_chordpro(bad)


if __name__ == "__main__":
    unittest.main()
