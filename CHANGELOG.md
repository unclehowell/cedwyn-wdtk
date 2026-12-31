# Changelog

## [Unreleased]

### Added
- `tools/check_served_register.py`: read-only check of the served `/wdtk/` register (default) or local `public/` (`--local`). It compares the request list and status tiles on the page with `public/data/index.json`, confirms every thread page and JSON file loads, and reports count-basis and version drift between the page footer, the stylesheet cache key, `index.json` and `.version`. It changes nothing and serves nothing; `--strict` turns warnings into a non-zero exit code.

## [1.4.0] - 2026-12-31

### Added
- Seven request pages that were missing from the repository: `r/great_house_farm_llandough_sir_h/` and the six mirrored threads (dartmoor_pony_cull, legal_challenge_for_digital_id, wales_largest_most_significant_m, great_house_farm_llandough_nr_pe, eir_and_section_195_request_grea, great_house_farm_llandough_cardi_2).
- A visible "All requests" list on the dashboard, so every thread is reachable without opening a dialog and without JavaScript.
- Read-only `tools/check_served_register.py` (from the audit) checks the served page or local `public/` against `data/index.json`.

### Changed
- Source refresh from the verified live register: 14 public WhatDoTheyKnow requests, with the latest `wdtk_status` labels (checked 15 and 17 December 2026, latest 17 December 2026, 06:20 GMT) and the latest thread JSON files.
- Dashboard gauges, tiles, authority bars and `data/index.json` stats are recalculated from the 14 thread files: 14 requests, 73 messages, 37 received, 20 files, 489 open days to 7 December 2026, 8 of 14 threads with a reply beyond acknowledgement. Curated figures (response dates 5/8, refusals 4/8) stay on the 8 assessed threads and say so on the page.
- One version across the release: `.version`, `data/index.json`, page footers and the stylesheet cache key all read 1.4.0. Footer dates now read "dashboard figures as at 7 December 2026 · WhatDoTheyKnow labels checked 17 December 2026, 06:20 GMT".
- Thread pages use relative JSON links (`../../data/<slug>.json`), so they work at the site root and under `/wdtk/`.

### Fixed
- `data/index.json` no longer lists a page folder that does not exist (`great_house_farm_llandough_sir_h`).
- Stats are consistent with the page: `messages` and `received` match the sum of the 14 thread files; the stale "pending refresh" gauge note is removed.

### Validated
- `python3 -m py_compile tools/check_served_register.py` passes.
- `python3 tools/check_served_register.py --local` passes with 0 fail.
- No Proton content, no personal data and no external email were published. Status wording is a public WhatDoTheyKnow label; assessments are marked as curated or not curated.

## [1.0.2] - 2026-10-24

### Fixed
- Change the five-stat summary from five cramped columns to three columns on screens at or below 420px wide, improving readability on phones.
- Refresh the stylesheet cache key and synchronize the JSON index version.

### Validated
- Visible summary counts match the current machine-readable index: 7 requests, 3 refusals, 8 “not held”, 6 missed deadlines and 254 open days.
- No request thread content or status was changed.
