# Data Schemas Documentation

The Open Hymnal Database distributes deterministic, versioned JSON schemas (JSON Schema Draft 2020-12) located in [`schemas/`](../schemas/).

## 1. Root Catalog Manifest (`dist/manifest.json`)

Schema: [`schemas/catalog.v1.schema.json`](../schemas/catalog.v1.schema.json)  
Format identifier: `open-hymnal.catalog.v1`

The root manifest is the single entry point for applications. Every download URL is **relative** to the `dist/` root so the catalog works identically on GitHub Pages, jsDelivr, Cloudflare R2, S3, or local `file://` mirrors.

```json
{
  "format": "open-hymnal.catalog.v1",
  "catalogName": "Open Hymnal Database",
  "updatedAt": "2026-12-09T00:00:00Z",
  "globalArtifacts": {
    "allSongsSqlite": {
      "url": "sqlite/all-songs.sqlite",
      "sizeBytes": 49152,
      "sha256": "..."
    }
  },
  "collections": [
    {
      "id": "en_classic_hymns",
      "title": "Classic Public Domain Hymns",
      "abbreviation": "CPDH",
      "language": "en",
      "description": "Timeless congregational hymns in the public domain.",
      "songCount": 12,
      "license": "Public Domain",
      "version": "1.0.0",
      "updatedAt": "2026-12-09T00:00:00Z",
      "sizeBytes": 24512,
      "sha256": "...",
      "formats": {
        "json": { "url": "collections/en/en_classic_hymns.json", "sizeBytes": 24512, "sha256": "..." },
        "zip": { "url": "collections/en/en_classic_hymns.zip", "sizeBytes": 8410, "sha256": "..." },
        "openlyrics": { "url": "openlyrics/en/en_classic_hymns.zip", "sizeBytes": 11200, "sha256": "..." },
        "chordpro": { "url": "chordpro/en/en_classic_hymns.zip", "sizeBytes": 9200, "sha256": "..." },
        "sqlite": { "url": "sqlite/en_classic_hymns.sqlite", "sizeBytes": 32768, "sha256": "..." }
      }
    }
  ]
}
```

## 2. Collection Metadata & Compiled Collection (`collection.json` / `dist/collections/<lang>/<id>.json`)

Schema: [`schemas/collection.v1.schema.json`](../schemas/collection.v1.schema.json)

### Source `collection.json`
Stored in each collection folder (e.g., `collections/en/classic-hymns/collection.json`):

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | string | Yes | Globally unique ID prefixed with language (`en_classic_hymns`). |
| `title` | string | Yes | Human-readable collection name. |
| `abbreviation` | string | Yes | Short code (e.g., `CPDH`). |
| `language` | string | Yes | BCP-47 language code (e.g., `en`). |
| `description` | string | Yes | Summary of the collection. |
| `license` | enum | Yes | Approved license or `Mixed Open Licenses`. |
| `version` | string | Yes | Semantic version (`MAJOR.MINOR.PATCH`). |
| `maintainers` | string[] | Yes | Maintainer names or groups. |

### Compiled Collection JSON
Adds:
- `format`: `"open-hymnal.collection.v1"`
- `updatedAt`: ISO-8601 UTC timestamp
- `songCount`: Integer count of songs
- `songs`: Array of compiled Song objects

## 3. Compiled Song Object

Schema: [`schemas/song.v1.schema.json`](../schemas/song.v1.schema.json)

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | string | Yes | Stable catalog-wide ID (`<collection_id>_<slug>`). |
| `slug` | string | Yes | URL-safe slug (`amazing-grace`). |
| `number` | integer \| null | No | Optional hymnal number extracted from filename prefix (e.g., `001-`). |
| `title` | string | Yes | Primary song title. |
| `subtitle` | string \| null | No | Alternate title, tune name, or scripture reference. |
| `authors` | string[] | Yes | Lyricists and translators. |
| `composers` | string[] | Yes | Tune composers. |
| `year` | integer \| null | No | Original publication/composition year. |
| `language` | string | Yes | BCP-47 language tag. |
| `license` | enum | Yes | `Public Domain`, `CC0-1.0`, `CC-BY-4.0`, or `CC-BY-SA-4.0`. |
| `copyright` | string | Yes | Human-readable attribution/PD notice. |
| `source` | string \| null | No | Historical hymnal or publication source. |
| `musicalKey` | string \| null | No | Default musical key (`G`, `Bb`, `Em`). |
| `tempo` | integer \| null | No | Tempo in BPM. |
| `timeSignature` | string \| null | No | Meter (`3/4`, `4/4`, `6/8`). |
| `tags` | string[] | Yes | Lowercase thematic tags (`grace`, `christmas`, `psalm`). |
| `verseOrder` | string[] \| null | No | Optional stanza order (`["V1", "C", "V2", "C"]`). |
| `verses` | Verse[] | Yes | Ordered list of stanzas. |

### Verse Object
- `id`: OpenLyrics-compatible lowercase identifier (`v1`, `c1`, `b1`, `p1`, `e1`)
- `tag`: Short uppercase tag (`V1`, `C`, `B`, `P`, `T`)
- `label`: Display label (`Verse 1`, `Chorus`, `Bridge`, `Pre-Chorus`, `Tag`)
- `rawLyrics`: Lyrics with inline `[Chord]` markers preserved
- `cleanLyrics`: Plain lyrics with all `[Chord]` markers stripped for instant projection and full-text search

## 4. SQLite3 + FTS5 Schema

Each `.sqlite` file (`dist/sqlite/<id>.sqlite` and `dist/sqlite/all-songs.sqlite`) contains:
- `collections` table: collection metadata
- `songs` table: song metadata + `verses_json` + `clean_lyrics`
- `songs_fts` virtual table (`USING fts5`): full-text search index over `title`, `subtitle`, `authors`, `composers`, `tags`, and `clean_lyrics` with `unicode61` tokenizer for sub-2ms search queries.
