# Song Authoring Guide (ChordPro `.cho`)

Every song in the Open Hymnal Database is stored as a single UTF-8 plain-text **ChordPro (`.cho`)** file inside `collections/<lang>/<collection-slug>/`.

## File Naming Convention

Use zero-padded 3-digit numbers (optional) followed by a lowercase kebab-case slug:

```text
001-amazing-grace.cho
002-be-thou-my-vision.cho
```

The leading number (`001`) is automatically parsed into the song's `number` field (`1`), and the remainder (`amazing-grace`) becomes the `slug`.

## Supported Metadata Directives

Place directives at the top of the file before the first stanza:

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
{tags: grace, salvation, classic}
```

### Directive Reference

| Directive | Required | Notes |
| --- | --- | --- |
| `{title: ...}` | **Yes** | Primary title of the song. |
| `{subtitle: ...}` | No | Tune name, scripture reference, or alternate title. |
| `{author: ...}` | **Yes** | Lyricist(s). Repeat directive or separate with `;` for multiple authors. |
| `{composer: ...}` | No | Tune composer(s). Repeat or separate with `;`. |
| `{key: ...}` | No | Musical key (e.g., `G`, `Eb`, `Dm`). |
| `{tempo: ...}` | No | Integer BPM (20–300). |
| `{time: ...}` | No | Time signature (`3/4`, `4/4`, `6/8`). |
| `{year: ...}` | **Yes** for PD | 4-digit publication year (must be `< 1929` for `Public Domain`). |
| `{language: ...}` | **Yes** | BCP-47 language code (e.g., `en`). |
| `{license: ...}` | **Yes** | One of: `Public Domain`, `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`. |
| `{copyright: ...}` | No | Custom notice (defaults to `Public Domain` or license notice if omitted). |
| `{source: ...}` | **Yes** for PD | Historical publication or open-license URL/reference. |
| `{tags: ...}` | No | Comma-separated lowercase tags. |
| `{verse_order: ...}` | No | Space- or comma-separated stanza tags (e.g., `V1 C V2 C V3 C`). |

## Stanza Blocks

Wrap every stanza in balanced `{start_of_...}` and `{end_of_...}` directives:

- **Verse**: `{start_of_verse: Verse 1}` ... `{end_of_verse}` (shorthand `{sov}` / `{eov}`)
- **Chorus**: `{start_of_chorus: Chorus}` ... `{end_of_chorus}` (shorthand `{soc}` / `{eoc}`)
- **Bridge**: `{start_of_bridge: Bridge}` ... `{end_of_bridge}` (shorthand `{sob}` / `{eob}`)
- **Pre-Chorus**: `{start_of_prechorus: Pre-Chorus}` ... `{end_of_prechorus}`
- **Tag / Ending**: `{start_of_tag: Tag}` ... `{end_of_tag}`

## Inline Chords (Optional)

Chords are placed directly before the syllable where the chord changes using square brackets:

```chordpro
{start_of_verse: Verse 1}
[G]Amazing [G7]grace, how [C]sweet the [G]sound,
That saved a wretch like [D]me!
I [G]once was [G7]lost, but [C]now am [G]found,
Was [Em]blind, but [D]now I [G]see.
{end_of_verse}
```

### Chord Syntax Rules
- Standard chord symbols are supported: `[G]`, `[C#m7]`, `[Bb/D]`, `[Dsus4]`, `[Fmaj7]`, `[Aadd9]`, `[E7/G#]`, `[N.C.]`.
- Chords are completely **optional** — lyric-only `.cho` files are valid first-class citizens.
- Never use unclosed `[` or `]` brackets inside lyrics.

## Comments

Lines beginning with `#` are ignored by the parser and can be used for editorial notes.

## Validating Locally

Run the validator before opening a pull request:

```bash
python tools/validator.py
```
