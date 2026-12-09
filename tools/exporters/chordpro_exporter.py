"""Normalized ChordPro (.cho) ZIP bundle exporter."""

from __future__ import annotations

from pathlib import Path
import zipfile

from tools.parser import Collection, Song

FIXED_ZIP_DATETIME = (2026, 1, 1, 0, 0, 0)

KIND_DIRECTIVES: dict[str, tuple[str, str]] = {
    "verse": ("start_of_verse", "end_of_verse"),
    "chorus": ("start_of_chorus", "end_of_chorus"),
    "bridge": ("start_of_bridge", "end_of_bridge"),
    "prechorus": ("start_of_prechorus", "end_of_prechorus"),
    "tag": ("start_of_tag", "end_of_tag"),
}


def format_normalized_chordpro(song: Song) -> str:
    """Render a canonical Song back into clean, normalized ChordPro format."""
    lines: list[str] = [f"{{title: {song.title}}}"]
    if song.subtitle:
        lines.append(f"{{subtitle: {song.subtitle}}}")
    for author in song.authors:
        lines.append(f"{{author: {author}}}")
    for composer in song.composers:
        lines.append(f"{{composer: {composer}}}")
    if song.musical_key:
        lines.append(f"{{key: {song.musical_key}}}")
    if song.tempo is not None:
        lines.append(f"{{tempo: {song.tempo}}}")
    if song.time_signature:
        lines.append(f"{{time: {song.time_signature}}}")
    if song.year is not None:
        lines.append(f"{{year: {song.year}}}")
    lines.append(f"{{language: {song.language}}}")
    lines.append(f"{{license: {song.license}}}")
    if song.copyright and song.copyright != song.license:
        lines.append(f"{{copyright: {song.copyright}}}")
    if song.source:
        lines.append(f"{{source: {song.source}}}")
    if song.tags:
        lines.append(f"{{tags: {', '.join(song.tags)}}}")
    if song.verse_order:
        lines.append(f"{{verse_order: {' '.join(song.verse_order)}}}")

    for verse in song.verses:
        start_dir, end_dir = KIND_DIRECTIVES.get(verse.kind, ("start_of_verse", "end_of_verse"))
        lines.append("")
        lines.append(f"{{{start_dir}: {verse.label}}}")
        lines.append(verse.raw_lyrics)
        lines.append(f"{{{end_dir}}}")

    return "\n".join(lines) + "\n"


def export_collection_chordpro(collection: Collection, dist_root: Path) -> Path:
    """Export all songs in a collection as a normalized ChordPro .zip archive."""
    lang = collection.metadata.language
    col_id = collection.metadata.id

    out_dir = dist_root / "chordpro" / lang
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{col_id}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for song in collection.songs:
            prefix = f"{song.number:03d}-" if song.number is not None else ""
            filename = f"{prefix}{song.slug}.cho"
            cho_bytes = format_normalized_chordpro(song).encode("utf-8")
            info = zipfile.ZipInfo(filename=filename, date_time=FIXED_ZIP_DATETIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, cho_bytes)

    return zip_path
