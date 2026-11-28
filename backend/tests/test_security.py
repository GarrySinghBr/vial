from __future__ import annotations

import pytest

from vial_server.security import hostname


@pytest.mark.parametrize(
    "value, expected",
    [
        ("127.0.0.1:8750", "127.0.0.1"),
        ("localhost", "localhost"),
        ("[::1]:8750", "::1"),
        ("Evil.example:80", "evil.example"),
    ],
)
def test_hostname(value, expected):
    assert hostname(value) == expected


def test_requests_for_other_hosts_are_refused(client):
    """A DNS-rebinding page reaches 127.0.0.1 under its own domain name."""
    r = client.get("/api/health", headers={"host": "attacker.example:8750"})
    assert r.status_code == 400
    assert client.get("/api/health", headers={"host": "localhost:8750"}).status_code == 200


def test_cross_site_writes_are_refused(client):
    body = {"started_on": "2025-01-01", "title": "x"}
    assert (
        client.post("/api/events", json=body, headers={"origin": "https://attacker.example"}).status_code
        == 403
    )
    assert client.post("/api/events", json=body, headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert client.get("/api/events").json() == []


def test_vials_own_pages_can_write(client):
    body = {"started_on": "2025-01-01", "title": "x"}
    r = client.post(
        "/api/events", json=body, headers={"origin": "http://127.0.0.1:8750", "sec-fetch-site": "same-origin"}
    )
    assert r.status_code == 201
    # The Vite dev server proxies from localhost:5173.
    assert (
        client.post("/api/events", json=body, headers={"origin": "http://localhost:5173"}).status_code == 201
    )
