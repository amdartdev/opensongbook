"""Canonical JSON and compressed ZIP collection exporter."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import zipfile

from tools.parser import Collection

FIXED_ZIP_DATETIME = (2026, 1, 1, 0, 0, 0)


def build_collection_payload(collection: Collection, *, updated_at: str) -> dict[str, Any]:
    """Build the canonical open-hymnal.collection.v1 dictionary."""
    meta = collection.metadata
    return {
        "format": "open-hymnal.collection.v1",
        "id": meta.id,
        "title": meta.title,
        "abbreviation": meta.abbreviation,
        "language": meta.language,
        "description": meta.description,
        "license": meta.license,
        "version": meta.version,
        "updatedAt": updated_at,
        "maintainers": list(meta.maintainers),
        "songCount": len(collection.songs),
        "songs": [song.to_dict() for song in collection.songs],
    }


def export_collection_json(
    collection: Collection,
    dist_root: Path,
    *,
    updated_at: str,
) -> tuple[Path, Path]:
    """Export canonical JSON and its deterministic .zip bundle."""
    lang = collection.metadata.language
    col_id = collection.metadata.id

    out_dir = dist_root / "collections" / lang
    out_dir.mkdir(parents=True, exist_ok=True)

    payload = build_collection_payload(collection, updated_at=updated_at)
    json_bytes = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    json_path = out_dir / f"{col_id}.json"
    json_path.write_bytes(json_bytes)

    zip_path = out_dir / f"{col_id}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        info = zipfile.ZipInfo(filename=f"{col_id}.json", date_time=FIXED_ZIP_DATETIME)
        info.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(info, json_bytes)

    return json_path, zip_path
