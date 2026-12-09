"""Strict linter and license hygiene validator for Open Hymnal Database."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.parser import (
    ParseError,
    Song,
    discover_collections,
    extract_chords,
    parse_chordpro,
)

APPROVED_SONG_LICENSES = frozenset(
    {
        "Public Domain",
        "CC0-1.0",
        "CC-BY-4.0",
        "CC-BY-SA-4.0",
    }
)

APPROVED_COLLECTION_LICENSES = APPROVED_SONG_LICENSES | frozenset({"Mixed Open Licenses"})

PUBLIC_DOMAIN_CUTOFF_YEAR = 1929

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
LANG_RE = re.compile(r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
COLLECTION_ID_RE = re.compile(r"^[a-z]{2,3}_[a-z0-9_]+$")
KEY_RE = re.compile(r"^[A-G][#b]?m?$")
TIME_SIG_RE = re.compile(r"^[1-9][0-9]?/[1-9][0-9]?$")
CHORD_SYNTAX_RE = re.compile(
    r"^(?:[A-G][#b]?(?:maj|min|m|dim|aug|sus|add|M)?[0-9]*"
    r"(?:(?:sus|add|maj|min|dim|aug)[0-9]*)*(?:(?:#|b)[0-9]+)*"
    r"(?:/[A-G][#b]?)?|N\.?C\.?)$"
)
PROHIBITED_COPYRIGHT_RE = re.compile(
    r"\b(?:CCLI|All\s+Rights\s+Reserved|Used\s+by\s+Permission)\b",
    re.IGNORECASE,
)


@dataclass(slots=True)
class ValidationIssue:
    severity: str  # "error" or "warning"
    path: str
    message: str
    line: int | None = None

    def format(self) -> str:
        loc = f"{self.path}:{self.line}" if self.line is not None else self.path
        return f"[{self.severity.upper()}] {loc}: {self.message}"


def _check_balanced_brackets(text: str, rel_path: str, issues: list[ValidationIssue]) -> None:
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("#") or (stripped.startswith("{") and stripped.endswith("}")):
            continue
        depth = 0
        for ch in line:
            if ch == "[":
                if depth > 0:
                    issues.append(
                        ValidationIssue("error", rel_path, "Nested '[' chord bracket", line=line_no)
                    )
                    break
                depth += 1
            elif ch == "]":
                if depth == 0:
                    issues.append(
                        ValidationIssue("error", rel_path, "Unmatched ']' chord bracket", line=line_no)
                    )
                    break
                depth -= 1
        if depth > 0:
            issues.append(
                ValidationIssue("error", rel_path, "Unclosed '[' chord bracket", line=line_no)
            )


def validate_song_text(
    text: str,
    *,
    file_path: Path,
    collection_id: str | None = None,
    expected_language: str | None = None,
) -> tuple[Song | None, list[ValidationIssue]]:
    """Validate a single ChordPro song's text and return (Song | None, issues)."""
    issues: list[ValidationIssue] = []
    rel_path = file_path.as_posix()

    _check_balanced_brackets(text, rel_path, issues)

    if PROHIBITED_COPYRIGHT_RE.search(text):
        issues.append(
            ValidationIssue(
                "error",
                rel_path,
                "Contains prohibited commercial copyright notice (CCLI / All Rights Reserved / Used by Permission)",
            )
        )

    try:
        song = parse_chordpro(text, file_path=file_path, collection_id=collection_id)
    except ParseError as exc:
        issues.append(ValidationIssue("error", rel_path, str(exc), line=exc.line))
        return None, issues

    # Required metadata
    if not song.title:
        issues.append(ValidationIssue("error", rel_path, "Missing required {title} directive"))
    if not song.authors:
        issues.append(ValidationIssue("error", rel_path, "Missing required {author} directive"))
    if not song.language:
        issues.append(ValidationIssue("error", rel_path, "Missing required {language} directive"))
    elif not LANG_RE.match(song.language):
        issues.append(
            ValidationIssue("error", rel_path, f"Invalid BCP-47 language tag: '{song.language}'")
        )
    elif expected_language and song.language != expected_language:
        issues.append(
            ValidationIssue(
                "error",
                rel_path,
                f"Song language '{song.language}' does not match collection language '{expected_language}'",
            )
        )

    # Strict license allowlist & PD verification
    if not song.license:
        issues.append(ValidationIssue("error", rel_path, "Missing required {license} directive"))
    elif song.license not in APPROVED_SONG_LICENSES:
        allowed = ", ".join(sorted(APPROVED_SONG_LICENSES))
        issues.append(
            ValidationIssue(
                "error",
                rel_path,
                f"Unapproved license '{song.license}'. Allowed: {allowed}",
            )
        )
    elif song.license == "Public Domain":
        if song.year is None:
            issues.append(
                ValidationIssue(
                    "error",
                    rel_path,
                    "Public Domain songs must declare {year} for PD verification",
                )
            )
        elif song.year >= PUBLIC_DOMAIN_CUTOFF_YEAR:
            issues.append(
                ValidationIssue(
                    "error",
                    rel_path,
                    f"Public Domain song year {song.year} must be < {PUBLIC_DOMAIN_CUTOFF_YEAR} "
                    "(pre-1929 verified PD cutoff)",
                )
            )
        if not song.source:
            issues.append(
                ValidationIssue(
                    "error",
                    rel_path,
                    "Public Domain songs must declare {source} citing the historical publication",
                )
            )
        if "©" in song.copyright:
            issues.append(
                ValidationIssue(
                    "error",
                    rel_path,
                    "Public Domain song must not contain a '©' copyright symbol",
                )
            )
    else:
        # CC0-1.0, CC-BY-4.0, CC-BY-SA-4.0
        if not song.source:
            issues.append(
                ValidationIssue(
                    "error",
                    rel_path,
                    f"Songs under '{song.license}' must declare {{source}} linking to the license release",
                )
            )

    # Optional musical metadata validation
    if song.musical_key is not None and not KEY_RE.match(song.musical_key):
        issues.append(
            ValidationIssue("error", rel_path, f"Invalid musical key: '{song.musical_key}'")
        )
    if song.tempo is not None and not (20 <= song.tempo <= 300):
        issues.append(
            ValidationIssue("error", rel_path, f"Tempo {song.tempo} out of valid range (20-300 BPM)")
        )
    if song.time_signature is not None and not TIME_SIG_RE.match(song.time_signature):
        issues.append(
            ValidationIssue("error", rel_path, f"Invalid time signature: '{song.time_signature}'")
        )

    # Verses & chords
    if not song.verses:
        issues.append(ValidationIssue("error", rel_path, "Song must contain at least one stanza"))

    known_tags = {v.tag for v in song.verses}
    for verse in song.verses:
        if not verse.clean_lyrics:
            issues.append(
                ValidationIssue("error", rel_path, f"Stanza '{verse.label}' contains no lyrics")
            )
        for chord in extract_chords(verse.raw_lyrics):
            if not chord or not CHORD_SYNTAX_RE.match(chord):
                issues.append(
                    ValidationIssue(
                        "error",
                        rel_path,
                        f"Invalid chord syntax '[{chord}]' in stanza '{verse.label}'",
                    )
                )

    if song.verse_order is not None:
        for tag in song.verse_order:
            if tag not in known_tags:
                issues.append(
                    ValidationIssue(
                        "error",
                        rel_path,
                        f"{{verse_order}} references unknown stanza tag '{tag}' "
                        f"(available: {', '.join(sorted(known_tags))})",
                    )
                )

    return song, issues


