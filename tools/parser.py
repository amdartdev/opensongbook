"""Deterministic ChordPro (.cho) parser producing a canonical AST."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any


CHORD_BRACKET_RE = re.compile(r"\[([^\[\]]*)\]")
DIRECTIVE_RE = re.compile(r"^\s*\{([^:}]+?)(?:\s*:\s*(.*?))?\s*\}\s*$")
FILENAME_PREFIX_RE = re.compile(r"^(\d+)-(.+)$")

SECTION_START_MAP: dict[str, tuple[str, str, str, str]] = {
    # directive -> (kind, tag_prefix, id_prefix, default_label)
    "start_of_verse": ("verse", "V", "v", "Verse"),
    "sov": ("verse", "V", "v", "Verse"),
    "start_of_chorus": ("chorus", "C", "c", "Chorus"),
    "soc": ("chorus", "C", "c", "Chorus"),
    "start_of_bridge": ("bridge", "B", "b", "Bridge"),
    "sob": ("bridge", "B", "b", "Bridge"),
    "start_of_prechorus": ("prechorus", "P", "p", "Pre-Chorus"),
    "sop": ("prechorus", "P", "p", "Pre-Chorus"),
    "start_of_tag": ("tag", "T", "e", "Tag"),
    "sot": ("tag", "T", "e", "Tag"),
}

SECTION_END_MAP: dict[str, str] = {
    "end_of_verse": "verse",
    "eov": "verse",
    "end_of_chorus": "chorus",
    "eoc": "chorus",
    "end_of_bridge": "bridge",
    "eob": "bridge",
    "end_of_prechorus": "prechorus",
    "eop": "prechorus",
    "end_of_tag": "tag",
    "eot": "tag",
}


class ParseError(ValueError):
    """Raised when a ChordPro file contains invalid structure."""

    def __init__(self, message: str, line: int | None = None) -> None:
        self.line = line
        prefix = f"Line {line}: " if line is not None else ""
        super().__init__(f"{prefix}{message}")


@dataclass(slots=True)
class Verse:
    id: str
    tag: str
    label: str
    kind: str
    raw_lyrics: str
    clean_lyrics: str

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "tag": self.tag,
            "label": self.label,
            "rawLyrics": self.raw_lyrics,
            "cleanLyrics": self.clean_lyrics,
        }


@dataclass(slots=True)
class Song:
    id: str
    slug: str
    number: int | None
    title: str
    subtitle: str | None
    authors: list[str]
    composers: list[str]
    year: int | None
    language: str
    license: str
    copyright: str
    source: str | None
    musical_key: str | None
    tempo: int | None
    time_signature: str | None
    tags: list[str]
    verse_order: list[str] | None
    verses: list[Verse]
    source_path: Path | None = None
    raw_directives: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "slug": self.slug,
            "number": self.number,
            "title": self.title,
            "subtitle": self.subtitle,
            "authors": list(self.authors),
            "composers": list(self.composers),
            "year": self.year,
            "language": self.language,
            "license": self.license,
            "copyright": self.copyright,
            "source": self.source,
            "musicalKey": self.musical_key,
            "tempo": self.tempo,
            "timeSignature": self.time_signature,
            "tags": list(self.tags),
            "verseOrder": list(self.verse_order) if self.verse_order is not None else None,
            "verses": [v.to_dict() for v in self.verses],
        }


@dataclass(slots=True)
class CollectionMetadata:
    id: str
    title: str
    abbreviation: str
    language: str
    description: str
    license: str
    version: str
    maintainers: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "abbreviation": self.abbreviation,
            "language": self.language,
            "description": self.description,
            "license": self.license,
            "version": self.version,
            "maintainers": list(self.maintainers),
        }


@dataclass(slots=True)
class Collection:
    metadata: CollectionMetadata
    directory: Path
    songs: list[Song]


def strip_chords(text: str) -> str:
    """Remove inline [Chord] annotations while preserving line breaks."""
    cleaned_lines: list[str] = []
    for line in text.splitlines():
        without_chords = CHORD_BRACKET_RE.sub("", line)
        # Collapse any double spaces left behind by standalone chords, keep indentation trimmed.
        normalized = re.sub(r"[ \t]{2,}", " ", without_chords).strip()
        cleaned_lines.append(normalized)
    return "\n".join(cleaned_lines).strip()


def extract_chords(text: str) -> list[str]:
    """Return all chord tokens found inside [...] brackets in order."""
    return [match.group(1).strip() for match in CHORD_BRACKET_RE.finditer(text)]


def slugify(text: str) -> str:
    """Convert arbitrary text to a lowercase ASCII kebab-case slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "untitled"


