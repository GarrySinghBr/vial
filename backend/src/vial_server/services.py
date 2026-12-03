"""Import, correction and history logic, kept out of the HTTP layer."""

from __future__ import annotations

import hashlib
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Optional

import vial_parser
from sqlalchemy import select
from sqlalchemy.orm import Session
from vial_parser.extractors.base import RawObservation
from vial_parser.normalize import analytes as catalog
from vial_parser.normalize import normalize_observation, units
from vial_parser.schema import Observation as ParsedObservation

from .config import Settings
from .models import Document, Observation, Profile, Report
from .schemas import AlertOut, MarkerDetail, MarkerPoint, MarkerSummary


class DuplicateDocument(Exception):
    def __init__(self, report_id: Optional[int]):
        self.report_id = report_id


class UnreadableDocument(Exception):
    pass


def default_profile(session: Session) -> Profile:
    profile = session.scalars(select(Profile).order_by(Profile.id)).first()
    if profile is None:
        profile = Profile(name="Me")
        session.add(profile)
        session.commit()
    return profile


def _date(value: Optional[str]) -> Optional[date]:
    return date.fromisoformat(value) if value else None


def _apply(obs: Observation, parsed: ParsedObservation) -> None:
    obs.analyte_id = parsed.analyte_id
    obs.loinc = parsed.loinc
    obs.display_name = parsed.display_name
    obs.value = parsed.value
    obs.value_text = parsed.value_text
    obs.comparator = parsed.comparator
    obs.unit = parsed.unit
    obs.ref_low = parsed.ref_low
    obs.ref_high = parsed.ref_high
    obs.ref_text = parsed.ref_text
    obs.flag = parsed.flag
    obs.confidence = parsed.confidence
    obs.issues = [i.model_dump() for i in parsed.issues]


def import_pdf(session: Session, settings: Settings, profile: Profile, filename: str, data: bytes) -> Report:
    """Store the file, parse it and create a draft report for review."""
    sha = hashlib.sha256(data).hexdigest()
    existing = session.scalars(select(Document).where(Document.sha256 == sha)).first()
    if existing is not None:
        report = session.scalars(select(Report).where(Report.document_id == existing.id)).first()
        raise DuplicateDocument(report.id if report else None)

    settings.ensure_dirs()
    relative = Path("documents") / f"{sha}.pdf"
    target = settings.data_dir / relative
    target.write_bytes(data)
    try:
        parsed = vial_parser.parse(target)
    except (vial_parser.NoResultsError, ValueError) as e:
        target.unlink(missing_ok=True)
        raise UnreadableDocument(str(e)) from e
    except Exception as e:  # a malformed PDF can fail anywhere inside the PDF library
        target.unlink(missing_ok=True)
        raise UnreadableDocument(f"couldn't read this PDF ({type(e).__name__})") from e

    document = Document(
        sha256=sha,
        filename=filename,
        stored_path=relative.as_posix(),
        size=len(data),
        content_type="application/pdf",
    )
    report = Report(
        profile=profile,
        document=document,
        status="draft",
        collected_on=_date(parsed.meta.collected_on),
        requested_on=_date(parsed.meta.requested_on),
        reported_on=_date(parsed.meta.reported_on),
        lab=parsed.meta.lab,
        ordering_physician=parsed.meta.ordering_physician,
        locale=parsed.meta.locale,
        extractor=parsed.parser.extractor,
        extractor_score=parsed.parser.extractor_score,
        parser_version=parsed.parser.version,
        schema_version=parsed.schema_version,
    )
    for i, p in enumerate(parsed.observations):
        obs = Observation(
            position=i,
            panel=p.panel,
            group_name=p.group,
            notes=p.notes,
            raw_name=p.raw.name,
            raw_value=p.raw.value,
            raw_unit=p.raw.unit,
            raw_range=p.raw.reference_range,
            raw_flag=p.raw.flag,
            page=p.provenance.page if p.provenance else None,
            bbox=p.provenance.bbox.model_dump() if p.provenance and p.provenance.bbox else None,
        )
        _apply(obs, p)
        report.observations.append(obs)
    session.add(report)
    session.commit()
    return report