def validate_collection(collection_dir: Path) -> tuple[list[Song], list[ValidationIssue]]:
    """Validate collection.json and all .cho songs inside a collection directory."""
    issues: list[ValidationIssue] = []
    songs: list[Song] = []
    meta_path = collection_dir / "collection.json"
    rel_meta = meta_path.as_posix()

    if not meta_path.exists():
        issues.append(ValidationIssue("error", rel_meta, "Missing collection.json"))
        return songs, issues

    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        issues.append(ValidationIssue("error", rel_meta, f"Invalid JSON: {exc}"))
        return songs, issues

    required_fields = (
        "id",
        "title",
        "abbreviation",
        "language",
        "description",
        "license",
        "version",
        "maintainers",
    )
    for field_name in required_fields:
        if field_name not in meta or not meta[field_name]:
            issues.append(
                ValidationIssue("error", rel_meta, f"Missing required field '{field_name}'")
            )

    collection_id = meta.get("id", "")
    language = meta.get("language", "")
    license_val = meta.get("license", "")
    version = meta.get("version", "")

    if collection_id and not COLLECTION_ID_RE.match(collection_id):
        issues.append(
            ValidationIssue("error", rel_meta, f"Invalid collection id '{collection_id}'")
        )
    if language and not LANG_RE.match(language):
        issues.append(ValidationIssue("error", rel_meta, f"Invalid language '{language}'"))

    parent_lang = collection_dir.parent.name
    if language and parent_lang != language:
        issues.append(
            ValidationIssue(
                "error",
                rel_meta,
                f"Collection language '{language}' does not match parent directory '{parent_lang}'",
            )
        )

    expected_id = f"{language}_{collection_dir.name.replace('-', '_')}"
    if collection_id and language and collection_id != expected_id:
        issues.append(
            ValidationIssue(
                "warning",
                rel_meta,
                f"Collection id '{collection_id}' differs from canonical '{expected_id}'",
            )
        )

    if license_val and license_val not in APPROVED_COLLECTION_LICENSES:
        issues.append(
            ValidationIssue("error", rel_meta, f"Unapproved collection license '{license_val}'")
        )

    if version and not SEMVER_RE.match(version):
        issues.append(ValidationIssue("error", rel_meta, f"Invalid SemVer version '{version}'"))

    maintainers = meta.get("maintainers")
    if not isinstance(maintainers, list) or not all(
        isinstance(m, str) and m.strip() for m in maintainers
    ):
        issues.append(
            ValidationIssue("error", rel_meta, "'maintainers' must be a non-empty list of strings")
        )

    cho_files = sorted(collection_dir.glob("*.cho"), key=lambda p: p.name.lower())
    if not cho_files:
        issues.append(
            ValidationIssue("error", collection_dir.as_posix(), "Collection contains no .cho files")
        )
        return songs, issues

    seen_slugs: dict[str, str] = {}
    seen_numbers: dict[int, str] = {}
    seen_titles: dict[str, str] = {}

    for cho_file in cho_files:
        text = cho_file.read_text(encoding="utf-8")
        song, song_issues = validate_song_text(
            text,
            file_path=cho_file,
            collection_id=collection_id or None,
            expected_language=language or None,
        )
        issues.extend(song_issues)
        if song is None:
            continue

        songs.append(song)

        # Duplicate checks within collection
        if song.slug in seen_slugs:
            issues.append(
                ValidationIssue(
                    "error",
                    cho_file.as_posix(),
                    f"Duplicate song slug '{song.slug}' (already used by {seen_slugs[song.slug]})",
                )
            )
        else:
            seen_slugs[song.slug] = cho_file.name

        if song.number is not None:
            if song.number in seen_numbers:
                issues.append(
                    ValidationIssue(
                        "error",
                        cho_file.as_posix(),
                        f"Duplicate song number {song.number} (already used by {seen_numbers[song.number]})",
                    )
                )
            else:
                seen_numbers[song.number] = cho_file.name

        norm_title = re.sub(r"\s+", " ", song.title.strip().lower())
        if norm_title:
            if norm_title in seen_titles:
                issues.append(
                    ValidationIssue(
                        "error",
                        cho_file.as_posix(),
                        f"Duplicate song title '{song.title}' (already used by {seen_titles[norm_title]})",
                    )
                )
            else:
                seen_titles[norm_title] = cho_file.name

        if (
            license_val
            and license_val != "Mixed Open Licenses"
            and song.license
            and song.license != license_val
        ):
            issues.append(
                ValidationIssue(
                    "warning",
                    cho_file.as_posix(),
                    f"Song license '{song.license}' differs from collection license '{license_val}'",
                )
            )

    return songs, issues


