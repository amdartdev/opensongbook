"""SQLite3 + FTS5 database exporter for instant (<2ms) full-text song search."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3

from tools.parser import Collection

SCHEMA_SQL = """
PRAGMA page_size = 4096;
PRAGMA journal_mode = DELETE;

CREATE TABLE collections (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    abbreviation TEXT NOT NULL,
    language TEXT NOT NULL,
    description TEXT NOT NULL,
    license TEXT NOT NULL,
    version TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    song_count INTEGER NOT NULL
);

CREATE TABLE songs (
    id TEXT PRIMARY KEY,
    collection_id TEXT NOT NULL REFERENCES collections(id),
    slug TEXT NOT NULL,
    number INTEGER,
    title TEXT NOT NULL,
    subtitle TEXT,
    authors_json TEXT NOT NULL,
    composers_json TEXT NOT NULL,
    year INTEGER,
    language TEXT NOT NULL,
    license TEXT NOT NULL,
    copyright TEXT NOT NULL,
    source TEXT,
    musical_key TEXT,
    tempo INTEGER,
    time_signature TEXT,
    tags_json TEXT NOT NULL,
    verse_order_json TEXT,
    verses_json TEXT NOT NULL,
    clean_lyrics TEXT NOT NULL
);

CREATE INDEX idx_songs_collection ON songs(collection_id);
CREATE INDEX idx_songs_language ON songs(language);
CREATE INDEX idx_songs_title ON songs(title);

CREATE VIRTUAL TABLE songs_fts USING fts5(
    song_id UNINDEXED,
    collection_id UNINDEXED,
    title,
    subtitle,
    authors,
    composers,
    tags,
    clean_lyrics,
    tokenize='unicode61 remove_diacritics 2'
);
"""


def build_sqlite_database(
    collections: list[Collection],
    output_path: Path,
    *,
    updated_at: str,
) -> Path:
    """Create a fresh SQLite3 + FTS5 database containing the given collections."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(output_path)
    try:
        conn.executescript(SCHEMA_SQL)
        with conn:
            for col in collections:
                meta = col.metadata
                conn.execute(
                    """
                    INSERT INTO collections (
                        id, title, abbreviation, language, description,
                        license, version, updated_at, song_count
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        meta.id,
                        meta.title,
                        meta.abbreviation,
                        meta.language,
                        meta.description,
                        meta.license,
                        meta.version,
                        updated_at,
                        len(col.songs),
                    ),
                )

                for song in col.songs:
                    clean_lyrics = "\n\n".join(v.clean_lyrics for v in song.verses)
                    conn.execute(
                        """
                        INSERT INTO songs (
                            id, collection_id, slug, number, title, subtitle,
                            authors_json, composers_json, year, language, license,
                            copyright, source, musical_key, tempo, time_signature,
                            tags_json, verse_order_json, verses_json, clean_lyrics
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            song.id,
                            meta.id,
                            song.slug,
                            song.number,
                            song.title,
                            song.subtitle,
                            json.dumps(song.authors, ensure_ascii=False),
                            json.dumps(song.composers, ensure_ascii=False),
                            song.year,
                            song.language,
                            song.license,
                            song.copyright,
                            song.source,
                            song.musical_key,
                            song.tempo,
                            song.time_signature,
                            json.dumps(song.tags, ensure_ascii=False),
                            json.dumps(song.verse_order, ensure_ascii=False)
                            if song.verse_order is not None
                            else None,
                            json.dumps([v.to_dict() for v in song.verses], ensure_ascii=False),
                            clean_lyrics,
                        ),
                    )
                    conn.execute(
                        """
                        INSERT INTO songs_fts (
                            song_id, collection_id, title, subtitle,
                            authors, composers, tags, clean_lyrics
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            song.id,
                            meta.id,
                            song.title,
                            song.subtitle or "",
                            ", ".join(song.authors),
                            ", ".join(song.composers),
                            " ".join(song.tags),
                            clean_lyrics,
                        ),
                    )

            conn.execute("INSERT INTO songs_fts(songs_fts) VALUES('optimize')")
        conn.execute("VACUUM")
    finally:
        conn.close()

    return output_path


def export_collection_sqlite(
    collection: Collection,
    dist_root: Path,
    *,
    updated_at: str,
) -> Path:
    """Export a single collection to dist/sqlite/<id>.sqlite."""
    out_path = dist_root / "sqlite" / f"{collection.metadata.id}.sqlite"
    return build_sqlite_database([collection], out_path, updated_at=updated_at)


def export_all_songs_sqlite(
    collections: list[Collection],
    dist_root: Path,
    *,
    updated_at: str,
) -> Path:
    """Export all collections combined into dist/sqlite/all-songs.sqlite."""
    out_path = dist_root / "sqlite" / "all-songs.sqlite"
    return build_sqlite_database(collections, out_path, updated_at=updated_at)
