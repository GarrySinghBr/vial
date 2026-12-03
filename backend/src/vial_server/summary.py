"""A one-document summary of a person's results, for their doctor.

Instead of a stack of reports, one table: every marker in a row, every
report date in a column, each value with its flag, the reference range and
the direction of change. Above it, what needs attention (results out of
range or drifting) and the life events in the period.

The summary is built once (`build`) and rendered as self-contained HTML
(printable, works offline in any browser) or plain text (for a patient
portal message or an email body).
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import display, services
from .models import Event, Profile, Report, View
from .schemas import AlertOut, MarkerPoint

MAX_COLUMNS = 8
CATEGORY = {
    "diet": "Diet",
    "medication": "Medication",
    "supplement": "Supplement",
    "illness": "Illness",
    "procedure": "Procedure",
    "other": "Other",
}


@dataclass
class Options:
    start: Optional[date] = None
    end: Optional[date] = None
    view_id: Optional[int] = None
    include_events: bool = True
    include_pdfs: bool = True


@dataclass
class Cell:
    value: str
    flag: Optional[str]
    converted: bool


@dataclass
class Row:
    key: str
    name: str
    unit: str
    reference: str
    cells: list[Optional[Cell]]
    trend: str  # "↑ 25", "↓ 0.4", "→" or ""
    alert: Optional[str]


@dataclass
class Group:
    title: str
    rows: list[Row]


@dataclass
class Summary:
    name: str
    birth_year: Optional[int]
    sex: Optional[str]
    generated_on: date
    scope: str  # "All markers" or a view's name
    columns: list[date]
    earlier_columns: int  # report dates in the period not shown as columns
    reports: list[tuple[date, str]]  # (collected on, lab)
    attention: list[AlertOut]
    events: list[Event]
    groups: list[Group] = field(default_factory=list)
    converted_any: bool = False

    @property
    def period(self) -> str:
        if not self.reports:
            return "No reports"
        first, last = self.reports[0][0], self.reports[-1][0]
        return display.day(first) if first == last else f"{display.day(first)} – {display.day(last)}"

    @property
    def labs(self) -> str:
        names = sorted({lab for _, lab in self.reports if lab})
        return ", ".join(names)


ALERT_WORDS = {
    "out_of_range": "Out of range",
    "steady_change": "Steady change",
    "near_limit": "Near a limit",
    "off_baseline": "Unusual for patient",
}


def _in_period(d: date, o: Options) -> bool:
    return (o.start is None or d >= o.start) and (o.end is None or d <= o.end)


def included_reports(session: Session, profile_id: int, o: Options) -> list[Report]:
    stmt = (
        select(Report)
        .where(
            Report.profile_id == profile_id, Report.status == "confirmed", Report.collected_on.is_not(None)
        )
        .order_by(Report.collected_on, Report.id)
    )
    return [r for r in session.scalars(stmt) if _in_period(r.collected_on, o)]


def scope_keys(session: Session, profile_id: int, o: Options) -> tuple[str, Optional[list[str]]]:
    if o.view_id is None:
        return "All markers", None
    view = session.get(View, o.view_id)
    if view is None or view.profile_id != profile_id:
        raise LookupError("view not found")
    return view.name, list(view.markers)


def _trend(points: list[MarkerPoint]) -> str:
    nums = [p.value for p in points if p.value is not None]
    if len(nums) < 2:
        return ""
    change = nums[-1] - nums[0]
    if abs(change) < 1e-9 or abs(change) < 0.02 * max(abs(nums[0]), 1e-9):
        return "→"
    return f"{'↑' if change > 0 else '↓'} {display.number(abs(change))}"


def build(session: Session, profile: Profile, o: Options) -> Summary:
    scope, keys = scope_keys(session, profile.id, o)
    reports = included_reports(session, profile.id, o)
    dates = sorted({r.collected_on for r in reports})
    columns = dates[-MAX_COLUMNS:]
    histories = services.marker_histories(session, profile.id)
    alerts = {a.key: a for a in services.alerts(session, profile.id, include_dismissed=True)}

    order = keys if keys is not None else list(histories)
    rows_by_group: dict[str, list[Row]] = {}
    converted_any = False
    for key in order:
        if key not in histories:
            continue
        obs_list, points = histories[key]
        shown = [p for p in points if _in_period(p.collected_on, o)]
        if not shown:
            continue
        by_date = {p.collected_on: p for p in shown}  # one value per date; the latest report wins
        cells: list[Optional[Cell]] = []
        for d in columns:
            p = by_date.get(d)
            if p is None:
                cells.append(None)
                continue
            converted_any = converted_any or p.converted
            cells.append(Cell(display.value(p.value, p.comparator, p.value_text), p.flag, p.converted))
        if not any(cells):
            continue
        latest = shown[-1]
        group = scope if keys is not None else display_panel(obs_list[-1].panel)
        alert = alerts.get(key)
        rows_by_group.setdefault(group, []).append(
            Row(
                key=key,
                name=obs_list[-1].display_name,
                unit=display.unit(latest.unit),
                reference=display.reference(latest.ref_low, latest.ref_high),
                cells=cells,
                trend=_trend([p for p in shown if p.collected_on in set(columns)]),
                alert=ALERT_WORDS[alert.kind] if alert and alert.latest_on in set(columns) else None,
            )
        )

    groups = [Group(title, rows) for title, rows in rows_by_group.items()]
    if keys is None:
        groups.sort(key=lambda g: (g.title == "Other", g.title))
        for g in groups:
            g.rows.sort(key=lambda r: r.name.lower())
        # Results typed in by hand have no panel; alone, "Other" says nothing.
        if len(groups) == 1 and groups[0].title == "Other":
            groups[0].title = "All markers"

    events: list[Event] = []
    if o.include_events and columns:
        # The period the table covers, reaching back a year before its first
        # column: a diet change made before the first test explains what follows.
        start = o.start or columns[0].replace(year=columns[0].year - 1)
        end = o.end or columns[-1]
        stmt = select(Event).where(Event.profile_id == profile.id).order_by(Event.started_on)
        events = [
            e for e in session.scalars(stmt) if e.started_on <= end and (e.ended_on or e.started_on) >= start
        ]

    in_scope = set(keys) if keys is not None else set(histories)
    attention = [a for a in alerts.values() if a.key in in_scope and a.latest_on in set(columns)]
    attention.sort(key=lambda a: (a.severity != "attention", a.name.lower()))

    return Summary(
        name=profile.name,
        birth_year=profile.birth_year,
        sex=profile.sex,
        generated_on=datetime.now().date(),
        scope=scope,
        columns=columns,
        earlier_columns=len(dates) - len(columns),
        reports=[(r.collected_on, r.lab or "") for r in reports],
        attention=attention,
        events=events,
        groups=groups,
        converted_any=converted_any,
    )


def display_panel(panel: Optional[str]) -> str:
    if not panel:
        return "Other"
    return panel[:1] + panel[1:].lower() if panel.isupper() else panel


def _person(s: Summary) -> str:
    parts = [s.name]
    if s.birth_year:
        parts.append(f"born {s.birth_year}")
    if s.sex:
        parts.append({"M": "male", "F": "female"}.get(s.sex, s.sex))
    return ", ".join(parts)


def _event_when(e: Event) -> str:
    if e.ended_on:
        return f"{display.day(e.started_on)} – {display.day(e.ended_on)}"
    return f"from {display.day(e.started_on)}"


# --- Plain text ---------------------------------------------------------------------


def render_text(s: Summary) -> str:
    lines = [
        f"Lab results summary: {_person(s)}",
        f"{s.period} · {len(s.reports)} {'report' if len(s.reports) == 1 else 'reports'}"
        + (f" from {s.labs}" if s.labs else "")
        + f" · {s.scope}",
        "",
    ]
    if s.attention:
        lines.append("Worth a look")
        lines += [f"- {a.name}: {a.message}" for a in s.attention]
        lines.append("")
    if s.events:
        lines.append("Life events")
        lines += [
            f"- {e.title} ({CATEGORY.get(e.category, e.category).lower()}), {_event_when(e)}"
            for e in s.events
        ]
        lines.append("")
    for g in s.groups:
        lines.append(g.title)
        for r in g.rows:
            values = [
                f"{display.day(d)}: {c.value}{' ' + c.flag if c.flag else ''}"
                for d, c in zip(s.columns, r.cells, strict=True)
                if c is not None
            ]
            ref = f" (ref {r.reference})" if r.reference else ""
            lines.append(f"- {r.name}{', ' + r.unit if r.unit else ''}{ref}: " + "; ".join(values))
        lines.append("")
    lines.append(
        "Prepared with Vial from the patient's own lab reports. Values are as printed by each lab"
        + (", converted to one unit where labs differed" if s.converted_any else "")
        + ". Not a medical record; please refer to the original reports."
    )
    return "\n".join(lines) + "\n"


# --- HTML ---------------------------------------------------------------------------

_CSS = """
@page { size: A4 landscape; margin: 12mm; }
* { box-sizing: border-box; }
body { margin: 0; background: #faf9f5; color: #141413; font: 13px/1.45 system-ui, "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 1120px; margin: 0 auto; padding: 32px 28px 48px; }
h1, h2 { font-family: Georgia, "Times New Roman", serif; font-weight: 500; margin: 0; }
h1 { font-size: 28px; }
h2 { font-size: 18px; margin: 28px 0 10px; }
.meta { color: #5e5d59; margin: 6px 0 0; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
.card { background: #fff; border: 1px solid rgba(31,30,29,.13); border-radius: 10px; padding: 14px 18px; }
.card ul { margin: 0; padding-left: 18px; }
.card li { margin: 4px 0; }
.muted { color: #5e5d59; }
table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid rgba(31,30,29,.13); border-radius: 10px; overflow: hidden; }
th, td { padding: 6px 10px; border-bottom: 1px solid rgba(31,30,29,.1); text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
th { font-size: 11px; font-weight: 600; color: #5e5d59; background: #f5f4ed; }
th:first-child, td:first-child { text-align: left; white-space: normal; }
tr.group td { background: #f0eee6; font-weight: 600; text-align: left; }
td.name small { display: block; color: #5e5d59; }
.H, .HH { color: #b4532a; font-weight: 700; }
.L, .LL { color: #2a6cb8; font-weight: 700; }
.A { color: #b4532a; font-weight: 700; }
.flag { font-size: 10px; margin-left: 2px; }
.alert { color: #b4532a; font-size: 11px; display: block; }
.empty { color: #b0aea5; }
.latest { background: #faf7f0; }
footer { margin-top: 24px; color: #5e5d59; font-size: 11px; }
.tools { margin-top: 12px; }
.tools button { font: inherit; padding: 8px 16px; border-radius: 999px; border: 1px solid #141413; background: #141413; color: #faf9f5; cursor: pointer; }
@media print {
  body { background: #fff; font-size: 11px; }
  main { padding: 0; max-width: none; }
  .tools { display: none; }
  .card, table { border-color: #ccc; }
  tr { break-inside: avoid; }
  h2 { break-after: avoid; }
}
"""

_FLAG_GLYPH = {"H": "▲", "HH": "▲▲", "L": "▼", "LL": "▼▼", "A": "●"}


def render_html(s: Summary, *, version: str, print_button: bool = True) -> str:
    e = html.escape
    out = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width, initial-scale=1'>",
        f"<title>Lab results summary: {e(s.name)}</title><style>{_CSS}</style></head><body><main>",
        f"<h1>Lab results summary</h1><p class='meta'><strong>{e(_person(s))}</strong></p>",
        f"<p class='meta'>{e(s.period)} · {len(s.reports)} {'report' if len(s.reports) == 1 else 'reports'}"
        + (f" from {e(s.labs)}" if s.labs else "")
        + f" · {e(s.scope)} · prepared {e(display.day(s.generated_on))}</p>",
    ]
    if print_button:
        out.append(
            "<div class='tools'><button type='button' onclick='window.print()'>Print or save as PDF</button></div>"
        )

    cards = []
    if s.attention:
        items = "".join(f"<li><strong>{e(a.name)}</strong>: {e(a.message)}</li>" for a in s.attention)
        cards.append(
            f"<section class='card'><h2 style='margin-top:0'>Worth a look</h2><ul>{items}</ul></section>"
        )
    if s.events:
        items = "".join(
            f"<li><strong>{e(ev.title)}</strong> <span class='muted'>({e(CATEGORY.get(ev.category, ev.category))}, "
            f"{e(_event_when(ev))})</span>"
            + (f"<br><span class='muted'>{e(ev.notes)}</span>" if ev.notes else "")
            + "</li>"
            for ev in s.events
        )
        cards.append(
            f"<section class='card'><h2 style='margin-top:0'>Life events</h2><ul>{items}</ul></section>"
        )
    if cards:
        out.append(f"<div class='cards' style='margin-top:20px'>{''.join(cards)}</div>")

    out.append("<h2>Results</h2>")
    if not s.groups:
        out.append("<p class='muted'>No confirmed results in this period.</p>")
    else:
        head = "".join(
            f"<th{' class=latest' if i == len(s.columns) - 1 else ''}>{e(display.day(d))}</th>"
            for i, d in enumerate(s.columns)
        )
        out.append(
            f"<table><thead><tr><th>Marker</th>{head}<th>Change</th><th>Reference</th></tr></thead><tbody>"
        )
        width = len(s.columns) + 3
        for g in s.groups:
            out.append(f"<tr class='group'><td colspan='{width}'>{e(g.title)}</td></tr>")
            for r in g.rows:
                cells = []
                for i, c in enumerate(r.cells):
                    cls = " class='latest'" if i == len(r.cells) - 1 else ""
                    if c is None:
                        cells.append(f"<td{cls}><span class='empty'>–</span></td>")
                        continue
                    flag = (
                        f"<span class='flag {e(c.flag)}'>{_FLAG_GLYPH.get(c.flag, e(c.flag))}</span>"
                        if c.flag
                        else ""
                    )
                    star = "*" if c.converted else ""
                    cells.append(
                        f"<td{cls}><span class='{e(c.flag or '')}'>{e(c.value)}{star}</span>{flag}</td>"
                    )
                alert = f"<span class='alert'>{e(r.alert)}</span>" if r.alert else ""
                unit = f"<small>{e(r.unit)}</small>" if r.unit else ""
                out.append(
                    f"<tr><td class='name'>{e(r.name)}{unit}{alert}</td>{''.join(cells)}"
                    f"<td>{e(r.trend)}</td><td>{e(r.reference)}</td></tr>"
                )
        out.append("</tbody></table>")
        if s.earlier_columns:
            out.append(
                f"<p class='muted'>{s.earlier_columns} earlier {'report is' if s.earlier_columns == 1 else 'reports are'} "
                "not shown as columns; every result is in the attached spreadsheet.</p>"
            )

    notes = [
        "▲ high, ▼ low, as flagged by the lab.",
        "Change compares the first and last values shown.",
    ]
    if s.converted_any:
        notes.append("* converted from the lab's unit so results from different labs line up.")
    out.append(
        f"<footer><p>{e(' '.join(notes))}</p><p>Prepared by the patient with Vial {e(version)} from their own lab "
        "reports. Values are as printed by each lab; this summary is not a medical record. Please refer to the "
        "original reports for clinical decisions.</p></footer>"
    )
    out.append("</main></body></html>")
    return "".join(out)
