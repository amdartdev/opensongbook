# Contributing to Open Songbook

Thank you for helping build an open, app-agnostic, legally clean library of Christian hymns, carols, psalms, and open-licensed worship songs!

Every contribution — whether fixing a single comma in a hymn, adding guitar chords, translating into a new language, or improving the build pipeline — helps churches and developers worldwide.

---

## Community Rules & Core Principles

By participating in this project, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md) and these non-negotiable standards:

1. **Strict Copyright & Open-License Hygiene**:
   - **Never** submit copyrighted commercial worship songs (CCLI-managed songs, modern copyrighted arrangements, or modern copyrighted translations/paraphrases).
   - Every `.cho` file **must** include an approved `{license: ...}` directive: `Public Domain`, `CC0-1.0`, `CC-BY-4.0`, or `CC-BY-SA-4.0`.
   - Every `Public Domain` song **must** include `{year: YYYY}` (`< 1929` verified pre-1929 publication) and `{source: ...}` citing the historical hymnal or publication.
   - Every Creative Commons song **must** include `{author: ...}` and `{source: ...}` linking to the rights holder's explicit license release.
   - Read [docs/LICENSE_POLICY.md](docs/LICENSE_POLICY.md) for full details.
2. **Historical Accuracy & Text Fidelity**:
   - Preserve verified historical public-domain wording rather than silently modernizing copyrighted revisions.
   - If multiple historic variants exist, note the source hymnal in `{source: ...}`.
3. **App-Agnostic Simplicity**:
   - Keep `.cho` files clean, portable, and free of app-specific presentation hacks (colors, fonts, slide timing).
   - Keep tooling zero-dependency (Python 3.11+ standard library) and deterministic.

---

## Ways to Contribute

### Option A: Non-Technical Song Submission (No Git Required)
1. Open a new issue using the **[Submit a Public Domain / Open-Licensed Song](.github/ISSUE_TEMPLATE/song-submission.yml)** form.
2. Fill in the title, author, publication year, license, verification source, and lyrics.
3. A maintainer will verify the license, format it as `.cho`, and merge it with credit to you!

### Option B: Edit or Add Songs via the GitHub Web Editor
1. Navigate to `collections/<lang>/<collection-slug>/`.
2. Click **Add file → Create new file** (or click the pencil icon on an existing `.cho` file to fix a typo or add chords).
3. Follow the [Authoring Guide](docs/AUTHORING_GUIDE.md) for directives, stanza blocks, and inline chords.
4. Open a Pull Request and complete the checklist in the PR template. GitHub Actions will automatically run `validator.py` and the full test suite on your PR.

### Option C: Local Git Workflow (Developers & Bulk Contributors)
1. Fork the repository and create a feature branch:
   ```bash
   git checkout -b add/nearer-my-god-to-thee
   ```
2. Add or edit `.cho` files under `collections/<lang>/<collection-slug>/`.
3. Validate and test locally (Python 3.11+, zero external packages):
   ```bash
   python tools/validator.py --strict collections
   python -m unittest discover -s tests -v
   python tools/build_catalog.py --collections collections --dist dist
   ```
4. Commit your changes with a clear message (e.g., `feat(en/classic-hymns): add Nearer, My God, to Thee (1841)`) and open a Pull Request.

---

## Adding a New Collection or Language

We strongly encourage collections in every language!

1. Create a folder at `collections/<bcp47-lang>/<kebab-case-slug>/` (for example, `collections/es/himnos-clasicos/`).
2. Add a `collection.json` matching [schemas/collection.v1.schema.json](schemas/collection.v1.schema.json):
   - `id` must follow `<lang>_<slug_with_underscores>` (e.g., `es_himnos_clasicos`).
   - `language` must match the parent folder name (`es`).
   - `version` must follow SemVer (`1.0.0`).
3. Add verified `.cho` song files (`001-song-slug.cho`, `002-...`).
4. Run `python tools/validator.py --strict collections` and `python -m unittest discover -s tests -v` to verify `0` errors and `0` warnings.

---

## Pull Request Review Criteria

Before a PR is merged, maintainers verify:
- [ ] CI passes (`validator.py --strict` + full `unittest` suite + dry-run catalog build).
- [ ] License and historical publication source are independently verifiable.
- [ ] Stanza labels, punctuation, and optional inline chords are clean and singable.
- [ ] No unintended changes to unrelated collections or build artifacts.
