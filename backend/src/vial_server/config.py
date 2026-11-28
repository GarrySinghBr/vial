"""Runtime settings, read from the environment.

VIAL_DATA_DIR   where the database and imported reports live
                (default: the platform's per-user data folder)
VIAL_HOST       interface to bind (default 127.0.0.1; Vial is local-only)
VIAL_PORT       port (default 8750)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from platformdirs import user_data_dir


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    host: str = "127.0.0.1"
    port: int = 8750

    @property
    def database_path(self) -> Path:
        return self.data_dir / "vial.db"

    @property
    def documents_dir(self) -> Path:
        return self.data_dir / "documents"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path.as_posix()}"

    @classmethod
    def from_env(cls) -> Settings:
        data_dir = Path(os.environ.get("VIAL_DATA_DIR") or user_data_dir("Vial", appauthor=False))
        return cls(
            data_dir=data_dir,
            host=os.environ.get("VIAL_HOST", "127.0.0.1"),
            port=int(os.environ.get("VIAL_PORT", "8750")),
        )

    def ensure_dirs(self) -> None:
        self.documents_dir.mkdir(parents=True, exist_ok=True)
