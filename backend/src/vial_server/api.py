"""HTTP routes, all under /api."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from vial_parser.normalize import analytes as catalog

from . import exports, services, share, summary, templates
from .config import Settings
from .db import get_session
from .models import AlertDismissal, Document, Event, Observation, Profile, Report, View
from .schemas import (
    AboutOut,
    AlertDismiss,
    AlertOut,
    AnalyteOut,
    EventIn,
    EventOut,
    EventUpdate,
    MarkerDetail,
    MarkerSummary,
    ObservationCreate,
    ObservationOut,
    ObservationUpdate,
    ProfileIn,
    ProfileOut,
    ProfileUpdate,
    ReportCreate,
    ReportDetail,
    ReportSummary,
    ReportUpdate,
    TemplateOut,
    ViewIn,
    ViewOut,
    ViewUpdate,
    issues_of,
)

MAX_UPLOAD_BYTES = 25 * 1024 * 1024

router = APIRouter(prefix="/api")


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def _profile(session: Session, profile_id: Optional[int]) -> Profile:
    if profile_id is None:
        return services.default_profile(session)
    profile = session.get(Profile, profile_id)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "profile not found")
    return profile


def _report(session: Session, report_id: int) -> Report:
    report = session.get(
        Report, report_id, options=[selectinload(Report.observations), selectinload(Report.document)]
    )
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report not found")
    return report


def _observation_out(obs: Observation) -> ObservationOut:
    data = {c: getattr(obs, c) for c in ObservationOut.model_fields if c not in ("issues", "needs_review")}
    return ObservationOut(**data, issues=issues_of(obs.issues), needs_review=obs.needs_review)


def _summary(report: Report) -> ReportSummary:
    return ReportSummary(
        id=report.id,
        profile_id=report.profile_id,
        status=report.status,
        collected_on=report.collected_on,
        reported_on=report.reported_on,
        lab=report.lab,
        document_id=report.document_id,
        filename=report.document.filename if report.document else None,
        created_at=report.created_at,
        **services.counts(report),
    )


def _detail(report: Report) -> ReportDetail:
    return ReportDetail(
        **_summary(report).model_dump(),
        requested_on=report.requested_on,
        ordering_physician=report.ordering_physician,
        locale=report.locale,
        extractor=report.extractor,
        extractor_score=report.extractor_score,
        parser_version=report.parser_version,
        confirmed_at=report.confirmed_at,
        observations=[_observation_out(o) for o in report.observations],
    )


@router.get("/health")
def health() -> dict[str, str]:
    from importlib.metadata import version

    return {"status": "ok", "parser_version": version("vial-parser")}


# --- Profiles ----------------------------------------------------------------


@router.get("/profiles", response_model=list[ProfileOut])
def list_profiles(session: Session = Depends(get_session)):
    services.default_profile(session)
    return session.scalars(select(Profile).order_by(Profile.id)).all()


@router.patch("/profiles/{profile_id}", response_model=ProfileOut)
def update_profile(profile_id: int, body: ProfileUpdate, session: Session = Depends(get_session)):
    """Name, sex and birth year, as printed on summaries for a doctor."""
    profile = _profile(session, profile_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        if field == "name" and value is None:
            continue
        setattr(profile, field, value)
    session.commit()
    return profile


@router.post("/profiles", response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
def create_profile(body: ProfileIn, session: Session = Depends(get_session)):
    profile = Profile(**body.model_dump())
    session.add(profile)
    session.commit()
    return profile


# --- Imports -----------------------------------------------------------------


@router.post("/imports", response_model=ReportDetail, status_code=status.HTTP_201_CREATED)
async def import_report(
    file: UploadFile = File(...),
    profile_id: Optional[int] = None,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
):
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "file is larger than 25 MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "only PDF lab reports are supported")
    profile = _profile(session, profile_id)
    try:
        report = services.import_pdf(session, settings, profile, file.filename or "report.pdf", data)
    except services.DuplicateDocument as e:
        return JSONResponse(
            {"detail": "this report has already been imported", "report_id": e.report_id},
            status_code=status.HTTP_409_CONFLICT,
        )
    except services.UnreadableDocument as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from e
    return _detail(_report(session, report.id))


# --- Reports -----------------------------------------------------------------


@router.get("/reports", response_model=list[ReportSummary])
def list_reports(profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    profile = _profile(session, profile_id)
    stmt = (
        select(Report)
        .where(Report.profile_id == profile.id)
        .options(selectinload(Report.observations), selectinload(Report.document))
        .order_by(Report.collected_on.desc().nulls_first(), Report.id.desc())
    )
    return [_summary(r) for r in session.scalars(stmt)]


@router.get("/reports/{report_id}", response_model=ReportDetail)
def get_report(report_id: int, session: Session = Depends(get_session)):
    return _detail(_report(session, report_id))


@router.patch("/reports/{report_id}", response_model=ReportDetail)
def update_report(report_id: int, body: ReportUpdate, session: Session = Depends(get_session)):
    report = _report(session, report_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(report, field, value)
    session.commit()
    return _detail(_report(session, report_id))


@router.post("/reports/{report_id}/confirm", response_model=ReportDetail)
def confirm_report(report_id: int, session: Session = Depends(get_session)):
    report = _report(session, report_id)
    if report.collected_on is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "set the collection date before confirming"
        )
    if not report.observations:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "a report needs at least one result")
    report.status = "confirmed"
    report.confirmed_at = datetime.now(timezone.utc)
    session.commit()
    return _detail(_report(session, report_id))


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: int, session: Session = Depends(get_session), settings: Settings = Depends(get_settings)
):
    report = _report(session, report_id)
    document = report.document
    session.delete(report)
    if document is not None:
        (settings.data_dir / document.stored_path).unlink(missing_ok=True)
        session.delete(document)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/documents/{document_id}/file")
def document_file(
    document_id: int, session: Session = Depends(get_session), settings: Settings = Depends(get_settings)
):
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "document not found")
    path = (settings.data_dir / document.stored_path).resolve()
    if settings.data_dir.resolve() not in path.parents or not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "document file is missing")
    return FileResponse(path, media_type=document.content_type, filename=document.filename)


# --- Observations ------------------------------------------------------------


@router.patch("/observations/{observation_id}", response_model=ObservationOut)
def update_observation(observation_id: int, body: ObservationUpdate, session: Session = Depends(get_session)):
    obs = session.get(Observation, observation_id)
    if obs is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "result not found")
    services.correct_observation(obs, **body.model_dump(exclude_unset=True))
    session.commit()
    return _observation_out(obs)


@router.post("/observations/{observation_id}/accept", response_model=ObservationOut)
def accept_observation(observation_id: int, session: Session = Depends(get_session)):
    """Mark a flagged result as checked by a person, as printed."""
    obs = session.get(Observation, observation_id)
    if obs is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "result not found")
    obs.edited = True
    session.commit()
    return _observation_out(obs)


@router.delete("/observations/{observation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_observation(observation_id: int, session: Session = Depends(get_session)):
    obs = session.get(Observation, observation_id)
    if obs is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "result not found")
    session.delete(obs)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Markers -----------------------------------------------------------------


@router.get("/markers", response_model=list[MarkerSummary])
def list_markers(profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    return services.markers(session, _profile(session, profile_id).id)


@router.get("/markers/{key}", response_model=MarkerDetail)
def get_marker(key: str, profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    detail = services.marker_detail(session, _profile(session, profile_id).id, key)
    if detail is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no confirmed results for this marker")
    return detail


# --- Analyte catalog and view templates ----------------------------------------


@router.get("/analytes", response_model=list[AnalyteOut])
def list_analytes():
    """Every analyte Vial recognizes, for choosing markers in a view."""
    return sorted(
        (
            AnalyteOut(id=a.id, name=a.name, unit=a.unit, note=templates.NOTES.get(a.id))
            for a in catalog.catalog().values()
        ),
        key=lambda a: a.name.lower(),
    )


@router.get("/view-templates", response_model=list[TemplateOut])
def list_view_templates():
    return [
        TemplateOut(id=t.id, name=t.name, description=t.description, markers=list(t.markers))
        for t in templates.TEMPLATES
    ]


# --- Views ---------------------------------------------------------------------


def _clean_markers(keys: list[str]) -> list[str]:
    """Marker keys in order, without blanks or repeats."""
    seen: list[str] = []
    for key in keys:
        key = key.strip()
        if key and len(key) <= 300 and key not in seen:
            seen.append(key)
    return seen


def _view(session: Session, view_id: int) -> View:
    view = session.get(View, view_id)
    if view is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "view not found")
    return view


@router.get("/views", response_model=list[ViewOut])
def list_views(profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    profile = _profile(session, profile_id)
    return session.scalars(
        select(View).where(View.profile_id == profile.id).order_by(View.position, View.id)
    ).all()


@router.post("/views", response_model=ViewOut, status_code=status.HTTP_201_CREATED)
def create_view(body: ViewIn, profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    profile = _profile(session, profile_id)
    template = None
    if body.template is not None:
        template = templates.BY_ID.get(body.template)
        if template is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"unknown template {body.template!r}")
    name = body.name or (template.name if template else None)
    if not name:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "a custom view needs a name")
    markers = _clean_markers(
        body.markers if body.markers is not None else list(template.markers if template else [])
    )
    if not markers:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "choose at least one marker")
    position = len(session.scalars(select(View.id).where(View.profile_id == profile.id)).all())
    view = View(
        profile_id=profile.id,
        name=name,
        template=template.id if template else None,
        markers=markers,
        position=position,
    )
    session.add(view)
    session.commit()
    return view


@router.get("/views/{view_id}", response_model=ViewOut)
def get_view(view_id: int, session: Session = Depends(get_session)):
    return _view(session, view_id)


@router.patch("/views/{view_id}", response_model=ViewOut)
def update_view(view_id: int, body: ViewUpdate, session: Session = Depends(get_session)):
    view = _view(session, view_id)
    if body.name is not None:
        view.name = body.name
    if body.markers is not None:
        markers = _clean_markers(body.markers)
        if not markers:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "choose at least one marker")
        view.markers = markers
    session.commit()
    return view


@router.delete("/views/{view_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_view(view_id: int, session: Session = Depends(get_session)):
    session.delete(_view(session, view_id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Life events -----------------------------------------------------------------


def _event(session: Session, event_id: int) -> Event:
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "event not found")
    return event


@router.get("/events", response_model=list[EventOut])
def list_events(profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    profile = _profile(session, profile_id)
    stmt = (
        select(Event).where(Event.profile_id == profile.id).order_by(Event.started_on.desc(), Event.id.desc())
    )
    return session.scalars(stmt).all()


@router.post("/events", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(body: EventIn, profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    event = Event(profile_id=_profile(session, profile_id).id, **body.model_dump())
    session.add(event)
    session.commit()
    return event


@router.patch("/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, body: EventUpdate, session: Session = Depends(get_session)):
    event = _event(session, event_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        if field in ("started_on", "title", "category") and value is None:
            continue  # required fields can be changed, not cleared
        setattr(event, field, value)
    if event.ended_on is not None and event.ended_on < event.started_on:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "an event can't end before it starts")
    session.commit()
    return event


@router.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: int, session: Session = Depends(get_session)):
    session.delete(_event(session, event_id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Manual entry ------------------------------------------------------------------


@router.post("/reports", response_model=ReportDetail, status_code=status.HTTP_201_CREATED)
def create_report(
    body: ReportCreate, profile_id: Optional[int] = None, session: Session = Depends(get_session)
):
    """Start a report by hand, for a lab format Vial can't read."""
    report = services.create_manual_report(
        session, _profile(session, profile_id), body.collected_on, body.lab
    )
    return _detail(_report(session, report.id))


