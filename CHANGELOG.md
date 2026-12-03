# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.1] - 2026-12-03

### Fixed

- Drift alerts no longer flag a marker recovering from the bottom of its range toward the middle as a "steady change toward a limit". The latest result must now be in the half of the range nearest the limit it's heading for.
- The doctor summary titles its table "All markers" instead of "Other" when every result was entered by hand.

### Changed

- The README is rewritten for people using Vial, with screenshots; developer documentation moves to CONTRIBUTING.md.
- The Windows installer is two screens: it starts installing straight away, then offers to open Vial. No welcome, licence, folder or confirmation pages.
- The macOS disk image opens on a branded window with the app, an arrow and the Applications folder.

## [0.3.0] - 2026-12-03

### Added

- Desktop app for Windows and macOS: the same app in a native window, with installers built for every release. A Windows installer that needs no administrator rights and keeps your data on uninstall, and a macOS disk image. Runs one copy per data folder, and shares data with the `vial` command.
- A welcome page on first open, explaining what Vial does and offering to import a first report or enter one by hand.

## [0.2.0] - 2026-12-03

### Added

- Drift alerts: results that deserve a look although the lab didn't flag them. Vial compares each marker with its own history and notes a steady change toward a reference limit, a result close to a limit and heading for it, or one far from your usual value, alongside results that are out of range. Shown in a "Worth a look" list on the overview (scoped to the selected view), in the results table and on each marker's page, and dismissible until a newer result arrives.
- For your doctor: a summary built for a clinic visit. Every marker in one table with a column per report date, lab flags, the direction of change and the reference range, plus what's worth a look and your life events. Choose the period, all markers or one view, and whether to include life events and the original PDFs. Share it by printing or saving as PDF, as a zip (summary, spreadsheets and original reports), as an email draft that opens in your own mail app with the files attached, or as plain text for a patient portal. Vial never sends anything itself.
- Name, year of birth and sex can be set for the summary's header.

## [0.1.0] - 2026-11-28

First release: a developer preview that runs in the browser from a Python package.

### Added

- Import lab report PDFs, parsed locally by vial-parser 0.2.1, and store them by content hash so a report can't be imported twice.
- Review each draft report beside the original PDF, with the selected result highlighted on the page; correct, accept or remove results, then confirm.
- Enter a report by hand, and add results the parser missed.
- Overview of every marker's latest value, reference range, history and status, with a featured trend.
- Per-marker trend charts on a time scale, converting units between labs where possible.
- Life-events timeline, drawn on every trend chart.
- Views: focus on a set of markers from eight condition templates or picked by hand, with short descriptions of each marker.
- Your data page: data folder location, CSV export of results and events, and a complete backup download.
- `vial` command that starts the server and opens the app; the built UI ships inside the package.
- Local-only protection: requests for other host names and cross-site writes are refused.
- Dark theme following the system setting.

[Unreleased]: https://github.com/GarrySinghBr/vial/compare/v0.3.1...HEAD
[0.3.1]: https://github.com/GarrySinghBr/vial/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/GarrySinghBr/vial/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/GarrySinghBr/vial/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/GarrySinghBr/vial/releases/tag/v0.1.0