def correct_observation(
    obs: Observation,
    *,
    name: Optional[str] = None,
    value_text: Optional[str] = None,
    unit: Optional[str] = None,
    ref_text: Optional[str] = None,
    flag: Optional[str] = None,
) -> None:
    """Apply a person's correction and re-run normalization on the result,
    so the analyte, number, unit and range stay consistent with the text.

    The lab's printed flag describes the printed value. If the value or range
    changes and no flag is given, the flag is recomputed from the range."""
    recompute_flag = flag is None and (value_text is not None or ref_text is not None)
    raw = RawObservation(
        name=name if name is not None else obs.display_name,
        raw_name=obs.raw_name,
        value=value_text if value_text is not None else obs.value_text,
        unit=(unit or None) if unit is not None else obs.unit,
        reference_range=(ref_text or None) if ref_text is not None else obs.ref_text,
        flag=None if recompute_flag else (flag or None) if flag is not None else obs.flag,
    )
    parsed = normalize_observation(raw, obs.report.locale)
    if recompute_flag and parsed.value is not None:
        if parsed.ref_high is not None and parsed.value > parsed.ref_high:
            parsed.flag = "H"
        elif parsed.ref_low is not None and parsed.value < parsed.ref_low:
            parsed.flag = "L"
    _apply(obs, parsed)
    obs.edited = True
    obs.confidence = 1.0


def counts(report: Report) -> dict[str, int]:
    return {
        "observation_count": len(report.observations),
        "needs_review_count": sum(1 for o in report.observations if o.needs_review),
        "out_of_range_count": sum(1 for o in report.observations if o.flag),
    }


# --- Markers (history across confirmed reports) ------------------------------


def marker_key(obs: Observation) -> str:
    return obs.analyte_id or f"name:{catalog.match_key(obs.display_name).lower()}"


def _confirmed_observations(session: Session, profile_id: int) -> list[Observation]:
    stmt = (
        select(Observation)
        .join(Report)
        .where(
            Report.profile_id == profile_id, Report.status == "confirmed", Report.collected_on.is_not(None)
        )
        .order_by(Report.collected_on, Report.id, Observation.position)
    )
    return list(session.scalars(stmt))


def _display_unit(obs_list: list[Observation]) -> Optional[str]:
    """The catalog's unit for a recognized analyte, else the latest unit used."""
    analyte = catalog.catalog().get(obs_list[-1].analyte_id or "")
    if analyte and analyte.unit and any(o.unit == analyte.unit for o in obs_list):
        return analyte.unit
    return obs_list[-1].unit


def _point(obs: Observation, unit: Optional[str]) -> Optional[MarkerPoint]:
    """The observation in `unit`, or None if it can't be converted."""
    value, low, high, converted = obs.value, obs.ref_low, obs.ref_high, False
    if unit and obs.unit and obs.unit != unit:
        if not obs.analyte_id:
            return None
        try:
            conv = [
                None if v is None else units.convert(obs.analyte_id, v, obs.unit, unit)
                for v in (value, low, high)
            ]
        except units.ConversionError:
            return None
        value, low, high = conv
        converted = True
    return MarkerPoint(
        report_id=obs.report_id,
        observation_id=obs.id,
        collected_on=obs.report.collected_on,
        value=None if value is None else round(value, 4),
        value_text=obs.value_text,
        comparator=obs.comparator,
        unit=unit if converted else obs.unit,
        ref_low=low,
        ref_high=high,
        flag=obs.flag,
        converted=converted,
    )


def _group(session: Session, profile_id: int) -> dict[str, list[Observation]]:
    groups: dict[str, list[Observation]] = defaultdict(list)
    for obs in _confirmed_observations(session, profile_id):
        groups[marker_key(obs)].append(obs)
    return groups


