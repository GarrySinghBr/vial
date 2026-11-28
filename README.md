# Vial

A local-first lab results platform that turns lab report PDFs into a longitudinal, standardized record of your biomarkers.

Vial ingests reports from any lab through [vial-parser](https://github.com/GarrySinghBr/vial-parser), maps every result to a LOINC-coded analyte with consistent units, and keeps the full history on your own machine. Each biomarker is tracked against its reference range and your personal baseline, with life events such as diet changes, supplements and medication overlaid on the timeline.

> **Status: planning.** The app hasn't been built yet. The parsing engine, [vial-parser](https://github.com/GarrySinghBr/vial-parser), is under active development first. This README describes what the app will be.

## Contents

- [Why](#why)
- [Planned features](#planned-features)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Design](#design)
- [Roadmap](#roadmap)
- [Privacy](#privacy)
- [License](#license)

## Why

Lab results arrive as one PDF per visit, each in its lab's own format. Seeing how a marker such as ferritin has moved over two years means opening every PDF and copying numbers by hand, and comparing results across labs means reconciling different names and units.

Vial was started to track results while managing celiac disease, and is built for anyone who follows their own lab work over time.

## Planned features

**Import**
- Import lab report PDFs from multiple labs and regions, parsed by vial-parser
- A review step for anything the parser is unsure of, with the source highlighted on the original report
- Photo and scan import (once vial-parser supports OCR)

**Understand**
- Trend charts per marker, with reference ranges and your own baseline
- A life-events timeline (diet changes, supplements, medication, symptoms) overlaid on every chart
- Condition profiles that pin the markers that matter for a condition, starting with celiac disease
- Alerts for results drifting steadily in one direction, even while still in range
- Plain-language descriptions of each marker, clearly marked as information rather than medical advice

**Share and keep**
- A one-page summary for doctor visits: what changed, what's out of range, questions to ask
- Retest reminders
- Multiple profiles, for family members
- Encrypted backup, and export to CSV and FHIR

## Architecture

```
┌──────────────────────────────── Vial (desktop app) ───────────────────────────────┐
│                                                                                   │
│   React UI  ◀──── HTTP (localhost) ────▶  FastAPI backend  ──▶  SQLite            │
│                                               │                                   │
│                                               ▼                                   │
│                                          vial-parser  (pinned dependency)         │
└───────────────────────────────────────────────────────────────────────────────────┘
```

- **vial-parser** is a separate project with its own releases. Vial depends on a pinned version and stores both the raw printed values and the normalized ones, so improvements to normalization can be re-applied to past reports.
- **The backend** owns persistence, history, alerts and exports.
- **The UI** talks only to the local backend.
- **Packaging** bundles everything into a desktop app; nothing leaves the machine.

## Tech stack

| Layer | Choice |
|---|---|
| UI | React, TypeScript, Vite, TanStack Router and Query, Tailwind CSS, shadcn/ui |
| Charts | Recharts or visx |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | SQLite |
| Parsing | [vial-parser](https://github.com/GarrySinghBr/vial-parser) |
| Desktop packaging | Tauri, with the backend bundled alongside |

## Design

The visual identity, *Specimen*, is based on blood collection tubes, whose cap colours indicate the kind of test:

| Cap colour | Used for |
|---|---|
| Lavender | Hematology |
| Gold | Chemistry |
| Light blue | Coagulation |
| Grey | Glucose |
| Green | Electrolytes |

Panels and markers carry their tube colour throughout the app. Status colours (high, low, critical) are a separate palette, so a category is never confused with an abnormal result. The base is a warm off-white with near-black text, with a garnet brand colour used sparingly. Numbers use tabular figures so values line up in columns.

## Roadmap

1. **vial-parser foundation.** Document model, extractors, normalizer, evaluation harness. *(in progress)*
2. **vial-parser coverage.** Synthetic test data, a generic table extractor, OCR, more lab formats.
3. **App foundation.** Backend, database schema with migrations, import and review flow.
4. **Core views.** Dashboard, report view, trends, compare.
5. **Differentiators.** Life-events timeline, condition profiles, drift alerts, visit summaries.
6. **Packaging.** Desktop builds, auto-update, encrypted backup.

## Privacy

Lab results are personal health information. Vial is designed to run entirely on your own machine, with no account and no server. Anything that would send data elsewhere, such as an optional AI-assisted import, will be opt-in and clearly labelled.

## Disclaimer

Vial is a personal record-keeping tool. It is not a medical device and doesn't provide medical advice. Talk to a healthcare professional about your results.

## License

[MIT](LICENSE)
