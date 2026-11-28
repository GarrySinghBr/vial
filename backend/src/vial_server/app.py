from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker

from .api import router
from .config import Settings
from .db import make_engine, migrate

# The built frontend, when present (frontend/dist, copied here for packaged builds).
DEFAULT_STATIC = Path(__file__).resolve().parents[3] / "frontend" / "dist"


def create_app(settings: Optional[Settings] = None, static_dir: Optional[Path] = DEFAULT_STATIC) -> FastAPI:
    settings = settings or Settings.from_env()
    settings.ensure_dirs()
    engine = make_engine(settings.database_url)
    migrate(engine)

    app = FastAPI(title="Vial", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    app.include_router(router)

    if static_dir and (static_dir / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")
        index = static_dir / "index.html"

        # Client-side routes (/reports/3, /markers/ferritin) all serve the app shell.
        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            candidate = (static_dir / path).resolve()
            if path and static_dir.resolve() in candidate.parents and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(index)

    return app
