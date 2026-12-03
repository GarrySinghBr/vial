"""API request and response models."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProfileOut(ORM):
    id: int
    name: str
    sex: Optional[str]
    birth_year: Optional[int]


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    sex: Optional[Literal["M", "F"]] = None
    birth_year: Optional[int] = Field(None, ge=1900, le=2100)


class Issue(BaseModel):
    code: str
    message: str


class ObservationOut(ORM):
    id: int
    position: int
    analyte_id: Optional[str]
    loinc: Optional[str]
    display_name: str
    value: Optional[float]
    value_text: str
    comparator: Optional[str]
    unit: Optional[str]
    ref_low: Optional[float]
    ref_high: Optional[float]
    ref_text: Optional[str]
    flag: Optional[str]
    panel: Optional[str]
    group_name: Optional[str]
    notes: Optional[str]
    raw_name: str
    raw_value: str
    raw_unit: Optional[str]
    raw_range: Optional[str]
    raw_flag: Optional[str]
    page: Optional[int]
    bbox: Optional[dict[str, float]]
    confidence: float
    issues: list[Issue]
    edited: bool
    needs_review: bool


class ObservationUpdate(BaseModel):
    """A person's correction. Fields left out are unchanged."""

    name: Optional[str] = Field(None, min_length=1, max_length=300)
    value_text: Optional[str] = Field(None, min_length=1, max_length=200)
    unit: Optional[str] = Field(None, max_length=50)
    ref_text: Optional[str] = Field(None, max_length=200)
    flag: Optional[Literal["H", "L", "HH", "LL", "A", ""]] = None


class ReportSummary(ORM):
    id: int
    profile_id: int
    status: str
    collected_on: Optional[date]
    reported_on: Optional[date]
    lab: Optional[str]
    document_id: Optional[int]
    filename: Optional[str] = None
    created_at: datetime
    observation_count: int = 0
    needs_review_count: int = 0
    out_of_range_count: int = 0


class ReportDetail(ReportSummary):
    requested_on: Optional[date]
    ordering_physician: Optional[str]
    locale: Optional[str]
    extractor: Optional[str]
    extractor_score: Optional[float]
    parser_version: Optional[str]
    confirmed_at: Optional[datetime]
    observations: list[ObservationOut]


class ReportUpdate(BaseModel):
    collected_on: Optional[date] = None
    reported_on: Optional[date] = None
    lab: Optional[str] = Field(None, max_length=200)
    ordering_physician: Optional[str] = Field(None, max_length=200)


class MarkerPoint(BaseModel):
    report_id: int
    observation_id: int
    collected_on: date
    value: Optional[float]
    value_text: str
    comparator: Optional[str] = None
    unit: Optional[str]
    ref_low: Optional[float]
    ref_high: Optional[float]
    flag: Optional[str]
    converted: bool = Field(False, description="True if value and range were converted from another unit")


class MarkerSummary(BaseModel):
    key: str = Field(description="analyte id, or 'name:<name>' for unrecognized analytes")
    analyte_id: Optional[str]
    name: str
    panel: Optional[str]
    unit: Optional[str]
    latest: MarkerPoint
    count: int
    history: list[Optional[float]] = Field(
        description="Values in the display unit, oldest first, for sparklines"
    )


class MarkerDetail(BaseModel):
    key: str
    analyte_id: Optional[str]
    loinc: Optional[str]
    name: str
    unit: Optional[str]
    points: list[MarkerPoint]
    unconvertible: int = Field(0, description="Points left out because their unit couldn't be converted")


class ImportError(BaseModel):
    detail: str
    report_id: Optional[int] = None


# --- Life events ---------------------------------------------------------------

EventCategory = Literal["diet", "medication", "supplement", "illness", "procedure", "other"]


class EventIn(BaseModel):
    started_on: date
    ended_on: Optional[date] = None
    title: str = Field(min_length=1, max_length=200)
    category: EventCategory = "other"
    notes: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def _ends_after_start(self) -> EventIn:
        if self.ended_on is not None and self.ended_on < self.started_on:
            raise ValueError("an event can't end before it starts")
        return self


class EventUpdate(BaseModel):
    started_on: Optional[date] = None
    ended_on: Optional[date] = None
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    category: Optional[EventCategory] = None
    notes: Optional[str] = Field(None, max_length=2000)


class EventOut(ORM):
    id: int
    started_on: date
    ended_on: Optional[date]
    title: str
    category: str
    notes: Optional[str]


# --- Views ---------------------------------------------------------------------


class AnalyteOut(BaseModel):
    id: str
    name: str
    unit: Optional[str]
    note: Optional[str]


class TemplateOut(BaseModel):
    id: str
    name: str
    description: str
    markers: list[str]


class ViewIn(BaseModel):
    """A new view: from a template (its markers unless given), or custom."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    template: Optional[str] = None
    markers: Optional[list[str]] = Field(None, max_length=200)


class ViewUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    markers: Optional[list[str]] = Field(None, max_length=200)


class ViewOut(ORM):
    id: int
    name: str
    template: Optional[str]
    markers: list[str]


def issues_of(raw: list[dict[str, Any]] | None) -> list[Issue]:
    return [Issue(**i) for i in raw or []]


# --- Manual entry and your data --------------------------------------------------


class ReportCreate(BaseModel):
    """A report entered by hand."""

    collected_on: date
    lab: Optional[str] = Field(None, max_length=200)


class ObservationCreate(BaseModel):
    """A result typed in by a person, as it reads on the report."""

    name: str = Field(min_length=1, max_length=300)
    value_text: str = Field(min_length=1, max_length=200)
    unit: Optional[str] = Field(None, max_length=50)
    ref_text: Optional[str] = Field(None, max_length=200)
    flag: Optional[Literal["H", "L", "HH", "LL", "A"]] = None


class AboutOut(BaseModel):
    version: str
    parser_version: str
    data_dir: str
    data_size: int
    reports: int
    documents: int


# --- Drift alerts --------------------------------------------------------------------


class AlertOut(BaseModel):
    key: str
    name: str
    panel: Optional[str]
    kind: Literal["out_of_range", "steady_change", "near_limit", "off_baseline"]
    severity: Literal["attention", "watch"]
    direction: Optional[Literal["up", "down"]]
    message: str
    since: Optional[date]
    latest_on: date
    latest_observation_id: int


class AlertDismiss(BaseModel):
    key: str = Field(min_length=1, max_length=300)
    kind: str = Field(min_length=1, max_length=30)
    latest_observation_id: int


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    sex: Optional[Literal["M", "F"]] = None
    birth_year: Optional[int] = Field(None, ge=1900, le=2100)
