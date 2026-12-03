from __future__ import annotations

import csv
import email
import email.policy
import io
import zipfile

import pytest

from .conftest import upload


def _manual(client, day, results):
    r = client.post("/api/reports", json={"collected_on": day, "lab": "Corner Lab"}).json()
    for name, value, unit, ref in results:
        client.post(
            f"/api/reports/{r['id']}/observations",
            json={"name": name, "value_text": str(value), "unit": unit, "ref_text": ref},
        )
    assert client.post(f"/api/reports/{r['id']}/confirm").status_code == 200
    return r["id"]


@pytest.fixture()
def history(client, synthetic):
    """Three hand-entered reports, one imported PDF, an event, a named profile."""
    profile = client.get("/api/profiles").json()[0]
    client.patch(
        f"/api/profiles/{profile['id']}", json={"name": "Pat <Example>", "birth_year": 1988, "sex": "M"}
    )
    for day, alt, hb in (("2024-02-01", 22, 150), ("2024-09-01", 31, 149), ("2025-03-01", 43, 127)):
        _manual(client, day, [("ALT", alt, "U/L", "< 46"), ("Hemoglobin", hb, "g/L", "130 - 170")])
    data, _ = synthetic("us_columns", 3)
    imported = upload(client, data).json()
    client.patch(f"/api/reports/{imported['id']}", json={"collected_on": "2025-06-01"})
    client.post(f"/api/reports/{imported['id']}/confirm")
    client.post(
        "/api/events",
        json={"started_on": "2024-05-01", "title": "Started gluten-free diet", "category": "diet"},
    )
    return imported


def test_profile_update(client):
    p = client.get("/api/profiles").json()[0]
    r = client.patch(f"/api/profiles/{p['id']}", json={"name": "Sam", "birth_year": 1990})
    assert r.json()["name"] == "Sam" and r.json()["birth_year"] == 1990
    assert client.patch(f"/api/profiles/{p['id']}", json={"birth_year": 1800}).status_code == 422


def test_summary_html_has_one_table_across_reports(client, history):
    r = client.get("/api/share/summary.html")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    page = r.text
    assert "Pat &lt;Example&gt;" in page and "<Example>" not in page  # escaped
    assert "born 1988, male" in page
    for day in ("1 Feb 2024", "1 Sep 2024", "1 Mar 2025", "1 Jun 2025"):
        assert day in page
    assert "Worth a look" in page and "below the reference range" in page  # hemoglobin 127
    assert "Started gluten-free diet" in page
    assert "▼" in page  # low flag glyph
    assert "Print or save as PDF" in page


def test_period_and_view_scope(client, history):
    late = client.get("/api/share/summary.html", params={"start": "2025-01-01"}).text
    assert "1 Mar 2025" in late and "1 Feb 2024" not in late
    view = client.post("/api/views", json={"name": "Liver", "markers": ["alt"]}).json()
    scoped = client.get("/api/share/summary.html", params={"view": view["id"]}).text
    assert "ALT" in scoped and "Hemoglobin" not in scoped
    assert client.get("/api/share/summary.html", params={"view": 999}).status_code == 404
    assert (
        client.get("/api/share/summary.html", params={"start": "2025-01-01", "end": "2024-01-01"}).status_code
        == 422
    )


def test_summary_text(client, history):
    text = client.get("/api/share/summary.txt").text
    assert text.startswith("Lab results summary: Pat <Example>, born 1988, male")
    assert "- ALT, U/L (ref < 46): 1 Feb 2024: 22; 1 Sep 2024: 31; 1 Mar 2025: 43" in text
    assert "Not a medical record" in text


def test_bundle_zip(client, history):
    r = client.get("/api/share/bundle.zip")
    assert r.status_code == 200 and "lab-summary" in r.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = z.namelist()
    assert {"summary.html", "summary.txt", "results.csv", "life-events.csv", "README.txt"} <= set(names)
    assert sum(n.startswith("original-reports/") and n.endswith(".pdf") for n in names) == 1

    early = zipfile.ZipFile(
        io.BytesIO(
            client.get(
                "/api/share/bundle.zip", params={"end": "2024-12-31", "pdfs": "false", "events": "false"}
            ).content
        )
    )
    assert not any(n.startswith("original-reports/") for n in early.namelist())
    assert "life-events.csv" not in early.namelist()
    rows = list(csv.DictReader(io.StringIO(early.read("results.csv").decode())))
    assert {r["collected_on"] for r in rows} == {"2024-02-01", "2024-09-01"}


def test_email_draft(client, history):
    r = client.get("/api/share/email.eml")
    assert r.status_code == 200 and r.headers["content-disposition"].endswith('.eml"')
    msg = email.message_from_bytes(r.content, policy=email.policy.default)
    assert msg["X-Unsent"] == "1"
    assert msg["Subject"].startswith("Lab results summary: Pat <Example>")
    files = [part.get_filename() for part in msg.iter_attachments()]
    assert files[:2] == ["summary.html", "results.csv"] and files[2].endswith(".pdf")
    body = msg.get_body(preferencelist=("plain",)).get_content()
    assert "Please find attached" in body and "ALT" in body


def test_empty_summary_is_still_valid(client):
    page = client.get("/api/share/summary.html").text
    assert "No confirmed results in this period." in page
    assert zipfile.ZipFile(io.BytesIO(client.get("/api/share/bundle.zip").content)).namelist()