@router.post(
    "/reports/{report_id}/observations", response_model=ObservationOut, status_code=status.HTTP_201_CREATED
)
def add_observation(report_id: int, body: ObservationCreate, session: Session = Depends(get_session)):
    """Add a result the parser missed, or one typed in for a manual report."""
    report = _report(session, report_id)
    obs = services.add_observation(report, **body.model_dump())
    session.commit()
    return _observation_out(obs)


# --- Your data -----------------------------------------------------------------------


@router.get("/about", response_model=AboutOut)
def about(session: Session = Depends(get_session), settings: Settings = Depends(get_settings)):
    from importlib.metadata import version

    return AboutOut(
        version=version("vial-server"),
        parser_version=version("vial-parser"),
        data_dir=str(settings.data_dir),
        data_size=exports.folder_size(settings.data_dir),
        reports=len(session.scalars(select(Report.id)).all()),
        documents=len(session.scalars(select(Document.id)).all()),
    )


def _download(content: str | bytes, filename: str, media_type: str) -> Response:
    return Response(
        content, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/export/results.csv", response_class=PlainTextResponse)
def export_results(profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    csv_text = exports.results_csv(session, _profile(session, profile_id).id)
    return _download(csv_text, "vial-results.csv", "text/csv; charset=utf-8")


@router.get("/export/events.csv", response_class=PlainTextResponse)
def export_events(profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    csv_text = exports.events_csv(session, _profile(session, profile_id).id)
    return _download(csv_text, "vial-events.csv", "text/csv; charset=utf-8")


@router.get("/export/backup.zip")
def export_backup(settings: Settings = Depends(get_settings)):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return _download(exports.backup_zip(settings), f"vial-backup-{stamp}.zip", "application/zip")


# --- Drift alerts ----------------------------------------------------------------------


@router.get("/alerts", response_model=list[AlertOut])
def list_alerts(profile_id: Optional[int] = None, session: Session = Depends(get_session)):
    """Results worth a look: out of range, or drifting while still in range."""
    return services.alerts(session, _profile(session, profile_id).id)


@router.post("/alerts/dismiss", status_code=status.HTTP_204_NO_CONTENT)
def dismiss_alert(
    body: AlertDismiss, profile_id: Optional[int] = None, session: Session = Depends(get_session)
):
    """Hide an alert until a newer result for that marker arrives."""
    profile = _profile(session, profile_id)
    session.add(
        AlertDismissal(
            profile_id=profile.id,
            marker_key=body.key,
            kind=body.kind,
            observation_id=body.latest_observation_id,
        )
    )
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Sharing with a doctor -----------------------------------------------------------


def share_options(
    start: Optional[date] = None,
    end: Optional[date] = None,
    view: Optional[int] = None,
    events: bool = True,
    pdfs: bool = True,
) -> summary.Options:
    if start and end and end < start:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "the period ends before it starts")
    return summary.Options(start=start, end=end, view_id=view, include_events=events, include_pdfs=pdfs)


def _package(
    session: Session, settings: Settings, profile_id: Optional[int], o: summary.Options
) -> share.Package:
    from importlib.metadata import version

    try:
        return share.Package(session, settings, _profile(session, profile_id), o, version("vial-server"))
    except LookupError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e)) from e


