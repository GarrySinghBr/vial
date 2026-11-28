"""Run Vial: `vial`, `vial-server` or `python -m vial_server`."""

from __future__ import annotations

import argparse
import threading
import webbrowser

import uvicorn

from .app import DEFAULT_STATIC, __version__, create_app
from .config import Settings


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="vial", description="Run Vial on this computer.")
    parser.add_argument("--version", action="version", version=f"Vial {__version__}")
    parser.add_argument("--no-browser", action="store_true", help="don't open Vial in your browser")
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    url = f"http://{'127.0.0.1' if settings.host in ('0.0.0.0', '::') else settings.host}:{settings.port}"
    print(f"Vial {__version__}")
    print(f"Data folder: {settings.data_dir}")
    if not (DEFAULT_STATIC / "index.html").exists():
        print("The UI isn't built: run `npm run build` in frontend/ (the API still works).")
    print(f"Open {url} (press Ctrl+C to stop)")

    app = create_app(settings)
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    uvicorn.run(app, host=settings.host, port=settings.port, log_level="warning")


if __name__ == "__main__":
    main()
