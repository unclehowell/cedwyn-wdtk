# Changelog

## [Unreleased]

### Added
- `tools/check_served_register.py`: read-only check of the served `/wdtk/` register (default) or local `public/` (`--local`). It compares the request list and status tiles on the page with `public/data/index.json`, confirms every thread page and JSON file loads, and reports count-basis and version drift between the page footer, the stylesheet cache key, `index.json` and `.version`. It changes nothing and serves nothing; `--strict` turns warnings into a non-zero exit code.

## [1.0.2] - 2026-10-24

### Fixed
- Change the five-stat summary from five cramped columns to three columns on screens at or below 420px wide, improving readability on phones.
- Refresh the stylesheet cache key and synchronize the JSON index version.

### Validated
- Visible summary counts match the current machine-readable index: 7 requests, 3 refusals, 8 “not held”, 6 missed deadlines and 254 open days.
- No request thread content or status was changed.