@router.get("/share/summary.html", response_class=HTMLResponse)
def share_summary_html(
    profile_id: Optional[int] = None,
    o: summary.Options = Depends(share_options),
    session: Session = Depends(get_session),
):
    """The summary as a printable page (shown in the app's preview)."""
    from importlib.metadata import version

    try:
        s = summary.build(session, _profile(session, profile_id), o)
    except LookupError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e)) from e
    return HTMLResponse(summary.render_html(s, version=version("vial-server")))


@router.get("/share/summary.txt", response_class=PlainTextResponse)
def share_summary_text(
    profile_id: Optional[int] = None,
    o: summary.Options = Depends(share_options),
    session: Session = Depends(get_session),
):
    try:
        s = summary.build(session, _profile(session, profile_id), o)
    except LookupError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e)) from e
    return PlainTextResponse(summary.render_text(s))


@router.get("/share/bundle.zip")
def share_bundle(
    profile_id: Optional[int] = None,
    o: summary.Options = Depends(share_options),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
):
    """Summary, spreadsheets and (optionally) the original reports, in one zip."""
    pkg = _package(session, settings, profile_id, o)
    return _download(pkg.zip_bytes(), f"{pkg.stem}.zip", "application/zip")


@router.get("/share/email.eml")
def share_email(
    profile_id: Optional[int] = None,
    o: summary.Options = Depends(share_options),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
):
    """A draft email with the summary attached, to open in your own mail app."""
    pkg = _package(session, settings, profile_id, o)
    data, left_out = pkg.eml_bytes()
    response = _download(data, f"{pkg.stem}.eml", "message/rfc822")
    if left_out:
        response.headers["X-Vial-Left-Out"] = str(len(left_out))
    return response
