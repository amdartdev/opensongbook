# License & Copyright Policy

Strict legal hygiene is a foundational requirement of the Open Hymnal Database. This repository is designed to be safely consumed by any church, developer, or open-source presentation tool without requiring CCLI or commercial licensing agreements.

## Approved Licenses

Every `.cho` song file **MUST** declare a `{license: ...}` directive matching one of the following exact values:

| License Value | Meaning | Requirements |
| --- | --- | --- |
| `Public Domain` | Historical work whose copyright has expired or was never copyrighted. | Must include `{year: YYYY}` (verified pre-1929 publication for US PD) and `{source: ...}` citing the historical hymnal or publication. |
| `CC0-1.0` | Dedicated to the public domain by the copyright holder under Creative Commons Zero 1.0. | Must include `{author: ...}` and `{source: ...}` linking to the author's CC0 release. |
| `CC-BY-4.0` | Creative Commons Attribution 4.0 International. | Must include `{author: ...}` and `{source: ...}` so downstream apps can display attribution. |
| `CC-BY-SA-4.0` | Creative Commons Attribution-ShareAlike 4.0 International. | Must include `{author: ...}` and `{source: ...}`. Derivatives must retain CC-BY-SA-4.0. |

## Strictly Prohibited Content

The following are **never** accepted and will be rejected in review and CI:

- Commercial modern worship songs (e.g., CCLI-managed catalogs, Hillsong, Elevation, Bethel, Sovereign Grace, Getty Music, etc.) unless explicitly released by the rights holder under an approved open license above.
- Modern copyrighted translations, paraphrases, or updated lyrics of older public-domain hymns (e.g., a 1980s modernization of a 1700s hymn).
- Copyrighted modern choral arrangements or proprietary chord transcriptions copied from commercial songbooks.
- Works with ambiguous or unverified publication dates (e.g., 1929–present without explicit CC license proof).

## Verifying Public Domain Status

Before submitting a `Public Domain` hymn:

1. **Check the lyricist and translator**: Both the original text and the specific translation (if translated from German, Latin, Gaelic, etc.) must be in the public domain.
2. **Verify publication year**: Confirm the text appeared in print **prior to 1929** (e.g., via *Hymnary.org*, *Cyber Hymnal*, *The English Hymnal (1906)*, *Scottish Psalter (1650)*, or scanned historical hymnals).
3. **Avoid modern "edited" texts**: Use the verified historical public-domain text rather than recent hymnal revisions.
4. **Cite your source**: Add `{source: ...}` referencing the historical publication (for example, `{source: Olney Hymns (1779)}`).

## Automated Enforcement

Our CI pipeline (`tools/validator.py`) automatically fails any pull request if:
- A song omits `{license: ...}` or uses an unapproved license string.
- A `Public Domain` song omits `{year: ...}` or `{source: ...}`, or declares a year `>= 1929`.
- A song contains prohibited commercial copyright markers (e.g., `CCLI`, `All Rights Reserved`).

## Takedown & Corrections

If you believe any file in this repository inadvertently infringes copyright, please open an issue immediately with the file path and copyright details. Verified claims are removed promptly.
