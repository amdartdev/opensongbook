# Open Songbook (Open Hymnal Database)

[![Validate PR](https://github.com/amdartdev/opensongbook/actions/workflows/validate-pr.yml/badge.svg)](https://github.com/amdartdev/opensongbook/actions/workflows/validate-pr.yml)
[![Build and Publish Catalog](https://github.com/amdartdev/opensongbook/actions/workflows/build-and-publish.yml/badge.svg)](https://github.com/amdartdev/opensongbook/actions/workflows/build-and-publish.yml)
[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](LICENSE)
[![Data License: PD / CC0 / CC-BY](https://img.shields.io/badge/Data%20License-Public%20Domain%20%2F%20CC-green.svg)](docs/LICENSE_POLICY.md)

An open-source, **app-agnostic**, community-maintained database of verified **Public Domain** and **open-licensed** Christian hymns, Christmas carols, metrical psalms, and worship songs.

Think of it as *Bible-json*, but for Christian songs and hymns: human-authored in plain-text **ChordPro (`.cho`)**, strictly verified in CI for copyright hygiene, and deterministically compiled into multi-format static feeds that **any** church presentation tool, mobile app, web viewer, or developer (**OpenLP**, **FreeShow**, **OpenSong**, **Zestage**, or custom apps) can consume with **zero backend**.

---

## Why Open Songbook?

- **App-Agnostic Open Infrastructure**: Never locked into a proprietary database or single presentation app.
- **Human-First Source of Truth**: Every song lives as a single UTF-8 `.cho` file so anyone can fix a lyric typo, add chords, or contribute a hymn directly in the GitHub web editor with clean line-by-line diffs.
- **Strict Legal Hygiene**: Every song explicitly declares an approved open license (`Public Domain` verified pre-1929 with `{year}` + `{source}`, `CC0-1.0`, `CC-BY-4.0`, or `CC-BY-SA-4.0`). Automated CI rejects unlicensed or CCLI-restricted commercial songs.
- **Multi-Format Static Distribution**: One deterministic build compiles every collection into Canonical JSON, OpenLyrics 0.9 XML, normalized ChordPro, and SQLite3 + FTS5 (`<2ms` offline search), indexed by a single `manifest.json` with SHA-256 integrity checksums.

---

## Static Feed & Distribution Formats

Once GitHub Pages is enabled for this repository, apps can fetch the root catalog directly with zero backend:

```text
https://amdartdev.github.io/opensongbook/manifest.json
```

Every download URL in `manifest.json` is **relative**, so the exact same catalog works identically on GitHub Pages, jsDelivr, Cloudflare R2, S3, or local `file://` mirrors.

| Format | Output Path | Best For |
| --- | --- | --- |
| **Root Catalog Manifest** | `dist/manifest.json` | App discovery, version checking, SHA-256 verification |
| **Canonical Open JSON** | `dist/collections/<lang>/<id>.json` (+ `.zip`) | Web apps, REST/static clients (`rawLyrics` + chord-stripped `cleanLyrics`) |
| **OpenLyrics 0.9 XML** | `dist/openlyrics/<lang>/<id>.zip` | Direct import into **OpenLP**, **OpenSong**, **FreeShow**, and presenter software |
| **Normalized ChordPro** | `dist/chordpro/<lang>/<id>.zip` | Worship leaders, chord-chart viewers, transposing tools |
| **SQLite3 + FTS5** | `dist/sqlite/<id>.sqlite` & `dist/sqlite/all-songs.sqlite` | Mobile & desktop apps needing instant (`<2ms`) offline full-text search |

See [docs/CONSUMING_API.md](docs/CONSUMING_API.md) for copy-paste examples in **TypeScript/JavaScript**, **Dart/Flutter**, and **Python**.

---

## Included Collections

| Collection ID | Title | Abbrev. | Language | Songs | License |
| --- | --- | --- | --- | ---: | --- |
| `en_classic_hymns` | [Classic Public Domain Hymns](collections/en/classic-hymns/) | `CPDH` | `en` | 12 | Public Domain |
| `en_christmas_carols` | [Traditional Christmas Carols](collections/en/christmas-carols/) | `TCC` | `en` | 6 | Public Domain |
| `en_metrical_psalms` | [Metrical Psalms & Classic Praise](collections/en/metrical-psalms/) | `MPCP` | `en` | 4 | Public Domain |

Want to add a new language (`es/`, `de/`, `fr/`, `ko/`, `sw/`, etc.) or expand a collection? See [CONTRIBUTING.md](CONTRIBUTING.md)!

---

## Song Format Example (`.cho`)

Chords are optional — lyric-only `.cho` files are first-class citizens.

```chordpro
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
{tags: grace, salvation, classic, testimony}

{start_of_verse: Verse 1}
[G]Amazing [G7]grace, how [C]sweet the [G]sound,
That saved a wretch like [D]me!
I [G]once was [G7]lost, but [C]now am [G]found,
Was [Em]blind, but [D]now I [G]see.
{end_of_verse}
```

---

## Repository Structure

```text
opensongbook/
├── collections/               # Human-authored ChordPro (.cho) source collections
│   └── en/
│       ├── classic-hymns/
│       ├── christmas-carols/
│       └── metrical-psalms/
├── schemas/                   # JSON Schema (Draft 2020-12) specs for catalog, collections & songs
├── tools/                     # Zero-dependency Python 3.11+ parser, validator & exporters
│   ├── parser.py
│   ├── validator.py
│   ├── build_catalog.py
│   └── exporters/
├── tests/                     # Unit & end-to-end build, XML, FTS5, and determinism tests
├── docs/                      # Authoring guide, schemas, license policy & API examples
└── .github/                   # CI workflows, issue forms, PR template & CODEOWNERS
```

---

## Local Development & Verification

Requires **Python 3.11+** with **zero external dependencies**:

```bash
# 1. Run strict validation across all collections (0 errors, 0 warnings)
python tools/validator.py --strict collections

# 2. Run the full automated test suite
python -m unittest discover -s tests -v

# 3. Compile all distribution formats and dist/manifest.json
python tools/build_catalog.py --collections collections --dist dist
```

---

## Community & Contributing

We welcome musicians, pastors, translators, worship leaders, and developers!

- **No Git experience?** Use the [Submit a Song form](https://github.com/amdartdev/opensongbook/issues/new?template=song-submission.yml).
- **Spotted a typo or wrong chord?** Open a [Bug / Correction report](https://github.com/amdartdev/opensongbook/issues/new?template=bug-report.yml) or edit the `.cho` file directly in GitHub.
- **Copyright concern?** Report it immediately via our [Copyright / Takedown form](https://github.com/amdartdev/opensongbook/issues/new?template=copyright-concern.yml).

Please review these guides before contributing:
- [Contributing Guide](CONTRIBUTING.md) — Workflows, review standards, and adding collections
- [Authoring Guide](docs/AUTHORING_GUIDE.md) — ChordPro directives, stanza tags, and chord syntax
- [License Policy](docs/LICENSE_POLICY.md) — Public Domain verification & Creative Commons rules
- [Data Schemas](docs/SCHEMA.md) — JSON Schema & SQLite FTS5 reference
- [Code of Conduct](CODE_OF_CONDUCT.md) — Community standards
- [Security & Takedown Policy](SECURITY.md) — Reporting vulnerabilities or copyright issues

---

## License

- **Tooling, schemas, tests, and documentation**: [MIT License](LICENSE)
- **Song data (`collections/`)**: Explicitly declared per song via `{license: ...}` (`Public Domain` with CC0-1.0 contributor annotations, `CC0-1.0`, `CC-BY-4.0`, or `CC-BY-SA-4.0`). See [LICENSE](LICENSE) and [docs/LICENSE_POLICY.md](docs/LICENSE_POLICY.md) for full details.
