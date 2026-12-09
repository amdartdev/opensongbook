"""Orchestrates validation, multi-format compilation, SHA-256 checksums, and manifest.json."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.exporters.chordpro_exporter import export_collection_chordpro
from tools.exporters.json_exporter import export_collection_json
from tools.exporters.openlyrics_exporter import export_collection_openlyrics
from tools.exporters.sqlite_exporter import (
    export_all_songs_sqlite,
    export_collection_sqlite,
)
from tools.parser import Collection, discover_collections, load_collection
from tools.validator import validate_repository


def sha256_file(path: Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_ref(path: Path, dist_root: Path) -> dict[str, Any]:
    """Create a relative artifact descriptor with sizeBytes and sha256."""
    rel_url = path.relative_to(dist_root).as_posix()
    return {
        "url": rel_url,
        "sizeBytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def build_catalog(
    collections_root: Path,
    dist_root: Path,
    *,
    updated_at: str | None = None,
    catalog_name: str = "Open Hymnal Database",
    clean: bool = True,
) -> dict[str, Any]:
    """Validate all collections, build all distribution formats, and emit dist/manifest.json."""
    issues = validate_repository(collections_root)
    errors = [i for i in issues if i.severity == "error"]
    if errors:
        formatted = "\n".join(e.format() for e in errors)
        raise RuntimeError(f"Build aborted due to {len(errors)} validation error(s):\n{formatted}")

    timestamp = updated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if clean and dist_root.exists():
        shutil.rmtree(dist_root)
    dist_root.mkdir(parents=True, exist_ok=True)

    collection_dirs = discover_collections(collections_root)
    collections: list[Collection] = [load_collection(d) for d in collection_dirs]
    collections.sort(key=lambda c: (c.metadata.language, c.metadata.id))

    manifest_collections: list[dict[str, Any]] = []

    for col in collections:
        json_path, zip_path = export_collection_json(col, dist_root, updated_at=timestamp)
        openlyrics_path = export_collection_openlyrics(col, dist_root, updated_at=timestamp)
        chordpro_path = export_collection_chordpro(col, dist_root)
        sqlite_path = export_collection_sqlite(col, dist_root, updated_at=timestamp)

        json_ref = artifact_ref(json_path, dist_root)
        meta = col.metadata
        manifest_collections.append(
            {
                "id": meta.id,
                "title": meta.title,
                "abbreviation": meta.abbreviation,
                "language": meta.language,
                "description": meta.description,
                "songCount": len(col.songs),
                "license": meta.license,
                "version": meta.version,
                "updatedAt": timestamp,
                "sizeBytes": json_ref["sizeBytes"],
                "sha256": json_ref["sha256"],
                "formats": {
                    "json": json_ref,
                    "zip": artifact_ref(zip_path, dist_root),
                    "openlyrics": artifact_ref(openlyrics_path, dist_root),
                    "chordpro": artifact_ref(chordpro_path, dist_root),
                    "sqlite": artifact_ref(sqlite_path, dist_root),
                },
            }
        )

    all_sqlite_path = export_all_songs_sqlite(collections, dist_root, updated_at=timestamp)

    manifest: dict[str, Any] = {
        "format": "open-hymnal.catalog.v1",
        "catalogName": catalog_name,
        "updatedAt": timestamp,
        "globalArtifacts": {
            "allSongsSqlite": artifact_ref(all_sqlite_path, dist_root),
        },
        "collections": manifest_collections,
    }

    manifest_path = dist_root / "manifest.json"
    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    manifest_path.write_bytes(manifest_bytes)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Open Hymnal Database distribution catalog.")
    parser.add_argument(
        "--collections",
        type=Path,
        default=Path("collections"),
        help="Path to source collections directory (default: collections)",
    )
    parser.add_argument(
        "--dist",
        type=Path,
        default=Path("dist"),
        help="Path to output dist directory (default: dist)",
    )
    parser.add_argument(
        "--updated-at",
        type=str,
        default=None,
        help="ISO-8601 UTC timestamp for deterministic builds (e.g., 2026-12-09T00:00:00Z)",
    )
    args = parser.parse_args(argv)

    try:
        manifest = build_catalog(args.collections, args.dist, updated_at=args.updated_at)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    total_songs = sum(c["songCount"] for c in manifest["collections"])
    print(
        f"Built {len(manifest['collections'])} collection(s) ({total_songs} songs) "
        f"into {args.dist.as_posix()}/manifest.json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
