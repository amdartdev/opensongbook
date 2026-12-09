"""End-to-end build, OpenLyrics XML, SQLite FTS5, and SHA-256 verification tests."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
import zipfile

from tools.build_catalog import build_catalog, sha256_file
from tools.exporters.openlyrics_exporter import OPENLYRICS_NS
from tools.parser import parse_chordpro


REPO_ROOT = Path(__file__).resolve().parent.parent
COLLECTIONS_ROOT = REPO_ROOT / "collections"


class TestExportersEndToEnd(unittest.TestCase):
    def test_full_build_manifest_checksums_openlyrics_chordpro_and_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist_root = Path(tmp) / "dist"
            fixed_ts = "2026-12-09T00:00:00Z"

            manifest = build_catalog(
                COLLECTIONS_ROOT,
                dist_root,
                updated_at=fixed_ts,
            )

            # 1. Verify root manifest structure
            self.assertEqual(manifest["format"], "open-hymnal.catalog.v1")
            self.assertEqual(manifest["updatedAt"], fixed_ts)
            self.assertGreaterEqual(len(manifest["collections"]), 3)

            manifest_file = dist_root / "manifest.json"
            self.assertTrue(manifest_file.exists())
            reloaded_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            self.assertEqual(reloaded_manifest, manifest)

            # 2. Verify global all-songs SQLite artifact checksum
            all_sqlite_ref = manifest["globalArtifacts"]["allSongsSqlite"]
            all_sqlite_path = dist_root / all_sqlite_ref["url"]
            self.assertTrue(all_sqlite_path.exists())
            self.assertEqual(all_sqlite_path.stat().st_size, all_sqlite_ref["sizeBytes"])
            self.assertEqual(sha256_file(all_sqlite_path), all_sqlite_ref["sha256"])

            total_songs = 0
            for col in manifest["collections"]:
                total_songs += col["songCount"]
                self.assertGreater(col["songCount"], 0)

                # Verify every format artifact exists, is relative, and matches size + SHA-256
                for fmt_name, ref in col["formats"].items():
                    self.assertFalse(ref["url"].startswith("/"))
                    self.assertFalse(ref["url"].startswith("http"))
                    art_path = dist_root / ref["url"]
                    self.assertTrue(art_path.exists(), f"Missing {fmt_name} artifact: {art_path}")
                    self.assertEqual(art_path.stat().st_size, ref["sizeBytes"])
                    self.assertEqual(sha256_file(art_path), ref["sha256"])

                # 3. Verify canonical JSON payload
                json_path = dist_root / col["formats"]["json"]["url"]
                compiled = json.loads(json_path.read_text(encoding="utf-8"))
                self.assertEqual(compiled["format"], "open-hymnal.collection.v1")
                self.assertEqual(compiled["songCount"], len(compiled["songs"]))
                for song in compiled["songs"]:
                    self.assertIn(song["license"], {"Public Domain", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0"})
                    self.assertGreater(len(song["verses"]), 0)
                    for verse in song["verses"]:
                        self.assertNotIn("[", verse["cleanLyrics"])
                        self.assertNotIn("]", verse["cleanLyrics"])

                # 4. Verify OpenLyrics 0.9 XML validity for every song in the ZIP
                ol_zip_path = dist_root / col["formats"]["openlyrics"]["url"]
                with zipfile.ZipFile(ol_zip_path, "r") as zf:
                    xml_names = [n for n in zf.namelist() if n.endswith(".xml")]
                    self.assertEqual(len(xml_names), col["songCount"])
                    for name in xml_names:
                        xml_bytes = zf.read(name)
                        root = ET.fromstring(xml_bytes)
                        self.assertEqual(root.tag, f"{{{OPENLYRICS_NS}}}song")
                        self.assertEqual(root.attrib.get("version"), "0.9")
                        titles = root.findall(f".//{{{OPENLYRICS_NS}}}title")
                        self.assertGreaterEqual(len(titles), 1)
                        verses = root.findall(f".//{{{OPENLYRICS_NS}}}verse")
                        self.assertGreaterEqual(len(verses), 1)

                # 5. Verify normalized ChordPro ZIP round-trips cleanly
                cho_zip_path = dist_root / col["formats"]["chordpro"]["url"]
                with zipfile.ZipFile(cho_zip_path, "r") as zf:
                    cho_names = [n for n in zf.namelist() if n.endswith(".cho")]
                    self.assertEqual(len(cho_names), col["songCount"])
                    for name in cho_names:
                        cho_text = zf.read(name).decode("utf-8")
                        parsed = parse_chordpro(cho_text, file_path=Path(name))
                        self.assertTrue(parsed.title)
                        self.assertGreater(len(parsed.verses), 0)

            self.assertGreaterEqual(total_songs, 20)

            # 6. Verify SQLite3 + FTS5 full-text search accuracy and speed
            conn = sqlite3.connect(all_sqlite_path)
            try:
                count = conn.execute("SELECT COUNT(*) FROM songs").fetchone()[0]
                self.assertEqual(count, total_songs)

                # Warm up query planner, then measure FTS5 lookup
                t0 = time.perf_counter()
                rows = conn.execute(
                    """
                    SELECT s.id, s.title
                    FROM songs_fts f
                    JOIN songs s ON s.id = f.song_id
                    WHERE songs_fts MATCH 'amazing AND grace'
                    ORDER BY bm25(songs_fts)
                    """
                ).fetchall()
                elapsed_ms = (time.perf_counter() - t0) * 1000.0

                self.assertGreaterEqual(len(rows), 1)
                self.assertEqual(rows[0][1], "Amazing Grace")
                self.assertLess(elapsed_ms, 50.0, f"FTS5 query unexpectedly slow: {elapsed_ms:.2f}ms")

                # Verify lyric-body search (word only in lyrics, not title)
                lyric_rows = conn.execute(
                    """
                    SELECT s.title
                    FROM songs_fts f
                    JOIN songs s ON s.id = f.song_id
                    WHERE songs_fts MATCH 'ebenezer'
                    """
                ).fetchall()
                self.assertEqual(lyric_rows[0][0], "Come, Thou Fount of Every Blessing")
            finally:
                conn.close()

    def test_deterministic_builds_produce_identical_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            fixed_ts = "2026-12-09T00:00:00Z"
            m1 = build_catalog(COLLECTIONS_ROOT, Path(tmp1) / "dist", updated_at=fixed_ts)
            m2 = build_catalog(COLLECTIONS_ROOT, Path(tmp2) / "dist", updated_at=fixed_ts)

            for c1, c2 in zip(m1["collections"], m2["collections"], strict=True):
                for fmt in ("json", "zip", "openlyrics", "chordpro"):
                    self.assertEqual(
                        c1["formats"][fmt]["sha256"],
                        c2["formats"][fmt]["sha256"],
                        f"Non-deterministic {fmt} build for {c1['id']}",
                    )


if __name__ == "__main__":
    unittest.main()
