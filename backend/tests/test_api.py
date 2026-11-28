from __future__ import annotations

import pytest
from vial_parser.normalize import units

from .conftest import upload

# Cell counts per microlitre (US) vs per litre (SI) convert only from
# vial-parser 0.2.1 onwards.
needs_scale_conversions = pytest.mark.skipif(
    units.canonical_unit("x10E3/uL") != "10*3/uL",
    reason="needs vial-parser >= 0.2.1 for per-microlitre cell count conversions",
)


def _confirm(client, report_id):
    r = client.post(f"/api/reports/{report_id}/confirm")
    assert r.status_code == 200, r.text
    return r.json()


def test_health_and_default_profile(client):
    assert client.get("/api/health").json()["status"] == "ok"
    profiles = client.get("/api/profiles").json()
    assert [p["name"] for p in profiles] == ["Me"]


def test_import_creates_a_draft_matching_the_report(client, synthetic):
    data, expected = synthetic("us_columns", 3)
    r = upload(client, data)
    assert r.status_code == 201, r.text
    report = r.json()
    assert report["status"] == "draft"
    assert report["collected_on"] == expected["meta"]["collected_on"]
    assert report["extractor"] == "generic_table"
    got = {o["raw_name"]: o for o in report["observations"]}
    for exp in expected["observations"]:
        obs = got[exp["name"]]
        assert obs["analyte_id"] == exp["analyte_id"]
        assert obs["value"] == exp["value"]
        assert (obs["ref_low"], obs["ref_high"], obs["flag"]) == (
            exp["ref_low"],
            exp["ref_high"],
            exp["flag"],
        )
        assert obs["bbox"] is not None


def test_import_stores_the_document_and_serves_it(client, synthetic, settings):
    data, _ = synthetic()
    report = upload(client, data, "my report.pdf").json()
    r = client.get(f"/api/documents/{report['document_id']}/file")
    assert r.status_code == 200 and r.content == data
    assert report["filename"] == "my report.pdf"
    assert len(list((settings.data_dir / "documents").iterdir())) == 1


def test_duplicate_import_points_at_the_existing_report(client, synthetic):
    data, _ = synthetic()
    first = upload(client, data).json()
    r = upload(client, data)
    assert r.status_code == 409 and r.json()["report_id"] == first["id"]


def test_rejects_non_pdf_and_unreadable_pdf(client, settings):
    assert upload(client, b"hello", "notes.txt").status_code == 415
    blank = b"%PDF-1.4\n%%EOF\n"
    r = upload(client, blank)
    assert r.status_code == 422
    assert not any((settings.data_dir / "documents").iterdir())  # nothing left behind


def test_correcting_a_result_renormalizes_it(client, synthetic):
    data, _ = synthetic("us_columns", 3)
    report = upload(client, data).json()
    obs = report["observations"][0]
    r = client.patch(f"/api/observations/{obs['id']}", json={"value_text": "999", "name": "Serum ferritin"})
    assert r.status_code == 200, r.text
    fixed = r.json()
    assert fixed["value"] == 999.0 and fixed["analyte_id"] == "ferritin"
    assert fixed["edited"] and not fixed["needs_review"]


def test_editing_a_value_recomputes_its_flag(client, synthetic):
    data, _ = synthetic("us_columns", 3)
    report = upload(client, data).json()
    obs = next(o for o in report["observations"] if o["ref_high"] is not None and o["ref_low"] is not None)
    above = client.patch(
        f"/api/observations/{obs['id']}", json={"value_text": str(obs["ref_high"] * 2)}
    ).json()
    assert above["flag"] == "H"
    inside = client.patch(f"/api/observations/{obs['id']}", json={"value_text": str(obs["ref_low"])}).json()
    assert inside["flag"] is None
    # An explicit flag from the person wins.
    forced = client.patch(f"/api/observations/{obs['id']}", json={"value_text": "0", "flag": ""}).json()
    assert forced["flag"] is None


def test_accepting_a_flagged_result_clears_review(client, synthetic):
    data, _ = synthetic("us_columns", 3)
    report = upload(client, data).json()
    obs = report["observations"][0]
    client.patch(f"/api/observations/{obs['id']}", json={"name": "Something new"})
    flagged = client.get(f"/api/reports/{report['id']}").json()["observations"][0]
    assert flagged["needs_review"] is False  # a person's edit counts as reviewed
    assert client.post(f"/api/observations/{obs['id']}/accept").json()["edited"] is True


def test_confirm_requires_a_collection_date(client, synthetic):
    data, _ = synthetic()
    report = upload(client, data).json()
    client.patch(f"/api/reports/{report['id']}", json={"collected_on": None})
    assert client.post(f"/api/reports/{report['id']}/confirm").status_code == 422
    client.patch(f"/api/reports/{report['id']}", json={"collected_on": "2025-01-15"})
    assert _confirm(client, report["id"])["status"] == "confirmed"


def test_only_confirmed_reports_count_as_history(client, synthetic):
    data, _ = synthetic("us_columns", 3)
    report = upload(client, data).json()
    assert client.get("/api/markers").json() == []
    _confirm(client, report["id"])
    markers = client.get("/api/markers").json()
    assert {m["key"] for m in markers} >= {o["analyte_id"] for o in report["observations"] if o["analyte_id"]}


@needs_scale_conversions
def test_marker_history_converts_units_across_labs(client, synthetic):
    """A US report (mg/dL) and an Ontario report (umol/L) chart on one scale."""
    reports = []
    for style, seed in (("us_columns", 3), ("ontario_grid", 5)):
        data, _ = synthetic(style, seed)
        reports.append(upload(client, data).json())
        _confirm(client, reports[-1]["id"])
    keys = [set(o["analyte_id"] for o in r["observations"]) for r in reports]
    shared = sorted((keys[0] & keys[1]) - {None})
    assert shared, "the two synthetic reports should share at least one analyte"

    detail = client.get(f"/api/markers/{shared[0]}").json()
    assert len(detail["points"]) == 2
    assert {p["unit"] for p in detail["points"]} == {detail["unit"]}
    assert [p["collected_on"] for p in detail["points"]] == sorted(
        p["collected_on"] for p in detail["points"]
    )


def test_delete_report_removes_its_document(client, synthetic, settings):
    data, _ = synthetic()
    report = upload(client, data).json()
    assert client.delete(f"/api/reports/{report['id']}").status_code == 204
    assert client.get(f"/api/reports/{report['id']}").status_code == 404
    assert not any((settings.data_dir / "documents").iterdir())
    assert upload(client, data).status_code == 201  # can be imported again


def test_reports_list_counts(client, synthetic):
    data, _ = synthetic("us_columns", 3)
    report = upload(client, data).json()
    (summary,) = client.get("/api/reports").json()
    assert summary["id"] == report["id"]
    assert summary["observation_count"] == len(report["observations"])
    assert summary["out_of_range_count"] == sum(1 for o in report["observations"] if o["flag"])


def test_unknown_marker_is_404(client):
    assert client.get("/api/markers/nothing").status_code == 404
