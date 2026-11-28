"""Fixtures. Every test gets its own data directory, and uses synthetic lab
reports from vial-parser's generator: never real reports."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from vial_parser import synth

from vial_server.app import create_app
from vial_server.config import Settings


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


@pytest.fixture()
def client(settings: Settings) -> TestClient:
    with TestClient(create_app(settings, static_dir=None)) as c:
        yield c


@pytest.fixture()
def synthetic(tmp_path: Path):
    """synthetic(style, seed) -> (pdf bytes, expected answers)."""

    def make(style: str = "us_columns", seed: int = 1) -> tuple[bytes, dict]:
        pdf = synth.write(synth.build(style, seed), tmp_path / "synth")
        expected = json.loads(pdf.with_name(pdf.stem + ".expected.json").read_text("utf-8"))
        return pdf.read_bytes(), expected

    return make


def upload(client: TestClient, data: bytes, name: str = "report.pdf"):
    return client.post("/api/imports", files={"file": (name, data, "application/pdf")})