def markers(session: Session, profile_id: int) -> list[MarkerSummary]:
    out = []
    for key, obs_list in _group(session, profile_id).items():
        unit = _display_unit(obs_list)
        points = [p for p in (_point(o, unit) for o in obs_list) if p]
        if not points:
            continue
        latest_obs = obs_list[-1]
        out.append(
            MarkerSummary(
                key=key,
                analyte_id=latest_obs.analyte_id,
                name=latest_obs.display_name,
                panel=latest_obs.panel,
                unit=unit,
                latest=points[-1],
                count=len(points),
                history=[p.value for p in points],
            )
        )
    out.sort(key=lambda m: (m.panel or "", m.name.lower()))
    return out


def marker_detail(session: Session, profile_id: int, key: str) -> Optional[MarkerDetail]:
    obs_list = _group(session, profile_id).get(key)
    if not obs_list:
        return None
    unit = _display_unit(obs_list)
    points = [_point(o, unit) for o in obs_list]
    latest = obs_list[-1]
    return MarkerDetail(
        key=key,
        analyte_id=latest.analyte_id,
        loinc=latest.loinc,
        name=latest.display_name,
        unit=unit,
        points=[p for p in points if p],
        unconvertible=sum(1 for p in points if p is None),
    )


# --- Manual entry ------------------------------------------------------------------


def create_manual_report(
    session: Session, profile: Profile, collected_on: date, lab: Optional[str]
) -> Report:
    """A draft report with no document, for results typed in by hand."""
    report = Report(profile=profile, status="draft", collected_on=collected_on, lab=lab or None)
    session.add(report)
    session.commit()
    return report


def add_observation(
    report: Report,
    *,
    name: str,
    value_text: str,
    unit: Optional[str] = None,
    ref_text: Optional[str] = None,
    flag: Optional[str] = None,
) -> Observation:
    """A result typed in by a person: stored as printed, then normalized the
    same way a parsed result is, with the flag computed from the range when
    none is given."""
    obs = Observation(
        position=max((o.position for o in report.observations), default=-1) + 1,
        display_name=name,
        value_text=value_text,
        raw_name=name,
        raw_value=value_text,
        raw_unit=unit or None,
        raw_range=ref_text or None,
        raw_flag=flag or None,
        issues=[],
    )
    report.observations.append(obs)
    correct_observation(
        obs, name=name, value_text=value_text, unit=unit or "", ref_text=ref_text or "", flag=flag
    )
    return obs


# --- Drift alerts -----------------------------------------------------------------


def marker_histories(
    session: Session, profile_id: int
) -> dict[str, tuple[list[Observation], list[MarkerPoint]]]:
    """Each marker's confirmed observations and their points in one display unit."""
    out = {}
    for key, obs_list in _group(session, profile_id).items():
        unit = _display_unit(obs_list)
        points = [p for p in (_point(o, unit) for o in obs_list) if p]
        if points:
            out[key] = (obs_list, points)
    return out


def alerts(session: Session, profile_id: int, include_dismissed: bool = False) -> list[AlertOut]:
    from . import alerts as rules
    from .models import AlertDismissal

    dismissed = set()
    if not include_dismissed:
        dismissed = {
            (d.marker_key, d.kind, d.observation_id)
            for d in session.scalars(select(AlertDismissal).where(AlertDismissal.profile_id == profile_id))
        }
    out = []
    for key, (obs_list, points) in marker_histories(session, profile_id).items():
        alert = rules.detect(points)
        if alert is None or (key, alert.kind, alert.latest_observation_id) in dismissed:
            continue
        latest = obs_list[-1]
        out.append(
            AlertOut(
                key=key,
                name=latest.display_name,
                panel=latest.panel,
                kind=alert.kind,
                severity=alert.severity,
                direction=alert.direction,
                message=alert.message,
                since=alert.since,
                latest_on=alert.latest_on,
                latest_observation_id=alert.latest_observation_id,
            )
        )
    # Out of range first, then drift; newest first within each.
    out.sort(key=lambda a: (a.severity != "attention", -a.latest_on.toordinal(), a.name.lower()))
    return out
