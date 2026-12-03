from __future__ import annotations

from datetime import date

from vial_server import display
from vial_server.alerts import detect
from vial_server.schemas import MarkerPoint


def series(values, low=None, high=None, flags=None, unit="U/L", comparators=None):
    flags = flags or [None] * len(values)
    comparators = comparators or [None] * len(values)
    return [
        MarkerPoint(
            report_id=i + 1,
            observation_id=i + 1,
            collected_on=date(2022 + i, 1, 15),
            value=v,
            value_text=str(v),
            comparator=c,
            unit=unit,
            ref_low=low,
            ref_high=high,
            flag=f,
        )
        for i, (v, f, c) in enumerate(zip(values, flags, comparators, strict=True))
    ]


def test_steady_rise_toward_the_upper_limit():
    a = detect(series([20, 28, 36, 43], high=46))
    assert a and a.kind == "steady_change" and a.direction == "up" and a.severity == "watch"
    assert "Rising for 4 results in a row" in a.message and a.since == date(2022, 1, 15)


def test_steady_fall_toward_the_lower_limit():
    a = detect(series([300, 220, 150, 90], low=30, high=400, unit="ug/L"))
    assert a and a.kind == "steady_change" and a.direction == "down"


def test_recovering_toward_the_middle_is_not_drift():
    # Climbing from the bottom of the range into the middle is good news.
    assert detect(series([112, 118, 124, 129, 133], low=120, high=160, unit="g/L")) is None
    assert detect(series([190, 230, 290, 340, 365], low=221, high=918, unit="pmol/L")) is None


def test_steady_change_away_from_a_limit_is_not_drift():
    # Rising HDL with only a lower limit is moving away from trouble.
    assert detect(series([1.0, 1.2, 1.4, 1.6], low=1.0, unit="mmol/L")) is None


def test_small_wiggles_are_ignored():
    assert detect(series([100, 101, 102, 103], low=60, high=110)) is None  # 3 units on a 50-wide range


def test_two_results_are_not_a_trend():
    a = detect(series([20, 40], high=46))
    assert a is None or a.kind != "steady_change"


def test_close_to_a_limit_and_heading_for_it():
    a = detect(series([30, 44], high=46))
    assert a and a.kind == "near_limit" and "upper limit" in a.message


def test_close_to_a_limit_but_moving_away_is_fine():
    assert detect(series([45.5, 44], high=46)) is None


def test_falling_well_below_usual_under_an_upper_limit_is_fine():
    assert detect(series([40, 41, 39, 40, 20], high=46)) is None


def test_far_from_your_usual_value():
    a = detect(series([70, 72, 71, 69, 98], low=60, high=110, unit="umol/L"))
    assert a and a.kind == "off_baseline" and a.direction == "up"
    assert "typical 70.5" in a.message


def test_out_of_range_takes_priority():
    a = detect(series([30, 40, 52], high=46, flags=[None, None, "H"]))
    assert a and a.kind == "out_of_range" and a.severity == "attention" and "above" in a.message


def test_bounded_results_do_not_count_as_a_trend():
    # eGFR printed as ">=90" has no exact value.
    pts = series([95, 85, 75, 90], low=60, unit="mL/min/{1.73_m2}", comparators=[None, None, None, ">="])
    assert detect(pts) is None


def test_no_range_uses_the_value_itself():
    assert detect(series([10, 10, 11, 10, 10.5], unit=None)) is None
    a = detect(series([10, 10, 11, 10, 20], unit=None))
    assert a and a.kind == "off_baseline"


def test_display_helpers():
    assert display.unit("10*9/L") == "×10⁹/L"
    assert display.unit("mL/min/{1.73_m2}") == "mL/min/1.73 m²"
    assert display.number(70.50) == "70.5" and display.number(1200) == "1,200"
    assert display.value(120, ">=", ">=120") == "≥120"
    assert display.reference(None, 46) == "< 46"


# --- Through the API, with reports entered by hand -----------------------------


def _report(client, day, results):
    r = client.post("/api/reports", json={"collected_on": day}).json()
    for name, value in results:
        client.post(
            f"/api/reports/{r['id']}/observations",
            json={"name": name, "value_text": str(value), "unit": "U/L", "ref_text": "< 46"},
        )
    assert client.post(f"/api/reports/{r['id']}/confirm").status_code == 200


def test_alerts_endpoint_and_dismissal(client):
    for day, alt in (("2024-01-10", 20), ("2024-06-10", 29), ("2025-01-10", 38), ("2025-06-10", 44)):
        _report(client, day, [("ALT", alt), ("AST", 25)])
    (alert,) = client.get("/api/alerts").json()
    assert alert["key"] == "alt" and alert["kind"] == "steady_change"

    r = client.post(
        "/api/alerts/dismiss",
        json={"key": "alt", "kind": alert["kind"], "latest_observation_id": alert["latest_observation_id"]},
    )
    assert r.status_code == 204
    assert client.get("/api/alerts").json() == []

    # A newer result can raise it again.
    _report(client, "2025-12-10", [("ALT", 45.5)])
    assert [a["key"] for a in client.get("/api/alerts").json()] == ["alt"]


def test_out_of_range_alerts_come_first(client):
    for day, alt, ast in (
        ("2024-01-10", 20, 20),
        ("2024-06-10", 29, 22),
        ("2025-01-10", 38, 30),
        ("2025-06-10", 44, 50),
    ):
        _report(client, day, [("ALT", alt), ("AST", ast)])
    kinds = [(a["key"], a["kind"]) for a in client.get("/api/alerts").json()]
    assert kinds == [("ast", "out_of_range"), ("alt", "steady_change")]
