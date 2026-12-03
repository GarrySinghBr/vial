# Vial

[![CI](https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml/badge.svg)](https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Local-first biomarker tracking. Lab report PDFs in, LOINC-normalized time series out.

Vial parses reports from any lab with [vial-parser](https://github.com/GarrySinghBr/vial-parser), stores the history on your machine, and tracks each biomarker against its reference range, your baseline and your life events.

> **Status: developer preview.** Vial runs as a desktop app on Windows and macOS, or in your browser from a Python package.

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
- Enter a report by hand, or add a result the parser missed, for labs Vial can't read yet
- Review every result beside the original report, with the source of the selected result highlighted on the page
- Correct names, values, units and ranges; corrections are re-normalized and flags recomputed
- Confirm a report to add it to your history
- Overview of every marker's latest value, reference range, history and status
- Per-marker trend charts, with results from different labs converted to one unit where possible
- A timeline of life events (diet changes, medication, supplements, illness), drawn on every trend chart as a dashed line, or a shaded span for a period
- Views that focus the overview on a set of markers: start from a condition template (celiac disease, iron status, blood sugar, cholesterol, kidney, liver, blood count, thyroid) or pick and order any markers yourself, with a short description of what each one measures
- Drift alerts: a "Worth a look" list of results out of range, or still in range but moving steadily toward a limit, close to a limit, or far from your own usual value; dismissible until the next result
- For your doctor: one summary instead of a stack of reports, with every result side by side by date, flags, direction of change, what's worth a look and your life events. Print it or save it as PDF, download everything as a zip (with the original reports if you like), open it as an email draft in your own mail app with the files attached, or copy it as text for a patient portal
- Export every result and life event as CSV, and download a complete backup of your database and PDFs

**Planned**
- Multiple profiles, retest reminders, FHIR export
- Photo and scan import, once vial-parser supports OCR

## Getting started

### Desktop app

Download the installer for your system from the [latest release](https://github.com/GarrySinghBr/vial/releases/latest):

| System | File |
|---|---|
| Windows 10 or 11 | `Vial-<version>-windows-setup.exe`: installs for your user account, no administrator needed |
| macOS on Apple silicon | `Vial-<version>-macos.dmg`: drag Vial to Applications |

The installers aren't code-signed yet, so your system warns the first time:

- **Windows:** "Windows protected your PC" → **More info** → **Run anyway**.
- **macOS:** open **System Settings → Privacy & Security** and choose **Open Anyway**, or right-click Vial and choose **Open**.

Uninstalling keeps your data. See [desktop/](desktop) for how the app is built.

### With Python

Requirements: Python 3.11 or later, and Git (used to fetch vial-parser).

```bash
python -m venv vial-env
source vial-env/bin/activate        # Windows: vial-env\Scripts\activate
pip install https://github.com/GarrySinghBr/vial/releases/download/v0.2.0/vial_server-0.2.0-py3-none-any.whl
vial
```

`vial` starts the server and opens <http://127.0.0.1:8750> in your browser. Press Ctrl+C to stop it. Your data stays in the folder shown on the **Your data** page, the same folder the desktop app uses.

### From source

Requirements: Python 3.11+, Node 20+ and Git.

```bash
git clone https://github.com/GarrySinghBr/vial.git
cd vial/backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cd ../frontend
npm install
npm run build                      # writes the UI into backend/src/vial_server/static
cd ../backend
vial
```

### Development

Run the API and the Vite dev server side by side; the dev server proxies `/api` to the backend and reloads on changes.

```bash
cd backend && vial --no-browser          # API on 127.0.0.1:8750
cd frontend && npm run dev               # UI on localhost:5173
```

| Command | Where | What |
|---|---|---|
| `pytest` | `backend/` | API tests, using synthetic reports from vial-parser |
| `ruff check . && ruff format --check .` | `backend/` | Lint and formatting |
| `npm run build` | `frontend/` | Type-check and build the UI into the Python package |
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
3. **App foundation.** Backend, database with migrations, import and review flow, overview and trends, manual entry, export and backup. *(done, 0.1.0)*
4. **Differentiators.** Life-events timeline and condition views *(done, 0.1.0)*; drift alerts and doctor summaries *(done, 0.2.0)*.
5. **Packaging.** Desktop app for Windows and macOS *(done)*; code signing, update notifications.

## Privacy

Lab results are personal health information. Vial runs entirely on your own machine, with no account and no server, and listens only on `127.0.0.1`. It also refuses requests addressed to any other host name and changes from other websites, so a page open in your browser can't read or alter your data through it. Anything that would send data elsewhere, such as an optional AI-assisted import, will be opt-in and clearly labelled.

Never commit real lab reports or the data folder to this repository.

## Disclaimer

Vial is a personal record-keeping tool. It is not a medical device and doesn't provide medical advice. Talk to a healthcare professional about your results.

## License

[MIT](LICENSE)