def validate_repository(collections_root: Path) -> list[ValidationIssue]:
    """Validate all collections under collections_root including cross-collection duplicates."""
    issues: list[ValidationIssue] = []
    collection_dirs = discover_collections(collections_root)
    if not collection_dirs:
        issues.append(
            ValidationIssue(
                "error",
                collections_root.as_posix(),
                "No collections found (missing collection.json files)",
            )
        )
        return issues

    seen_collection_ids: dict[str, str] = {}
    seen_song_ids: dict[str, str] = {}

    for col_dir in collection_dirs:
        songs, col_issues = validate_collection(col_dir)
        issues.extend(col_issues)

        meta_path = col_dir / "collection.json"
        if meta_path.exists():
            try:
                col_id = json.loads(meta_path.read_text(encoding="utf-8")).get("id")
                if col_id:
                    if col_id in seen_collection_ids:
                        issues.append(
                            ValidationIssue(
                                "error",
                                meta_path.as_posix(),
                                f"Duplicate collection id '{col_id}' (already in {seen_collection_ids[col_id]})",
                            )
                        )
                    else:
                        seen_collection_ids[col_id] = col_dir.as_posix()
            except json.JSONDecodeError:
                pass

        for song in songs:
            if song.id in seen_song_ids:
                issues.append(
                    ValidationIssue(
                        "error",
                        song.source_path.as_posix() if song.source_path else song.id,
                        f"Duplicate global song id '{song.id}' (already in {seen_song_ids[song.id]})",
                    )
                )
            else:
                seen_song_ids[song.id] = song.source_path.as_posix() if song.source_path else song.id

    return issues


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    strict = "--strict" in args
    positional = [a for a in args if not a.startswith("--")]
    root = Path(positional[0]) if positional else Path("collections")

    issues = validate_repository(root)
    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]

    for issue in issues:
        print(issue.format())

    print(f"Validation complete: {len(errors)} error(s), {len(warnings)} warning(s).")
    if errors or (strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
