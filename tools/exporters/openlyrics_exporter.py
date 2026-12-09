"""OpenLyrics 0.9 XML exporter compatible with OpenLP, OpenSong, and FreeShow."""

from __future__ import annotations

from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from tools.parser import Collection, Song

OPENLYRICS_NS = "http://openlyrics.info/namespace/2009/song"
OPENLYRICS_VERSION = "0.9"
FIXED_ZIP_DATETIME = (2026, 1, 1, 0, 0, 0)

ET.register_namespace("", OPENLYRICS_NS)


def _q(tag: str) -> str:
    return f"{{{OPENLYRICS_NS}}}{tag}"


def song_to_openlyrics_xml(
    song: Song,
    *,
    collection_title: str | None = None,
    modified_date: str = "2026-01-01T00:00:00Z",
) -> bytes:
    """Serialize a canonical Song to UTF-8 OpenLyrics 0.9 XML bytes."""
    root = ET.Element(
        _q("song"),
        {
            "version": OPENLYRICS_VERSION,
            "createdIn": "Open Hymnal Database",
            "modifiedIn": "Open Hymnal Database",
            "modifiedDate": modified_date,
        },
    )

    props = ET.SubElement(root, _q("properties"))

    titles = ET.SubElement(props, _q("titles"))
    title_el = ET.SubElement(titles, _q("title"))
    title_el.text = song.title
    if song.subtitle:
        sub_el = ET.SubElement(titles, _q("title"))
        sub_el.text = song.subtitle

    if song.authors or song.composers:
        authors_el = ET.SubElement(props, _q("authors"))
        for author in song.authors:
            a_el = ET.SubElement(authors_el, _q("author"), {"type": "words"})
            a_el.text = author
        for composer in song.composers:
            c_el = ET.SubElement(authors_el, _q("author"), {"type": "music"})
            c_el.text = composer

    copyright_el = ET.SubElement(props, _q("copyright"))
    copyright_el.text = song.copyright or song.license

    if song.year is not None:
        released_el = ET.SubElement(props, _q("released"))
        released_el.text = str(song.year)

    if song.musical_key:
        key_el = ET.SubElement(props, _q("key"))
        key_el.text = song.musical_key

    if song.tempo is not None:
        tempo_el = ET.SubElement(props, _q("tempo"), {"type": "bpm"})
        tempo_el.text = str(song.tempo)

    if song.verse_order:
        tag_to_id = {v.tag: v.id for v in song.verses}
        mapped_order = [tag_to_id.get(tag, tag.lower()) for tag in song.verse_order]
        vo_el = ET.SubElement(props, _q("verseOrder"))
        vo_el.text = " ".join(mapped_order)

    if collection_title:
        songbooks_el = ET.SubElement(props, _q("songbooks"))
        sb_attrs = {"name": collection_title}
        if song.number is not None:
            sb_attrs["entry"] = str(song.number)
        ET.SubElement(songbooks_el, _q("songbook"), sb_attrs)

    if song.tags:
        themes_el = ET.SubElement(props, _q("themes"))
        for tag in song.tags:
            t_el = ET.SubElement(themes_el, _q("theme"))
            t_el.text = tag

    if song.source:
        comments_el = ET.SubElement(props, _q("comments"))
        comment_el = ET.SubElement(comments_el, _q("comment"))
        comment_el.text = f"License: {song.license} | Source: {song.source}"

    lyrics_el = ET.SubElement(root, _q("lyrics"))
    for verse in song.verses:
        verse_el = ET.SubElement(lyrics_el, _q("verse"), {"name": verse.id})
        lines_el = ET.SubElement(verse_el, _q("lines"))
        lyric_lines = verse.clean_lyrics.splitlines()
        if lyric_lines:
            lines_el.text = lyric_lines[0]
            for extra_line in lyric_lines[1:]:
                br = ET.SubElement(lines_el, _q("br"))
                br.tail = extra_line

    ET.indent(root, space="  ")
    xml_body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return xml_body + b"\n"


def export_collection_openlyrics(
    collection: Collection,
    dist_root: Path,
    *,
    updated_at: str,
) -> Path:
    """Export all songs in a collection as an OpenLyrics 0.9 XML .zip archive."""
    lang = collection.metadata.language
    col_id = collection.metadata.id

    out_dir = dist_root / "openlyrics" / lang
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{col_id}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for song in collection.songs:
            prefix = f"{song.number:03d}-" if song.number is not None else ""
            filename = f"{prefix}{song.slug}.xml"
            xml_bytes = song_to_openlyrics_xml(
                song,
                collection_title=collection.metadata.title,
                modified_date=updated_at,
            )
            info = zipfile.ZipInfo(filename=filename, date_time=FIXED_ZIP_DATETIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, xml_bytes)

    return zip_path
