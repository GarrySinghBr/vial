"""Condition templates for views, and short notes on what each marker is.

Notes are general information about what a test measures, written to help
someone read their own results. They are not advice about any person's
results, and the app says so wherever they appear.

Templates only list markers in vial-parser's analyte catalog; a test checks
that every id here exists there.
"""

from __future__ import annotations

from dataclasses import dataclass

NOTES: dict[str, str] = {
    "ttg_iga": "Antibody used to screen for celiac disease and to follow how well a gluten-free diet is working.",
    "ferritin": "The body's iron stores. Low ferritin is the earliest sign of iron deficiency.",
    "hemoglobin": "The oxygen-carrying protein in red cells. Low levels mean anemia.",
    "hematocrit": "The share of blood made up of red cells.",
    "rbc": "Number of red blood cells.",
    "wbc": "Number of white blood cells, which fight infection.",
    "platelets": "Cell fragments that help blood clot.",
    "mcv": "Average red cell size. Small cells can point to iron deficiency, large ones to low B12 or folate.",
    "mch": "Average amount of hemoglobin in each red cell.",
    "rdw": "How much red cells vary in size. Often rises early in iron, B12 or folate deficiency.",
    "neutrophils": "The most common white cells; the first responders to bacterial infection.",
    "lymphocytes": "White cells that fight viruses and make antibodies.",
    "vitamin_b12": "Needed for red cells and nerves. Absorption can be reduced by gut conditions and some medications.",
    "folate": "B vitamin needed to make red cells.",
    "vitamin_d": "Needed for calcium absorption and bone health.",
    "albumin": "The main protein in blood; reflects nutrition, liver function and absorption.",
    "alt": "Liver enzyme. Raised levels can mean liver irritation from many causes.",
    "ast": "Enzyme found in the liver and muscle.",
    "ggt": "Liver enzyme that rises with bile-duct problems and with alcohol.",
    "alp": "Enzyme from the liver and bones.",
    "bilirubin_total": "A breakdown product of red cells, cleared by the liver.",
    "glucose": "Blood sugar at the time of the test. Fasting status affects it.",
    "hba1c": "Average blood sugar over the past two to three months.",
    "cholesterol_total": "All cholesterol carried in the blood.",
    "ldl": "Cholesterol carried by LDL particles, linked to plaque build-up in arteries.",
    "hdl": "Cholesterol carried by HDL particles, which remove cholesterol from tissues.",
    "non_hdl": "Total cholesterol minus HDL: all the cholesterol in particles linked to plaque.",
    "triglycerides": "Fats in the blood. Strongly affected by the last meal.",
    "chol_hdl_ratio": "Total cholesterol divided by HDL.",
    "creatinine": "A waste product cleared by the kidneys. Also depends on muscle mass.",
    "egfr": "Estimated kidney filtering rate, calculated from creatinine, age and sex.",
    "sodium": "Main salt in the blood; reflects fluid balance.",
    "potassium": "Salt needed for nerve and heart function; kept in a narrow range by the kidneys.",
    "tsh": "Pituitary hormone that controls the thyroid. High often means an underactive thyroid, low an overactive one.",
    "testosterone": "Main male sex hormone; also present at lower levels in women.",
}


@dataclass(frozen=True)
class Template:
    id: str
    name: str
    description: str
    markers: tuple[str, ...]


TEMPLATES: tuple[Template, ...] = (
    Template(
        "celiac",
        "Celiac disease",
        "The antibody test used to follow celiac disease, and the nutrients poor absorption affects most.",
        ("ttg_iga", "ferritin", "hemoglobin", "vitamin_b12", "folate", "vitamin_d", "alt", "albumin"),
    ),
    Template(
        "iron",
        "Iron status",
        "Iron stores and the red cell measures that change when iron runs low.",
        ("ferritin", "hemoglobin", "mcv", "mch", "rdw", "rbc"),
    ),
    Template(
        "blood_sugar",
        "Blood sugar",
        "Short-term and long-term measures of blood sugar.",
        ("glucose", "hba1c"),
    ),
    Template(
        "cholesterol",
        "Cholesterol",
        "The lipid panel.",
        ("ldl", "non_hdl", "hdl", "cholesterol_total", "triglycerides", "chol_hdl_ratio"),
    ),
    Template(
        "kidney",
        "Kidney function",
        "How well the kidneys filter, and the salts they balance.",
        ("egfr", "creatinine", "potassium", "sodium", "albumin"),
    ),
    Template(
        "liver",
        "Liver",
        "Liver enzymes and the substances the liver makes or clears.",
        ("alt", "ast", "ggt", "alp", "bilirubin_total", "albumin"),
    ),
    Template(
        "blood_count",
        "Blood count",
        "The main measures from a complete blood count.",
        ("hemoglobin", "wbc", "platelets", "rbc", "hematocrit", "neutrophils", "lymphocytes"),
    ),
    Template(
        "thyroid",
        "Thyroid",
        "Thyroid control. Free T4 and T3 will join once the parser recognizes them.",
        ("tsh",),
    ),
)

BY_ID = {t.id: t for t in TEMPLATES}
