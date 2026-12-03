"""Human-readable numbers, units and dates, for text the server writes itself
(alert messages, doctor summaries). Mirrors frontend/src/format.ts."""

from __future__ import annotations

import re
from datetime import date
from typing import Optional

_SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
_COMPARATORS = {">=": "≥", "<=": "≤"}


def number(v: Optional[float]) -> str:
    if v is None:
        return "–"
    text = f"{float(f'{v:.6g}'):,.3f}".rstrip("0").rstrip(".")
    return text


def unit(u: Optional[str]) -> str:
    if not u:
        return ""
    u = re.sub(r"^10\*(\d+)/", lambda m: f"×10{m.group(1).translate(_SUPERSCRIPT)}/", u)
    u = u.replace("{1.73_m2}", "1.73 m²")
    u = re.sub(r"/uL$", "/µL", u)
    return re.sub(r"^u(mol|g|IU)/", r"µ\1/", u)


def value(v: Optional[float], comparator: Optional[str], text: str) -> str:
    if v is None:
        return text
    return f"{_COMPARATORS.get(comparator or '', comparator or '')}{number(v)}"


def with_unit(v: Optional[float], u: Optional[str]) -> str:
    shown = unit(u)
    return f"{number(v)} {shown}".strip()


def reference(low: Optional[float], high: Optional[float]) -> str:
    if low is not None and high is not None:
        return f"{number(low)}–{number(high)}"
    if high is not None:
        return f"< {number(high)}"
    if low is not None:
        return f"> {number(low)}"
    return ""


def day(d: Optional[date]) -> str:
    return d.strftime("%d %b %Y").lstrip("0") if d else ""


def month(d: Optional[date]) -> str:
    return d.strftime("%b %Y") if d else ""
