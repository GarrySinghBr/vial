"""Vial as a desktop app: the same server and UI, in a native window.

The server runs in a background thread on a free port on 127.0.0.1, and the
window shows it with the operating system's own web engine (Edge WebView2 on
Windows, WebKit on macOS). Closing the window stops the server. Data lives in
the same folder as the `vial` command uses, so the two can be used
interchangeably.

Only one copy runs against a data folder at a time; a second launch says so
and exits.
"""

from __future__ import annotations

import dataclasses
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import IO, Optional

from .config import Settings

WINDOW_SIZE = (1280, 860)
MIN_SIZE = (900, 600)
BACKGROUND = "#FAF9F5"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class InstanceLock:
    """An exclusive lock on a file in the data folder, held while Vial runs.
    The operating system releases it if the process dies, so a crash never
    leaves Vial unable to start."""

    def __init__(self, path: Path):
        self.path = path
        self._file: Optional[IO[bytes]] = None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        f = open(self.path, "a+b")  # noqa: SIM115 - held open for the life of the app
        try:
            if sys.platform == "win32":
                import msvcrt

                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            return False
        self._file = f
        return True

    def release(self) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None


def notify(title: str, message: str) -> None:
    """A native message box, for errors before the window exists."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, title, 0x40)  # MB_ICONINFORMATION
    elif sys.platform == "darwin":
        script = f'display dialog "{message}" with title "{title}" buttons {{"OK"}} default button "OK"'
        subprocess.run(["osascript", "-e", script], check=False)
    else:
        print(f"{title}: {message}", file=sys.stderr)


def _route_output(settings: Settings) -> None:
    """A windowed app has no console: send output to a log file instead."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    log_dir = settings.data_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log = open(log_dir / "vial-desktop.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log


def main() -> None:
    import uvicorn
    import webview

    from .app import __version__, create_app

    settings = Settings.from_env()
    settings.ensure_dirs()
    _route_output(settings)

    lock = InstanceLock(settings.data_dir / "desktop.lock")
    if not lock.acquire():
        notify("Vial", "Vial is already open.")
        return

    port = int(os.environ.get("VIAL_PORT") or free_port())
    settings = dataclasses.replace(settings, host="127.0.0.1", port=port)
    print(f"Vial {__version__} desktop, data folder {settings.data_dir}, port {port}")

    try:
        app = create_app(settings)
    except Exception as e:  # a database that can't be opened or upgraded
        notify("Vial couldn't start", f"{type(e).__name__}: {e}")
        lock.release()
        return

    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, log_level="warning")
    )
    thread = threading.Thread(target=server.run, name="vial-server", daemon=True)
    thread.start()
    deadline = time.monotonic() + 20
    while not server.started and thread.is_alive() and time.monotonic() < deadline:
        time.sleep(0.05)
    if not server.started:
        notify("Vial couldn't start", "The local server didn't start. See the log in Vial's data folder.")
        lock.release()
        return

    webview.settings["ALLOW_DOWNLOADS"] = True  # exports, backups, email drafts
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    webview.create_window(
        "Vial",
        f"http://127.0.0.1:{port}/",
        width=WINDOW_SIZE[0],
        height=WINDOW_SIZE[1],
        min_size=MIN_SIZE,
        background_color=BACKGROUND,
        text_select=True,
    )
    try:
        webview.start()
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        lock.release()


if __name__ == "__main__":
    main()
