"""Getting your data out: CSV exports and a complete backup."""

from __future__ import annotations

import csv
import io
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .config import Settings
from .models import Event, Observation, Report

RESULT_COLUMNS = [
    "collected_on", "status", "marker", "analyte_id", "loinc", "value", "comparator", "value_text", "unit",
    "ref_low", "ref_high", "flag", "panel", "notes", "lab", "report_id",
    "printed_name", "printed_value", "printed_unit", "printed_range", "printed_flag",
]  # fmt: skip
EVENT_COLUMNS = ["started_on", "ended_on", "title", "category", "notes"]


def _csv(columns: list[str], rows: list[list[object]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(["" if v is None else v for v in row] for row in rows)
    return out.getvalue()


def results_csv(
    session: Session,
    profile_id: int,
    *,
    report_ids: Optional[set[int]] = None,
    marker_keys: Optional[set[str]] = None,
) -> str:
    """Every result, or only those in the given reports and markers."""
    from .services import marker_key

    stmt = (
        select(Observation)
        .join(Report)
        .where(Report.profile_id == profile_id)
        .options(selectinload(Observation.report))
        .order_by(Report.collected_on, Report.id, Observation.position)
    )
    rows = []
    for o in session.scalars(stmt):
        r = o.report
        if report_ids is not None and r.id not in report_ids:
            continue
        if marker_keys is not None and marker_key(o) not in marker_keys:
            continue
        rows.append([
            r.collected_on, r.status, o.display_name, o.analyte_id, o.loinc, o.value, o.comparator, o.value_text,
            o.unit, o.ref_low, o.ref_high, o.flag, o.panel, o.notes, r.lab, r.id,
            o.raw_name, o.raw_value, o.raw_unit, o.raw_range, o.raw_flag,
        ])  # fmt: skip
    return _csv(RESULT_COLUMNS, rows)


def events_csv(session: Session, profile_id: int) -> str:
    stmt = select(Event).where(Event.profile_id == profile_id).order_by(Event.started_on, Event.id)
    rows = [[e.started_on, e.ended_on, e.title, e.category, e.notes] for e in session.scalars(stmt)]
    return _csv(EVENT_COLUMNS, rows)


def backup_zip(settings: Settings) -> bytes:
    """The database (copied consistently with SQLite's backup API, so it's
    safe while the app runs) plus every imported PDF."""
    out = io.BytesIO()
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "vial.db"
        src = sqlite3.connect(settings.database_path)
        dst = sqlite3.connect(copy)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(copy, "vial.db")
            for pdf in sorted(settings.documents_dir.glob("*")):
                z.write(pdf, f"documents/{pdf.name}")
            z.writestr(
                "README.txt",
                "Vial backup, made "
                + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                + ".\n\nTo restore, stop Vial and copy vial.db and the documents folder into "
                "Vial's data folder (shown on the Your data page).\n",
            )
    return out.getvalue()


def folder_size(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
