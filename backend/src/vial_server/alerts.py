"""Drift alerts: results that deserve a look even though the lab didn't flag them.

A lab flag compares one result with the reference range. These rules look at
a marker's history instead:

- steady_change: three or more results in a row moving the same way, toward
  a reference limit, by a meaningful share of the range (a quarter of its
  width), with the latest still in range but already in the half of the
  range nearest that limit.
- near_limit: the latest result is in range but within a tenth of the
  range's width of a limit, and moved toward it since the previous result.
- off_baseline: the latest result is far from your own usual value (the
  median of your earlier results, at least three), by more than a third of
  the range's width, while still in range. With only one limit, a move away
  from it doesn't count.
- out_of_range: the latest result is outside its range (the lab's flag).

At most one drift alert is raised per marker, in the order above. Results
reported only as a bound (">=120") don't count towards trends, because the
real value is unknown.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from statistics import median
from typing import Literal, Optional

from . import display
from .schemas import MarkerPoint

Kind = Literal["out_of_range", "steady_change", "near_limit", "off_baseline"]

STEADY_MIN_RUN = 3
STEADY_MIN_SHARE = 0.25  # of the range's width
NEAR_LIMIT_SHARE = 0.10
BASELINE_MIN_HISTORY = 3
BASELINE_MIN_SHARE = 0.35
NO_RANGE_SHARE = 0.30  # of the value itself, for markers without a two-sided range


@dataclass(frozen=True)
class Alert:
    kind: Kind
    severity: Literal["attention", "watch"]
    direction: Optional[Literal["up", "down"]]
    message: str
    since: Optional[date]
    latest_observation_id: int
    latest_on: date


def _scale(p: MarkerPoint, values: list[float]) -> Optional[float]:
    """How big a change counts as meaningful, in the marker's unit: the
    reference range's width, or for a one-sided range the limit itself."""
    if p.ref_low is not None and p.ref_high is not None and p.ref_high > p.ref_low:
        return p.ref_high - p.ref_low
    limit = p.ref_high if p.ref_high is not None else p.ref_low
    if limit:
        return abs(limit)
    return abs(median(values)) or None


def _run(values: list[float]) -> tuple[int, int]:
    """(length, direction) of the run of strictly rising (+1) or falling (-1)
    values ending at the latest one."""
    if len(values) < 2 or values[-1] == values[-2]:
        return 1, 0
    direction = 1 if values[-1] > values[-2] else -1
    length = 2
    for a, b in zip(reversed(values[:-2]), reversed(values[1:-1]), strict=True):
        if (b - a) * direction > 0:
            length += 1
        else:
            break
    return length, direction


def _in_outer_half(value: float, direction: int, p: MarkerPoint) -> bool:
    """Whether a value heading for a limit is already in the half of the
    range nearest it. A result climbing from the bottom of its range toward
    the middle is recovering, not drifting."""
    if p.ref_low is not None and p.ref_high is not None:
        middle = (p.ref_low + p.ref_high) / 2
        return value >= middle if direction > 0 else value <= middle
    if direction > 0 and p.ref_high is not None:
        return value >= p.ref_high / 2
    if direction < 0 and p.ref_low is not None:
        return value <= p.ref_low * 2
    return True


def detect(points: list[MarkerPoint]) -> Optional[Alert]:
    """The alert worth raising for one marker's history (oldest first), if any."""
    if not points:
        return None
    latest = points[-1]
    u = latest.unit
    base = dict(latest_observation_id=latest.observation_id, latest_on=latest.collected_on)

    if latest.flag:
        high = latest.flag.startswith("H")
        low = latest.flag.startswith("L")
        limit = latest.ref_high if high else latest.ref_low if low else None
        where = "above" if high else "below" if low else "outside"
        message = f"{display.value(latest.value, latest.comparator, latest.value_text)} {display.unit(u)} is {where} the reference range"
        message = message.replace("  ", " ")
        if limit is not None:
            message += f" ({display.reference(latest.ref_low, latest.ref_high)})"
        return Alert(
            "out_of_range",
            "attention",
            "up" if high else "down" if low else None,
            message + ".",
            None,
            **base,
        )

    usable = [p for p in points if p.value is not None and not p.comparator]
    if not usable or usable[-1].observation_id != latest.observation_id:
        return None  # the latest result isn't a plain number
    values = [p.value for p in usable]
    scale = _scale(latest, values)
    if not scale:
        return None

    # Steady change toward a limit.
    length, direction = _run(values)
    if length >= STEADY_MIN_RUN:
        start = usable[-length]
        change = values[-1] - values[-length]
        toward = (direction > 0 and latest.ref_high is not None) or (
            direction < 0 and latest.ref_low is not None
        )
        if (
            toward
            and abs(change) >= STEADY_MIN_SHARE * scale
            and _in_outer_half(values[-1], direction, latest)
        ):
            limit = latest.ref_high if direction > 0 else latest.ref_low
            word = "Rising" if direction > 0 else "Falling"
            return Alert(
                "steady_change",
                "watch",
                "up" if direction > 0 else "down",
                f"{word} for {length} results in a row, from {display.with_unit(values[-length], u)} "
                f"to {display.with_unit(values[-1], u)} since {display.month(start.collected_on)}; "
                f"still in range, {'upper' if direction > 0 else 'lower'} limit {display.number(limit)}.",
                start.collected_on,
                **base,
            )

    # Close to a limit and heading for it.
    if len(values) >= 2:
        previous = values[-2]
        for limit, sign, name in ((latest.ref_high, 1, "upper"), (latest.ref_low, -1, "lower")):
            if limit is None:
                continue
            gap = (limit - values[-1]) * sign
            if 0 <= gap <= NEAR_LIMIT_SHARE * scale and (values[-1] - previous) * sign > 0:
                return Alert(
                    "near_limit",
                    "watch",
                    "up" if sign > 0 else "down",
                    f"Close to the {name} limit: {display.with_unit(values[-1], u)} against a limit of "
                    f"{display.number(limit)}, {'up' if sign > 0 else 'down'} from {display.number(previous)}.",
                    usable[-2].collected_on,
                    **base,
                )

    # Far from your own usual value.
    earlier = values[:-1]
    if len(earlier) >= BASELINE_MIN_HISTORY:
        usual = median(earlier)
        two_sided = latest.ref_low is not None and latest.ref_high is not None
        threshold = BASELINE_MIN_SHARE * scale if two_sided else NO_RANGE_SHARE * abs(usual)
        higher = values[-1] > usual
        # With only one limit, moving away from it isn't a concern
        # (HDL rising above its lower limit, ALT falling below its upper one).
        away = (higher and latest.ref_high is None and latest.ref_low is not None) or (
            not higher and latest.ref_low is None and latest.ref_high is not None
        )
        if threshold and not away and abs(values[-1] - usual) > threshold:
            return Alert(
                "off_baseline",
                "watch",
                "up" if higher else "down",
                f"{'Higher' if higher else 'Lower'} than your usual: {display.with_unit(values[-1], u)}, "
                f"against a typical {display.number(usual)} over your previous {len(earlier)} results.",
                usable[0].collected_on,
                **base,
            )
    return None
