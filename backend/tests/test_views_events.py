from __future__ import annotations

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from vial_parser.normalize import analytes as catalog

from vial_server import templates
from vial_server.db import MIGRATIONS_DIR, make_engine, migrate


def test_every_template_marker_is_in_the_parser_catalog():
    known = set(catalog.catalog())
    for t in templates.TEMPLATES:
        assert set(t.markers) <= known, (t.id, set(t.markers) - known)
    assert set(templates.NOTES) <= known


def test_templates_and_analytes_are_listed(client):
    ts = client.get("/api/view-templates").json()
    assert {t["id"] for t in ts} >= {"celiac", "iron", "kidney", "liver", "cholesterol"}
    analytes = {a["id"]: a for a in client.get("/api/analytes").json()}
    assert analytes["ferritin"]["note"] and analytes["ferritin"]["unit"] == "ug/L"


def test_view_from_template_takes_its_markers_and_name(client):
    r = client.post("/api/views", json={"template": "iron"})
    assert r.status_code == 201, r.text
    view = r.json()
    assert view["name"] == "Iron status" and view["template"] == "iron"
    assert view["markers"][0] == "ferritin"


def test_custom_view_keeps_order_and_drops_repeats(client):
    r = client.post(
        "/api/views", json={"name": "Mine", "markers": ["tsh", "ferritin", "tsh", " ", "name:hours fasting"]}
    )
    assert r.status_code == 201, r.text
    assert r.json()["markers"] == ["tsh", "ferritin", "name:hours fasting"]


def test_view_validation(client):
    assert client.post("/api/views", json={"markers": ["tsh"]}).status_code == 422  # no name
    assert client.post("/api/views", json={"name": "Empty", "markers": []}).status_code == 422
    assert client.post("/api/views", json={"template": "nope"}).status_code == 422


def test_edit_reorder_and_delete_view(client):
    view = client.post("/api/views", json={"template": "kidney"}).json()
    r = client.patch(f"/api/views/{view['id']}", json={"name": "Kidneys", "markers": ["creatinine", "egfr"]})
    assert r.json()["name"] == "Kidneys" and r.json()["markers"] == ["creatinine", "egfr"]
    client.post("/api/views", json={"template": "liver"})
    assert [v["name"] for v in client.get("/api/views").json()] == ["Kidneys", "Liver"]
    assert client.delete(f"/api/views/{view['id']}").status_code == 204
    assert [v["name"] for v in client.get("/api/views").json()] == ["Liver"]


def test_events_crud_newest_first(client):
    a = client.post(
        "/api/events",
        json={"started_on": "2025-04-01", "title": "Started gluten-free diet", "category": "diet"},
    )
    assert a.status_code == 201, a.text
    b = client.post(
        "/api/events",
        json={
            "started_on": "2025-07-01",
            "ended_on": "2025-10-01",
            "title": "Iron tablets",
            "category": "supplement",
        },
    ).json()
    assert [e["title"] for e in client.get("/api/events").json()] == [
        "Iron tablets",
        "Started gluten-free diet",
    ]
    r = client.patch(f"/api/events/{b['id']}", json={"ended_on": None, "notes": "Still taking them"})
    assert r.json()["ended_on"] is None and r.json()["notes"] == "Still taking them"
    assert client.delete(f"/api/events/{b['id']}").status_code == 204
    assert len(client.get("/api/events").json()) == 1


def test_event_validation(client):
    bad = {"started_on": "2025-05-01", "ended_on": "2025-04-01", "title": "Backwards"}
    assert client.post("/api/events", json=bad).status_code == 422
    assert client.post("/api/events", json={"started_on": "2025-05-01", "title": ""}).status_code == 422
    assert (
        client.post(
            "/api/events", json={"started_on": "2025-05-01", "title": "x", "category": "?"}
        ).status_code
        == 422
    )
    ok = client.post("/api/events", json={"started_on": "2025-05-01", "title": "Flu"}).json()
    assert client.patch(f"/api/events/{ok['id']}", json={"ended_on": "2025-01-01"}).status_code == 422


def test_upgrade_from_the_first_schema(tmp_path):
    """A database created by the first release gains the new tables."""
    engine = make_engine(f"sqlite:///{(tmp_path / 'old.db').as_posix()}")
    cfg = Config()
    cfg.set_main_option("script_location", str(MIGRATIONS_DIR))
    with engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "0001")
    assert "events" not in inspect(engine).get_table_names()
    migrate(engine)
    assert {"events", "views"} <= set(inspect(engine).get_table_names())
