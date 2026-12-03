"""Packaging a summary for a doctor: a zip bundle, or an email draft.

Vial never sends anything itself. The email option produces a standard .eml
draft (marked unsent) that opens in the person's own mail app with the files
attached, ready for them to add their doctor's address and send.
"""

from __future__ import annotations

import io
import re
import zipfile
from email.message import EmailMessage
from email.utils import formatdate
from pathlib import Path

from sqlalchemy.orm import Session

from . import exports, summary
from .config import Settings
from .models import Profile

# Mail servers commonly refuse messages over ~25 MB once encoded.
EMAIL_ATTACHMENT_LIMIT = 18 * 1024 * 1024


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower() or "summary"


class Package:
    """Everything the share options need, built once."""

    def __init__(
        self, session: Session, settings: Settings, profile: Profile, o: summary.Options, version: str
    ):
        self.summary = summary.build(session, profile, o)
        self.options = o
        reports = summary.included_reports(session, profile.id, o)
        report_ids = {r.id for r in reports}
        keys = {r.key for g in self.summary.groups for r in g.rows}
        self.html = summary.render_html(self.summary, version=version, print_button=False)
        self.text = summary.render_text(self.summary)
        self.results_csv = exports.results_csv(session, profile.id, report_ids=report_ids, marker_keys=keys)
        self.events_csv = exports.events_csv(session, profile.id) if o.include_events else None
        self.documents: list[tuple[str, Path]] = []
        if o.include_pdfs:
            for r in reports:
                if r.document is not None:
                    path = settings.data_dir / r.document.stored_path
                    if path.exists():
                        lab = _slug(r.lab or "report")
                        self.documents.append((f"{r.collected_on.isoformat()}-{lab}-{r.id}.pdf", path))
        stem = f"{_slug(self.summary.name)}-lab-summary-{self.summary.generated_on.isoformat()}"
        self.stem = stem

    def zip_bytes(self) -> bytes:
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("summary.html", self.html)
            z.writestr("summary.txt", self.text)
            z.writestr("results.csv", self.results_csv)
            if self.events_csv is not None:
                z.writestr("life-events.csv", self.events_csv)
            for name, path in self.documents:
                z.write(path, f"original-reports/{name}")
            z.writestr("README.txt", self._readme())
        return out.getvalue()

    def _readme(self) -> str:
        lines = [
            f"Lab results summary for {self.summary.name}, {self.summary.period}.",
            "",
            "summary.html       The summary: open it in any web browser, or print it.",
            "summary.txt        The same summary as plain text.",
            "results.csv        Every result in the period, as a spreadsheet, with the text as printed.",
        ]
        if self.events_csv is not None:
            lines.append(
                "life-events.csv    Diet changes, medication, supplements and illness noted by the patient."
            )
        if self.documents:
            lines.append("original-reports/  The lab reports the summary was made from.")
        lines += ["", "Prepared by the patient with Vial from their own lab reports. Not a medical record."]
        return "\n".join(lines) + "\n"

    def eml_bytes(self) -> tuple[bytes, list[str]]:
        """The draft email, and the names of any PDFs left out to keep it sendable."""
        msg = EmailMessage()
        msg["Subject"] = f"Lab results summary: {self.summary.name}, {self.summary.period}"
        msg["Date"] = formatdate(localtime=True)
        msg["X-Unsent"] = "1"  # opens as an editable draft in Outlook, Apple Mail and Thunderbird
        msg.set_content(
            "Hello,\n\nPlease find attached a summary of my recent lab results, prepared from my lab reports.\n\n"
            + self.text
        )
        msg.add_attachment(
            self.html.encode("utf-8"), maintype="text", subtype="html", filename="summary.html"
        )
        msg.add_attachment(
            self.results_csv.encode("utf-8"), maintype="text", subtype="csv", filename="results.csv"
        )
        size = len(self.html) + len(self.results_csv)
        left_out = []
        for name, path in self.documents:
            data = path.read_bytes()
            if size + len(data) > EMAIL_ATTACHMENT_LIMIT:
                left_out.append(name)
                continue
            size += len(data)
            msg.add_attachment(data, maintype="application", subtype="pdf", filename=name)
        return msg.as_bytes(), left_out
