# Consuming the Open Hymnal API & Static CDN Feeds

The Open Hymnal Database requires **zero backend infrastructure**. Every compiled artifact under `dist/` uses **relative URLs**, so the exact same code works against GitHub Pages, jsDelivr CDN, Cloudflare R2, S3, or a local `file://` mirror.

Replace `BASE_URL` below with your preferred mirror (for example, `https://<org>.github.io/<repo>/` or `https://cdn.jsdelivr.net/gh/<org>/<repo>@gh-pages/`).

---

## 1. JavaScript / TypeScript (Web, Node.js, Electron)

```ts
const BASE_URL = "https://amdartdev.github.io/opensongbook/";

async function sha256Hex(buffer: ArrayBuffer): Promise<string> {
  const hashBuffer = await crypto.subtle.digest("SHA-256", buffer);
  return Array.from(new Uint8Array(hashBuffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

async function fetchVerifiedCollection(collectionId: string) {
  const manifestRes = await fetch(new URL("manifest.json", BASE_URL));
  if (!manifestRes.ok) throw new Error(`Failed to fetch manifest: ${manifestRes.status}`);
  const manifest = await manifestRes.json();

  const entry = manifest.collections.find((c: { id: string }) => c.id === collectionId);
  if (!entry) throw new Error(`Collection not found: ${collectionId}`);

  const artifact = entry.formats.json;
  const res = await fetch(new URL(artifact.url, BASE_URL));
  if (!res.ok) throw new Error(`Failed to fetch collection: ${res.status}`);

  const rawBytes = await res.arrayBuffer();
  const actualHash = await sha256Hex(rawBytes);
  if (actualHash !== artifact.sha256) {
    throw new Error(`SHA-256 mismatch! Expected ${artifact.sha256}, got ${actualHash}`);
  }

  return JSON.parse(new TextDecoder().decode(rawBytes));
}
```

---

## 2. Dart / Flutter (Mobile & Desktop Apps)

```dart
import 'dart:convert';
import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;

class OpenHymnalClient {
  final Uri baseUri;
  OpenHymnalClient(String baseUrl) : baseUri = Uri.parse(baseUrl);

  Future<Map<String, dynamic>> fetchManifest() async {
    final res = await http.get(baseUri.resolve('manifest.json'));
    if (res.statusCode != 200) {
      throw Exception('Manifest HTTP ${res.statusCode}');
    }
    return jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> downloadVerifiedJson(
    Map<String, dynamic> artifactRef,
  ) async {
    final res = await http.get(baseUri.resolve(artifactRef['url'] as String));
    if (res.statusCode != 200) {
      throw Exception('Artifact HTTP ${res.statusCode}');
    }
    final actualSha = sha256.convert(res.bodyBytes).toString();
    final expectedSha = artifactRef['sha256'] as String;
    if (actualSha != expectedSha) {
      throw StateError('SHA-256 mismatch: expected $expectedSha, got $actualSha');
    }
    return jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
  }
}
```

> **Tip for offline mobile/desktop apps**: Download `manifest.globalArtifacts.allSongsSqlite.url` (`sqlite/all-songs.sqlite`), verify its `sha256`, and query `songs_fts` with SQLite FTS5 for instant `<2ms` offline search.

---

## 3. Python (CLI Tools, Presenters, Data Pipelines)

```python
import hashlib
import json
import sqlite3
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen

BASE_URL = "https://amdartdev.github.io/opensongbook/"


def fetch_bytes_verified(relative_url: str, expected_sha256: str) -> bytes:
    with urlopen(urljoin(BASE_URL, relative_url)) as resp:
        data = resp.read()
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected_sha256:
        raise ValueError(f"Checksum mismatch for {relative_url}: {actual} != {expected_sha256}")
    return data


def sync_all_songs_sqlite(dest: Path) -> None:
    with urlopen(urljoin(BASE_URL, "manifest.json")) as resp:
        manifest = json.loads(resp.read().decode("utf-8"))

    ref = manifest["globalArtifacts"]["allSongsSqlite"]
    db_bytes = fetch_bytes_verified(ref["url"], ref["sha256"])
    dest.write_bytes(db_bytes)

    # Instant FTS5 search
    conn = sqlite3.connect(dest)
    rows = conn.execute(
        """
        SELECT s.title, s.authors_json
        FROM songs_fts f
        JOIN songs s ON s.id = f.song_id
        WHERE songs_fts MATCH 'amazing AND grace'
        ORDER BY bm25(songs_fts)
        LIMIT 10
        """
    ).fetchall()
    print(rows)
    conn.close()
```
