from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker

from . import security
from .api import router
from .config import Settings
from .db import make_engine, migrate

# The built UI: inside the package for installed releases (the frontend build
# writes it there), or frontend/dist in an older checkout.
PACKAGED_STATIC = Path(__file__).resolve().parent / "static"
DEFAULT_STATIC = (
    PACKAGED_STATIC
    if (PACKAGED_STATIC / "index.html").exists()
    else (Path(__file__).resolve().parents[3] / "frontend" / "dist")
)

try:
    __version__ = version("vial-server")
except PackageNotFoundError:  # running from a source tree without install
    __version__ = "0.0.0"


def create_app(settings: Optional[Settings] = None, static_dir: Optional[Path] = DEFAULT_STATIC) -> FastAPI:
    settings = settings or Settings.from_env()
    settings.ensure_dirs()
    engine = make_engine(settings.database_url)
    migrate(engine)

    app = FastAPI(title="Vial", version=__version__, docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    security.install(app, frozenset({settings.host}))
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