def _split_list(value: str, sep_pattern: str = r"[;,]") -> list[str]:
    return [item.strip() for item in re.split(sep_pattern, value) if item.strip()]


def _parse_int(value: str, field_name: str, line_no: int) -> int:
    try:
        return int(value.strip())
    except ValueError as exc:
        raise ParseError(f"Invalid integer for {{{field_name}}}: '{value}'", line=line_no) from exc


def parse_chordpro(
    text: str,
    *,
    file_path: Path | None = None,
    collection_id: str | None = None,
) -> Song:
    """Parse ChordPro text into a canonical Song object."""
    directives: dict[str, list[str]] = {}
    verses: list[Verse] = []
    section_counts: dict[str, int] = {
        "verse": 0,
        "chorus": 0,
        "bridge": 0,
        "prechorus": 0,
        "tag": 0,
    }

    current_section: tuple[str, str, str, str, str, int] | None = None
    # (kind, tag, verse_id, label, start_directive, start_line)
    current_lines: list[str] = []

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()

        # Skip comment lines
        if stripped.startswith("#"):
            continue

        # Check for directives
        directive_match = DIRECTIVE_RE.match(raw_line)
        if directive_match:
            name = directive_match.group(1).strip().lower().replace("-", "_")
            val = (directive_match.group(2) or "").strip()

            if name in SECTION_START_MAP:
                if current_section is not None:
                    raise ParseError(
                        f"Nested section '{{{name}}}' inside unclosed '{current_section[4]}'",
                        line=line_no,
                    )
                kind, tag_prefix, id_prefix, default_label = SECTION_START_MAP[name]
                section_counts[kind] += 1
                count = section_counts[kind]

                if kind == "verse":
                    tag = f"{tag_prefix}{count}"
                    label = val or f"{default_label} {count}"
                else:
                    tag = tag_prefix if count == 1 else f"{tag_prefix}{count}"
                    label = val or (default_label if count == 1 else f"{default_label} {count}")

                verse_id = f"{id_prefix}{count}"
                current_section = (kind, tag, verse_id, label, name, line_no)
                current_lines = []
                continue

            if name in SECTION_END_MAP:
                expected_kind = SECTION_END_MAP[name]
                if current_section is None:
                    raise ParseError(
                        f"Unexpected '{{{name}}}' with no open section",
                        line=line_no,
                    )
                if current_section[0] != expected_kind:
                    raise ParseError(
                        f"Mismatched section close '{{{name}}}' for open '{current_section[4]}'",
                        line=line_no,
                    )
                raw_lyrics = "\n".join(line.rstrip() for line in current_lines).strip()
                clean_lyrics = strip_chords(raw_lyrics)
                verses.append(
                    Verse(
                        id=current_section[2],
                        tag=current_section[1],
                        label=current_section[3],
                        kind=current_section[0],
                        raw_lyrics=raw_lyrics,
                        clean_lyrics=clean_lyrics,
                    )
                )
                current_section = None
                current_lines = []
                continue

            # Regular metadata directive
            directives.setdefault(name, []).append(val)
            continue

        # Non-directive content
        if current_section is not None:
            if stripped or current_lines:
                current_lines.append(raw_line.rstrip())
        elif stripped:
            raise ParseError(
                f"Lyrics outside of a section block: '{stripped[:40]}'",
                line=line_no,
            )

    if current_section is not None:
        raise ParseError(
            f"Unclosed section '{{{current_section[4]}}}' opened at line {current_section[5]}",
            line=current_section[5],
        )

    def first_of(*keys: str) -> str | None:
        for k in keys:
            vals = directives.get(k)
            if vals and vals[0]:
                return vals[0]
        return None

    title = first_of("title", "t") or ""
    subtitle = first_of("subtitle", "st")

    authors: list[str] = []
    for k in ("author", "lyricist"):
        for entry in directives.get(k, []):
            authors.extend(_split_list(entry, sep_pattern=r";"))

    composers: list[str] = []
    for entry in directives.get("composer", []):
        composers.extend(_split_list(entry, sep_pattern=r";"))

    year_str = first_of("year")
    year = _parse_int(year_str, "year", 1) if year_str else None

    tempo_str = first_of("tempo")
    tempo = _parse_int(tempo_str, "tempo", 1) if tempo_str else None

    language = first_of("language", "lang") or ""
    license_val = first_of("license") or ""
    copyright_val = first_of("copyright") or license_val
    source = first_of("source")
    musical_key = first_of("key")
    time_signature = first_of("time")

    tags_raw: list[str] = []
    for entry in directives.get("tags", []):
        tags_raw.extend(tag.lower() for tag in _split_list(entry, sep_pattern=r"[,;]"))
    # Preserve order while deduplicating
    tags = list(dict.fromkeys(tags_raw))

    verse_order_raw = first_of("verse_order", "verseorder")
    verse_order: list[str] | None = None
    if verse_order_raw:
        verse_order = [tok.upper() for tok in re.split(r"[\s,]+", verse_order_raw) if tok]

    # Derive number & slug from filename when provided
    number: int | None = None
    if file_path is not None:
        stem = file_path.stem
        prefix_match = FILENAME_PREFIX_RE.match(stem)
        if prefix_match:
            number = int(prefix_match.group(1))
            slug = slugify(prefix_match.group(2))
        else:
            slug = slugify(stem)
    else:
        slug = slugify(title)

    song_id = f"{collection_id}_{slug.replace('-', '_')}" if collection_id else slug.replace("-", "_")

    return Song(
        id=song_id,
        slug=slug,
        number=number,
        title=title,
        subtitle=subtitle,
        authors=authors,
        composers=composers,
        year=year,
        language=language,
        license=license_val,
        copyright=copyright_val,
        source=source,
        musical_key=musical_key,
        tempo=tempo,
        time_signature=time_signature,
        tags=tags,
        verse_order=verse_order,
        verses=verses,
        source_path=file_path,
        raw_directives=directives,
    )


