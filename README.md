# Vial

[![CI](https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml/badge.svg)](https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Local-first biomarker tracking. Lab report PDFs in, LOINC-normalized time series out.

Vial parses reports from any lab with [vial-parser](https://github.com/GarrySinghBr/vial-parser), stores the history on your machine, and tracks each biomarker against its reference range, your baseline and your life events.

> **Status: early development.** Importing, reviewing and charting reports works end to end in the browser. Desktop packaging and most of the planned features below are still to come.

## Contents

- [Why](#why)
- [Features](#features)
- [Getting started](#getting-started)
- [Architecture](#architecture)
- [Design](#design)
- [Roadmap](#roadmap)
- [Privacy](#privacy)
- [License](#license)

## Why

Lab results arrive as one PDF per visit, each in its lab's own format. Seeing how a marker such as ferritin has moved over two years means opening every PDF and copying numbers by hand, and comparing results across labs means reconciling different names and units.

Vial was started to track results while managing celiac disease, and is built for anyone who follows their own lab work over time.

## Features

**Available now**
- Import a lab report PDF; it is parsed locally and saved as a draft
- Review every result beside the original report, with the source of the selected result highlighted on the page
- Correct names, values, units and ranges; corrections are re-normalized and flags recomputed
- Confirm a report to add it to your history
- Overview of every marker's latest value, reference range, history and status
- Per-marker trend charts, with results from different labs converted to one unit where possible
- A timeline of life events (diet changes, medication, supplements, illness), drawn on every trend chart as a dashed line, or a shaded span for a period
- Views that focus the overview on a set of markers: start from a condition template (celiac disease, iron status, blood sugar, cholesterol, kidney, liver, blood count, thyroid) or pick and order any markers yourself, with a short description of what each one measures

**Planned**
- Alerts for results drifting steadily in one direction, even while still in range
- A one-page summary for doctor visits
- Multiple profiles, retest reminders, encrypted backup, CSV and FHIR export
- Photo and scan import, once vial-parser supports OCR
- A desktop app

## Getting started

Requirements: Python 3.11+ and Node 20+.

```bash
git clone https://github.com/GarrySinghBr/vial.git
cd vial

# Backend
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Frontend
cd ../frontend
npm install
npm run build
```

Then start the server, which also serves the built frontend:

```bash
cd backend
python -m vial_server
```

and open <http://127.0.0.1:8750>.

### Development

Run the API and the Vite dev server side by side; the dev server proxies `/api` to the backend and reloads on changes.

```bash
cd backend && python -m vial_server      # API on 127.0.0.1:8750
cd frontend && npm run dev               # UI on localhost:5173
```

| Command | Where | What |
|---|---|---|
| `pytest` | `backend/` | API tests, using synthetic reports from vial-parser |
| `ruff check . && ruff format --check .` | `backend/` | Lint and formatting |
| `npm run build` | `frontend/` | Type-check and production build |
| `npm run lint` | `frontend/` | Lint |

To work on vial-parser at the same time, clone it next to this repository and install it in place: `pip install -e "../../vial-parser[synth]"` from `backend/`.

### Configuration

| Variable | Default | |
|---|---|---|
| `VIAL_DATA_DIR` | your platform's per-user data folder | Where the database and imported PDFs are kept |
| `VIAL_HOST` | `127.0.0.1` | Interface to bind. Vial is meant to be reached only from this computer. |
| `VIAL_PORT` | `8750` | |

## Architecture

```
┌──────────────────────────────── Vial ─────────────────────────────────┐
│                                                                       │
│   React UI  ◀── HTTP (localhost) ──▶  FastAPI backend  ──▶  SQLite    │
│                                            │                          │
│                                            ▼                          │
│                                  vial-parser (pinned)                 │
└───────────────────────────────────────────────────────────────────────┘
```

| Part | Path | Responsibility |
|---|---|---|
| Backend | [`backend/`](backend) | Import, review and history API; storage; migrations run automatically at startup |
| Frontend | [`frontend/`](frontend) | The web UI |
| Parser | [vial-parser](https://github.com/GarrySinghBr/vial-parser) | Reading reports into standard results; a pinned dependency with its own releases |

- **Reports** start as drafts and only count towards history once confirmed.
- **Results** keep the raw printed text next to the normalized values, so normalization can be re-applied to old reports as vial-parser improves.
- **Imported PDFs** are stored by content hash in the data folder, so the same report can't be imported twice.

| Layer | Choice |
|---|---|
| UI | React, TypeScript, Vite, TanStack Router and Query, Tailwind CSS |
| Charts | Recharts, plus small custom SVG for range bars and sparklines |
| PDF viewing | pdf.js |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | SQLite |
| Desktop packaging | Tauri, planned |

## Design

Warm ivory and slate with a single clay accent, serif display type (Source Serif 4) over a sans-serif interface (Geist), and a plain serif wordmark. Fonts are bundled, so nothing is fetched from the web. A dark theme follows the system setting.

Status is never shown by colour alone: low and high results use blue and orange together with ▼ / ▲ and a word.

## Roadmap

1. **vial-parser foundation.** Document model, extractors, normalizer, evaluation harness. *(done)*
2. **vial-parser coverage.** Synthetic test data and a generic table extractor *(done)*; OCR and more lab formats.
3. **App foundation.** Backend, database with migrations, import and review flow, overview and trends. *(done)*
4. **Differentiators.** Life-events timeline and condition views *(done)*; drift alerts, visit summaries.
5. **Packaging.** Desktop builds, auto-update, encrypted backup.

## Privacy

Lab results are personal health information. Vial runs entirely on your own machine, with no account and no server, and listens only on `127.0.0.1` by default. Anything that would send data elsewhere, such as an optional AI-assisted import, will be opt-in and clearly labelled.

Never commit real lab reports or the data folder to this repository.

## Disclaimer

Vial is a personal record-keeping tool. It is not a medical device and doesn't provide medical advice. Talk to a healthcare professional about your results.

## License

[MIT](LICENSE)
