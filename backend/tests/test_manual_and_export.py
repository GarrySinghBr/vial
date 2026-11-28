from __future__ import annotations

import csv
import io
import sqlite3
import zipfile

from .conftest import upload


def test_manual_report_with_typed_results(client):
    r = client.post("/api/reports", json={"collected_on": "2025-03-04", "lab": "Corner Lab"})
    assert r.status_code == 201, r.text
    report = r.json()
    assert report["status"] == "draft" and report["document_id"] is None and report["observations"] == []

    obs = client.post(
        f"/api/reports/{report['id']}/observations",
        json={"name": "Serum ferritin", "value_text": "18", "unit": "ng/mL", "ref_text": "30 - 400"},
    )
    assert obs.status_code == 201, obs.text
    o = obs.json()
    assert (o["analyte_id"], o["value"], o["unit"], o["ref_low"], o["flag"]) == (
        "ferritin",
        18.0,
        "ng/mL",
        30.0,
        "L",
    )
    assert o["raw_name"] == "Serum ferritin" and o["edited"] and not o["needs_review"]

    assert client.post(f"/api/reports/{report['id']}/confirm").json()["status"] == "confirmed"
    (marker,) = client.get("/api/markers").json()
    # With every result in one unit, history stays in that unit.
    assert marker["key"] == "ferritin" and marker["unit"] == "ng/mL"


def test_add_a_missed_result_to_an_imported_report(client, synthetic):
    data, _ = synthetic("us_columns", 3)
    report = upload(client, data).json()
    before = len(report["observations"])
    r = client.post(
        f"/api/reports/{report['id']}/observations", json={"name": "Mystery marker", "value_text": "7"}
    )
    assert r.status_code == 201
    after = client.get(f"/api/reports/{report['id']}").json()["observations"]
    assert len(after) == before + 1 and after[-1]["display_name"] == "Mystery marker"
    assert after[-1]["position"] == max(o["position"] for o in after)


def test_manual_entry_validation(client):
    assert client.post("/api/reports", json={"lab": "x"}).status_code == 422  # date required
    report = client.post("/api/reports", json={"collected_on": "2025-03-04"}).json()
    url = f"/api/reports/{report['id']}/observations"
    assert client.post(url, json={"name": "", "value_text": "1"}).status_code == 422
    assert client.post(url, json={"name": "X", "value_text": "1", "flag": "?"}).status_code == 422


def test_results_and_events_csv(client, synthetic):
    data, expected = synthetic("us_columns", 3)
    upload(client, data)
    client.post(
        "/api/events",
        json={"started_on": "2025-01-01", "title": "Started iron, 65 mg", "category": "supplement"},
    )

    r = client.get("/api/export/results.csv")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(r.text)))
    assert len(rows) == len(expected["observations"])
    assert {row["status"] for row in rows} == {"draft"}
    assert rows[0]["printed_name"] and rows[0]["value"]

    events = list(csv.DictReader(io.StringIO(client.get("/api/export/events.csv").text)))
    assert events == [
        {
            "started_on": "2025-01-01",
            "ended_on": "",
            "title": "Started iron, 65 mg",
            "category": "supplement",
            "notes": "",
        }
    ]


def test_backup_contains_database_and_documents(client, synthetic, tmp_path):
    data, _ = synthetic()
    report = upload(client, data).json()
    r = client.get("/api/export/backup.zip")
    assert r.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = z.namelist()
    assert "vial.db" in names and "README.txt" in names
    assert sum(n.startswith("documents/") for n in names) == 1
    restored = tmp_path / "restored.db"
    restored.write_bytes(z.read("vial.db"))
    with sqlite3.connect(restored) as db:
        assert db.execute("select count(*) from reports where id = ?", (report["id"],)).fetchone() == (1,)


def test_about(client, synthetic, settings):
    data, _ = synthetic()
    upload(client, data)
    about = client.get("/api/about").json()
    assert about["data_dir"] == str(settings.data_dir)
    assert about["reports"] == 1 and about["documents"] == 1 and about["data_size"] > 0
    assert about["parser_version"]
