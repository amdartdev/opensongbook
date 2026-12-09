## Summary
Briefly describe the songs added, corrections made, or tooling improvements in this pull request.

## Copyright & Open-License Verification Checklist (Required)
- [ ] Every added/modified `.cho` file declares an approved `{license: ...}` (`Public Domain`, `CC0-1.0`, `CC-BY-4.0`, or `CC-BY-SA-4.0`).
- [ ] Every `Public Domain` song has a verified pre-1929 `{year}` and historical `{source}` (no modern copyrighted revisions or CCLI-restricted lyrics).
- [ ] Every Creative Commons song includes `{author}` and a `{source}` link to the author's license grant.

## Quality & Build Verification
- [ ] Ran `python tools/validator.py --strict collections` with 0 errors and 0 warnings.
- [ ] Ran `python -m unittest discover -s tests -v` with all tests passing.
- [ ] Stanza blocks (`{start_of_...}` / `{end_of_...}`) and inline `[Chord]` brackets are balanced.
