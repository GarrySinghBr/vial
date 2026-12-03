"""Database models.

A Report is one lab report: usually one imported PDF (its Document), or a
manual entry. It starts as a draft while its results are reviewed, and only
confirmed reports count towards history and trends.

Each Observation keeps the raw text as printed next to the normalized
values, so normalization can be improved and re-applied later without the
original document.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    sex: Mapped[Optional[str]] = mapped_column(String(1))
    birth_year: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    reports: Mapped[list[Report]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    events: Mapped[list[Event]] = relationship(cascade="all, delete-orphan")
    views: Mapped[list[View]] = relationship(cascade="all, delete-orphan")


class Document(Base):
    """An imported file, stored under the data directory by content hash."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    filename: Mapped[str] = mapped_column(String(500))
    stored_path: Mapped[str] = mapped_column(String(500))  # relative to the data directory
    size: Mapped[int] = mapped_column(Integer)
    content_type: Mapped[str] = mapped_column(String(100))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[Optional[int]] = mapped_column(ForeignKey("documents.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | confirmed

    collected_on: Mapped[Optional[date]] = mapped_column(Date, index=True)
    requested_on: Mapped[Optional[date]] = mapped_column(Date)
    reported_on: Mapped[Optional[date]] = mapped_column(Date)
    lab: Mapped[Optional[str]] = mapped_column(String(200))
    ordering_physician: Mapped[Optional[str]] = mapped_column(String(200))
    locale: Mapped[Optional[str]] = mapped_column(String(20))

    extractor: Mapped[Optional[str]] = mapped_column(String(50))
    extractor_score: Mapped[Optional[float]] = mapped_column(Float)
    parser_version: Mapped[Optional[str]] = mapped_column(String(20))
    schema_version: Mapped[Optional[str]] = mapped_column(String(20))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    profile: Mapped[Profile] = relationship(back_populates="reports")
    document: Mapped[Optional[Document]] = relationship()
    observations: Mapped[list[Observation]] = relationship(
        back_populates="report", cascade="all, delete-orphan", order_by="Observation.position"
    )


class Observation(Base):
    __tablename__ = "observations"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)

    # Normalized
    analyte_id: Mapped[Optional[str]] = mapped_column(String(100), index=True)
    loinc: Mapped[Optional[str]] = mapped_column(String(20))
    display_name: Mapped[str] = mapped_column(String(300))
    value: Mapped[Optional[float]] = mapped_column(Float)
    value_text: Mapped[str] = mapped_column(String(200))
    comparator: Mapped[Optional[str]] = mapped_column(String(2))
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    ref_low: Mapped[Optional[float]] = mapped_column(Float)
    ref_high: Mapped[Optional[float]] = mapped_column(Float)
    ref_text: Mapped[Optional[str]] = mapped_column(String(200))
    flag: Mapped[Optional[str]] = mapped_column(String(4))
    panel: Mapped[Optional[str]] = mapped_column(String(200))
    group_name: Mapped[Optional[str]] = mapped_column(String(200))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # As printed
    raw_name: Mapped[str] = mapped_column(String(300))
    raw_value: Mapped[str] = mapped_column(String(200))
    raw_unit: Mapped[Optional[str]] = mapped_column(String(50))
    raw_range: Mapped[Optional[str]] = mapped_column(String(200))
    raw_flag: Mapped[Optional[str]] = mapped_column(String(20))

    # Review
    page: Mapped[Optional[int]] = mapped_column(Integer)
    bbox: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    issues: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    edited: Mapped[bool] = mapped_column(default=False)

    report: Mapped[Report] = relationship(back_populates="observations")

    @property
    def needs_review(self) -> bool:
        return not self.edited and (bool(self.issues) or self.confidence < 0.8)


class Event(Base):
    """Something in a person's life that may explain changes in their
    results: a diet change, a medication or supplement, an illness. A point in
    time, or a period when it has an end date."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    started_on: Mapped[date] = mapped_column(Date, index=True)
    ended_on: Mapped[Optional[date]] = mapped_column(Date)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(20), default="other")
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class View(Base):
    """A focused set of markers, made from a condition template or picked by
    hand. `markers` is an ordered list of marker keys (analyte ids, or
    'name:...' keys for unrecognized markers)."""

    __tablename__ = "views"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    template: Mapped[Optional[str]] = mapped_column(String(50))
    markers: Mapped[list[str]] = mapped_column(JSON, default=list)
    position: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AlertDismissal(Base):
    """An alert a person has seen and set aside. It applies to one result:
    when a newer result arrives, the alert can be raised again."""

    __tablename__ = "alert_dismissals"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    marker_key: Mapped[str] = mapped_column(String(300))
    kind: Mapped[str] = mapped_column(String(30))
    observation_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
