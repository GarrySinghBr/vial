# Contributing to Vial

Thanks for helping. This guide covers how the project is put together and how to work on it.

**Never commit real lab reports, values copied from them, or a Vial data folder.** Tests and screenshots use synthetic or invented data only.

## Project layout

```
vial/
├── backend/    Python server: API, database, import, alerts, sharing (vial_server)
├── frontend/   Web UI (React, TypeScript); builds into the backend package
├── desktop/    Desktop app packaging: launcher, PyInstaller spec, installers
└── docs/       Screenshots for the README
```

Report parsing lives in a separate project, [vial-parser](https://github.com/GarrySinghBr/vial-parser), pinned as a dependency.

```
┌──────────────────────────────── Vial ─────────────────────────────────┐
│   UI (browser or desktop window) ◀── HTTP on 127.0.0.1 ──▶ FastAPI    │
│                                                              │        │
│                                       vial-parser ◀──────────┤        │
│                                                              ▼        │
│                                                     SQLite + PDFs     │
└───────────────────────────────────────────────────────────────────────┘
```

- Reports start as drafts and count towards history only once confirmed.
- Each result keeps the text exactly as printed next to the normalized values, so normalization can be re-applied as vial-parser improves.
- Imported PDFs are stored by content hash, so a report can't be imported twice.
- Database migrations (Alembic) run automatically at startup.
- The server only answers requests addressed to this computer and refuses cross-site writes (`backend/src/vial_server/security.py`).

| Layer | Stack |
|---|---|
| UI | React, TypeScript, Vite, TanStack Router and Query, Tailwind CSS, Recharts, pdf.js |
| Server | Python, FastAPI, SQLAlchemy, Alembic, SQLite |
| Desktop | pywebview (the OS's web engine), PyInstaller, Inno Setup |

## Setting up

Requires Python 3.11+, Node 20+ and Git.

```bash
git clone https://github.com/GarrySinghBr/vial.git
cd vial/backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cd ../frontend
npm install
npm run build                      # writes the UI into backend/src/vial_server/static
```

Run the API and the UI dev server side by side. The dev server reloads on changes and proxies `/api` to the backend.

```bash
cd backend && vial --no-browser    # API on 127.0.0.1:8750
cd frontend && npm run dev         # UI on localhost:5173
```

To work on vial-parser at the same time, clone it next to this repository and install it in place from `backend/`: `pip install -e "../../vial-parser[synth]"`.

For the desktop window, install the extra and run `vial-desktop`: `pip install -e ".[desktop]"`. Packaging is described in [desktop/README.md](desktop/README.md).

## Checks

CI runs these on every push; run them before opening a pull request.

| Command | Where | |
|---|---|---|
| `pytest` | `backend/` | API, alert, sharing and desktop tests, using synthetic reports |
| `ruff check . && ruff format --check .` | `backend/` | Lint and formatting |
| `npm run build` | `frontend/` | Type-check and build |
| `npm run lint` | `frontend/` | Lint |

## Configuration

| Variable | Default | |
|---|---|---|
| `VIAL_DATA_DIR` | The platform's per-user data folder | Database and imported PDFs |
| `VIAL_HOST` | `127.0.0.1` | Interface to bind. Vial is meant to be reached only from this computer. |
| `VIAL_PORT` | `8750` (desktop app: a free port) | |

## Design

Warm ivory and slate with a single clay accent, serif display type (Source Serif 4) over a sans-serif interface (Geist), and a plain serif wordmark. Fonts are bundled, so nothing is fetched from the web. A dark theme follows the system setting. Status is never shown by colour alone: low and high results pair blue and orange with ▼ / ▲ and a word.

## Pull requests

- Keep each pull request to one change, with tests.
- Add a line to `CHANGELOG.md` under **Unreleased**.
- Describe user-facing changes in plain language.

## Releasing

1. Move the **Unreleased** changelog entries under a new version heading, and bump the version in `backend/pyproject.toml` and `frontend/package.json`.
2. Build the UI and the wheel (`python -m build --wheel` in `backend/`), commit, and push.
3. Tag `vX.Y.Z`, push the tag, and create the GitHub release with the wheel attached. The Desktop workflow builds the installers and attaches them.
