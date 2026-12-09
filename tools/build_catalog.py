"""Orchestrates validation, multi-format compilation, SHA-256 checksums, and manifest.json."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import html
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

    index_path = dist_root / "index.html"
    index_path.write_text(_render_index_html(manifest), encoding="utf-8")
    return manifest


def _render_index_html(manifest: dict[str, Any]) -> str:
    """Render a clean static landing page at dist/index.html for GitHub Pages."""
    title = html.escape(manifest["catalogName"])
    updated_at = html.escape(manifest["updatedAt"])
    all_sqlite = manifest["globalArtifacts"]["allSongsSqlite"]
    total_songs = sum(c["songCount"] for c in manifest["collections"])

    rows_html: list[str] = []
    for col in manifest["collections"]:
        fmts = col["formats"]
        links = " &middot; ".join(
            [
                f'<a href="{html.escape(fmts["json"]["url"])}">JSON</a>',
                f'<a href="{html.escape(fmts["zip"]["url"])}">ZIP</a>',
                f'<a href="{html.escape(fmts["openlyrics"]["url"])}">OpenLyrics 0.9</a>',
                f'<a href="{html.escape(fmts["chordpro"]["url"])}">ChordPro</a>',
                f'<a href="{html.escape(fmts["sqlite"]["url"])}">SQLite</a>',
            ]
        )
        rows_html.append(
            "        <tr>\n"
            f"          <td><strong>{html.escape(col['title'])}</strong><br>"
            f"<code>{html.escape(col['id'])}</code></td>\n"
            f"          <td>{html.escape(col['language'])}</td>\n"
            f"          <td>{col['songCount']}</td>\n"
            f"          <td>{html.escape(col['license'])}</td>\n"
            f"          <td>v{html.escape(col['version'])}</td>\n"
            f"          <td>{links}</td>\n"
            "        </tr>"
        )

    rows_block = "\n".join(rows_html)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    :root {{ color-scheme: light dark; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }}
    body {{ max-width: 960px; margin: 2.5rem auto; padding: 0 1.25rem; line-height: 1.6; }}
    h1 {{ margin-bottom: 0.25rem; }}
    .meta {{ opacity: 0.75; margin-top: 0; }}
    .cards {{ display: flex; flex-wrap: wrap; gap: 0.75rem; margin: 1.5rem 0; }}
    .btn {{ display: inline-block; padding: 0.55rem 0.9rem; border: 1px solid currentColor; border-radius: 6px; text-decoration: none; font-weight: 600; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 1rem; }}
    th, td {{ text-align: left; padding: 0.65rem 0.5rem; border-bottom: 1px solid rgba(128,128,128,0.3); vertical-align: top; }}
    code {{ font-size: 0.85em; opacity: 0.8; }}
    footer {{ margin-top: 2.5rem; font-size: 0.9rem; opacity: 0.75; }}
  </style>
</head>
<body>
  <h1>{title}</h1>
  <p class="meta">Open-source, app-agnostic Public Domain &amp; open-licensed Christian songs &amp; hymns &middot; {len(manifest['collections'])} collections &middot; {total_songs} songs &middot; Updated {updated_at}</p>

  <div class="cards">
    <a class="btn" href="manifest.json">manifest.json</a>
    <a class="btn" href="{html.escape(all_sqlite['url'])}">all-songs.sqlite ({all_sqlite['sizeBytes']:,} bytes)</a>
    <a class="btn" href="https://github.com/amdartdev/opensongbook">GitHub Repository</a>
  </div>

  <h2>Collections</h2>
  <table>
    <thead>
      <tr>
        <th>Collection</th>
        <th>Lang</th>
        <th>Songs</th>
        <th>License</th>
        <th>Version</th>
        <th>Downloads</th>
      </tr>
    </thead>
    <tbody>
{rows_block}
    </tbody>
  </table>

  <footer>
    Format: <code>{html.escape(manifest['format'])}</code> &middot; All download URLs in <code>manifest.json</code> are relative and verified with SHA-256 checksums.
  </footer>
</body>
</html>
"""


def _prefix_manifest_urls(manifest: dict[str, Any], prefix: str) -> dict[str, Any]:
    """Return a copy of manifest with all relative artifact URLs prefixed (e.g. 'dist/')."""
    clean_prefix = prefix.strip("/") + "/"
    cloned = json.loads(json.dumps(manifest))
    if "globalArtifacts" in cloned:
        for ref in cloned["globalArtifacts"].values():
            ref["url"] = clean_prefix + ref["url"]
    for col in cloned.get("collections", []):
        for ref in col.get("formats", {}).values():
            ref["url"] = clean_prefix + ref["url"]
    return cloned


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
    parser.add_argument(
        "--root-manifest",
        type=Path,
        default=None,
        help="Optional path to also write a root manifest.json with dist-prefixed URLs",
    )
    args = parser.parse_args(argv)

    try:
        manifest = build_catalog(args.collections, args.dist, updated_at=args.updated_at)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.root_manifest is not None:
        rel_prefix = args.dist.as_posix()
        root_manifest = _prefix_manifest_urls(manifest, rel_prefix)
        root_bytes = (json.dumps(root_manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        args.root_manifest.write_bytes(root_bytes)

    total_songs = sum(c["songCount"] for c in manifest["collections"])
    print(
        f"Built {len(manifest['collections'])} collection(s) ({total_songs} songs) "
        f"into {args.dist.as_posix()}/manifest.json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