def parse_chordpro_file(path: Path, collection_id: str | None = None) -> Song:
    """Read and parse a UTF-8 ChordPro file from disk."""
    content = path.read_text(encoding="utf-8")
    return parse_chordpro(content, file_path=path, collection_id=collection_id)


def load_collection_metadata(collection_dir: Path) -> CollectionMetadata:
    """Load collection.json from a collection directory."""
    meta_path = collection_dir / "collection.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    return CollectionMetadata(
        id=data["id"],
        title=data["title"],
        abbreviation=data["abbreviation"],
        language=data["language"],
        description=data["description"],
        license=data["license"],
        version=data["version"],
        maintainers=list(data["maintainers"]),
    )


def load_collection(collection_dir: Path) -> Collection:
    """Load a full collection (metadata + all sorted .cho files)."""
    metadata = load_collection_metadata(collection_dir)
    cho_files = sorted(collection_dir.glob("*.cho"), key=lambda p: p.name.lower())
    songs = [parse_chordpro_file(cho, collection_id=metadata.id) for cho in cho_files]
    return Collection(metadata=metadata, directory=collection_dir, songs=songs)


def discover_collections(collections_root: Path) -> list[Path]:
    """Return sorted list of all collection directories containing collection.json."""
    if not collections_root.exists():
        return []
    found = [p.parent for p in collections_root.rglob("collection.json")]
    return sorted(found, key=lambda p: p.as_posix().lower())
