# AGENTS.md

Mandatory governance rules for all AI agents (primary, subagents, authoring, and reviewing) working in `gdal-which-format`.

## 1. Mandatory Tracking in `LEDGER.md`

- **Every user prompt and every significant decision, milestone, scope change, rubric adjustment, verification pass, or blocker MUST be appended to `LEDGER.md`.**
- `LEDGER.md` uses **JSONL format** inside its fenced ` ```jsonl ` block: one valid, self-contained JSON object per line, strictly append-only (never delete or rewrite prior entries).
- Required JSONL keys:
  - `seq`: monotonically increasing integer
  - `timestamp`: ISO-8601 timestamp with timezone offset
  - `type`: one of `"prompt"`, `"decision"`, `"milestone"`, `"verification"`, `"issue"`
  - `actor`: `"user"`, `"agent"`, or subagent role
  - `topic` or `summary`: short snake_case key or title
  - `decision` / `prompt` / `details`: concise description
- Always validate `LEDGER.md` JSONL lines with `scripts/verify_book.py` before finishing work or committing.

## 2. Hard Legal & Licensing Boundary (NO Source Inspection)

- **DO NOT inspect, read, summarize from source, disassemble, or quote source code of closed-source/proprietary software or software under restrictive licenses such as AGL, AGPL, or BSL (Business Source License / source-available).**
- Explicitly forbidden source trees include (non-exhaustive):
  - **Kakadu SDK** (including `cpp/third_party/kakadu/` inside `gdal-autotest2` or anywhere else)
  - ERDAS **ECW/JP2ECW** SDK
  - Extensis/LizardTech **MrSID/JP2MrSID** SDK
  - Esri **FileGDB SDK** (note: `OpenFileGDB` is GDAL's independent MIT-licensed clean-room driver)
  - Oracle **OCI** SDK
  - ODA / Teigha **DWG** SDK
  - Any dependency or driver under **AGL**, **AGPL**, **BSL**, or proprietary/commercial-only licenses
- Permitted sources for those formats/drivers:
  1. Official public driver documentation (`https://gdal.org/en/stable/drivers/...`)
  2. Public format specifications, standards (ISO/OGC), RFCs, and vendor public documentation
  3. Wikipedia pages and reputable secondary references
  4. Public test code in `https://github.com/schwehr/gdal-autotest2` (for example `python/gdrivers/jp2kak_test.py` and `cpp/frmts/jp2kak/*_test.cc` / `jp2kakdataset_fuzzer.cc`) — test code only, **never** third-party SDK source!
- Note: `OSGeo/PROJ` (MIT/X), `libgeos/geos` (LGPL-2.1-or-later), and `OSGeo/gdal` core (MIT/X) are OSI-approved open-source projects and MAY be inspected from scratch clones (outside this repository) for user, contributor, and maintainer documentation. The no-source-inspection rule strictly applies to closed-source, proprietary, AGPL/AGL, BSL, and SSPL software and third-party SDKs.

## 3. Evaluation & Metrics Integrity

- Maintain **more than 50 raster metrics** (`R01`–`R55`, 55 total) and **more than 50 vector metrics** (`V01`–`V55`, 55 total) in `data/metrics_raster.json` and `data/metrics_vector.json`.
- Evaluate **every** driver in the official GDAL 3.13 raster index (160 drivers) and vector index (86 drivers), plus a dedicated **dual-mode (raster + vector)** ranking for every driver supporting both data models.
- **Do not fudge scores** to force a preconceived ranking. Calibrate rubrics and weights transparently first, compute scores deterministically via `scripts/score_drivers.py`, and report real trade-offs.
- For every driver that exposes creation options, open options, layer creation options, or notable configuration options, enumerate relevant settings and give concrete, opinionated recommendations (including exact option values and trade-offs).
- Document required dependencies, their SPDX license, maintenance health, security/fuzzing posture, portability, build complexity, and vendor lock-in risk.

## 4. `gdal-autotest2` Evidence

- Clone/read `https://github.com/schwehr/gdal-autotest2` from scratch storage (never commit the clone into this repository).
- Summarize empirical test coverage (Python/C++ test file counts, test functions, assertions, fuzzers, test fixtures, skipped/conditional patterns) for drivers covered in `gdal-autotest2`, with a dedicated deep-dive on **Kakadu (`jp2kak`)** drawn strictly from `gdal-autotest2` tests and public docs.

## 5. Required References in Every Section

Every major chapter / section MUST include links to:
1. **Primary sources**: official GDAL docs, format specifications, RFCs, OGC/ISO standards, upstream project docs (stored in `references.bib` and/or direct verified URLs).
2. **Wikipedia**: key `https://en.wikipedia.org/wiki/...` links (verified HTTP 200).
3. **YouTube videos**: a few (2–5+) relevant, verified `https://www.youtube.com/watch?v=<ID>` links obtained via verified search / oEmbed check. **Never fabricate URLs, DOIs, or YouTube IDs.**

## 6. Repository Layout & Hygiene

- `_quarto.yml`, `index.qmd`, `chapters/**/*.qmd`, `appendices/*.qmd`, `references.bib`, `styles.css`, `BUGS.md`
- `data/`: canonical JSON datasets (metrics, driver metadata, option recommendations, evaluations, rankings, dependency profiles, `gdal-autotest2` metrics, verified link cache)
- `scripts/`: reproducible extraction, scoring, charting, and verification scripts
- `figures/`: generated SVG/PNG figures produced from `data/`
- Never commit `_book/`, `_freeze/`, `.quarto/`, `__pycache__/`, `scratch/`, or editor backups (`*~`).

## 7. Verification Gates

Before committing or declaring completion:
1. Run `python3 scripts/score_drivers.py` and verify deterministic output.
2. Run `python3 scripts/verify_book.py` (validates `LEDGER.md` JSONL, >50 metrics each, 100% driver coverage, rankings consistency, license-boundary checks, required references/Wikipedia/YouTube sections, zero fabricated/broken links from cache).
3. Run `quarto render` with zero errors.
4. Keep `LEDGER.md` updated with verification results.

## 8. `BUGS.md` Errata & Bug Registry

- Record every verified bug or mistake discovered in `OSGeo/PROJ`, `libgeos/geos`, or `OSGeo/gdal` source code, official documentation, academic papers/standards, referenced Wikipedia pages, referenced YouTube videos, or the handbook itself in `BUGS.md` (and mirrored in `appendices/app-d-bugs-and-errata.qmd`).
- Every entry MUST be empirically verified with exact `file:line`, commit SHA, URL, or reproduction command, and MUST check for and link any existing upstream GitHub issue or PR (or state explicitly that none was found on the verification date).

## 9. Difficulty Levels & Multi-Perspective Coverage

- Every Part title in `_quarto.yml` and every `.qmd` file (`index.qmd`, `chapters/**/*.qmd`, `appendices/*.qmd`) MUST indicate its difficulty level (`Beginner`, `Intermediate`, `Advanced`, `Expert`, or an explicit range) and target perspectives (`User`, `Contributor`, `Maintainer`).
- Within multi-level chapters, tag major `##` sections with their difficulty level (`[Beginner]`, `[Intermediate]`, `[Advanced]`, `[Expert]`).

## 10. Open-Source Contribution Topics

- Every `.qmd` file (`index.qmd`, `chapters/**/*.qmd`, `appendices/*.qmd`) MUST include `### Contribution Topics for Users` (3–5 actionable bullets) and `### Contribution Topics for Developers` (3–5 actionable bullets).
