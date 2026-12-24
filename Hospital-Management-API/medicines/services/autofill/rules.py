from __future__ import annotations

import re

from medicines.models import MedicineProduct

# Locked tables (product spec).
# Keys must cover FormulationMaster.name values used by autofill, plus inferred ``gel``.

DOSE_UNIT_MAP: dict[str, str] = {
    # Oral solids / liquids (aligns with MedixPro dose_unit_id where possible)
    "tablet": "tablet",
    "syrup": "ml",
    "supplement": "tablet",
    "other": "tablet",
    # Parenteral / vaccine
    "injection": "ml",
    "vaccine": "ml",
    # Respiratory
    "inhaler": "inhaler",
    # Endocrine (IU / units)
    "insulin": "units",
    # Topical / mucosal
    "cream": "gm",
    "ointment": "gm",
    "gel": "gm",
    "drop": "drops",
    # Rectal / vaginal
    "suppository": "suppository",
}

# (route_code for RouteMaster lookup, fallback display label)
ROUTE_MAP: dict[str, tuple[str, str]] = {
    "tablet": ("oral", "Oral"),
    "syrup": ("oral", "Oral"),
    "supplement": ("oral", "Oral"),
    "other": ("oral", "Oral"),
    "injection": ("iv", "IV/IM"),
    "vaccine": ("im", "IM"),
    "inhaler": ("inhalation", "Inhalation"),
    # Distinct codes so RouteMaster can seed one row each (insulin SC vs rectal are not both "other").
    "insulin": ("sc", "Subcutaneous"),
    "cream": ("topical", "Topical"),
    "ointment": ("topical", "Topical"),
    "gel": ("topical", "Topical"),
    "drop": ("topical", "Drops"),
    "suppository": ("rectal", "Rectal"),
}

INSTRUCTION_MAP: dict[str, list[str]] = {
    "tablet": ["Take after meals"],
    "syrup": ["Shake well before use"],
    "supplement": ["Take as directed on the label"],
    "other": ["Use as directed"],
    "injection": ["Use as directed; aseptic technique"],
    "vaccine": ["As directed by the clinician"],
    "inhaler": ["Rinse mouth after use if using a steroid inhaler"],
    "insulin": ["Rotate injection sites as per product leaflet"],
    "cream": ["Apply on affected area"],
    "ointment": ["Apply on affected area"],
    "gel": ["Apply on affected area"],
    "drop": ["Use as directed for the affected eye or ear"],
    "suppository": ["Use as directed"],
}

DEFAULT_ROUTE: tuple[str, str] = ("oral", "Oral")
DEFAULT_DOSE_UNIT: str = "tablet"

CANONICAL_FORM_KEYS: tuple[str, ...] = tuple(k for k in DOSE_UNIT_MAP if k != "gel")

# Aliases for DoseUnitMaster.name lookups (stored lowercase in DB).
DOSE_UNIT_ALIASES: dict[str, str] = {
    "gm": "g",
}

ALL_DOSE_UNIT_NAMES: frozenset[str] = frozenset(
    set(DOSE_UNIT_MAP.values()) | set(DOSE_UNIT_ALIASES.keys()) | set(DOSE_UNIT_ALIASES.values())
)

ALL_ROUTE_CODES: frozenset[str] = frozenset(code for code, _ in ROUTE_MAP.values()) | {"oral"}


def dose_unit_for_type(drug_type: str) -> str:
    return DOSE_UNIT_MAP.get(drug_type) or DEFAULT_DOSE_UNIT


def resolve_effective_drug_type(drug: MedicineProduct) -> str:
    """Infer autofill form key from formulation.name and brand_name."""
    form_name = ""
    try:
        fo = getattr(drug, "formulation", None)
        if fo is not None:
            form_name = (getattr(fo, "name", None) or "").strip().lower()
    except Exception:
        form_name = ""

    brand = (getattr(drug, "brand_name", None) or "").strip().lower()
    text_blob = f"{form_name} {brand}".strip()

    def infer_when_generic_row() -> str | None:
        if not text_blob:
            return None
        if "cream of" not in text_blob and re.search(r"\bcream\b", text_blob):
            return "cream"
        if re.search(r"\bointment\b", text_blob):
            return "ointment"
        if re.search(r"\bgel\b", text_blob) and not re.search(r"\bangel\b", text_blob):
            return "gel"
        if re.search(r"\bsyrup\b|\belixir\b", text_blob):
            return "syrup"
        if re.search(r"\bdrops?\b", text_blob) and not re.search(r"\bointment\b", text_blob):
            return "drop"
        if re.search(r"\binjection\b|\binfusion\b|\bampoule\b|\bvial\b", text_blob):
            return "injection"
        if re.search(r"\binhaler\b", text_blob):
            return "inhaler"
        if re.search(r"\btube\b", text_blob) and re.search(
            r"\b(ointment|cream|gel|topical)\b", text_blob
        ):
            if re.search(r"\bointment\b", text_blob):
                return "ointment"
            if re.search(r"\bcream\b", text_blob):
                return "cream"
            if re.search(r"\bgel\b", text_blob):
                return "gel"
            return "ointment"
        if re.search(r"\btablet\b|\btab\b", text_blob):
            return "tablet"
        if re.search(r"\bcapsule\b|\bcap\b", text_blob):
            return "tablet"
        return None

    if form_name in DOSE_UNIT_MAP and form_name not in ("tablet", "other", ""):
        return form_name

    inferred = infer_when_generic_row()
    if inferred is not None:
        return inferred
    if form_name in DOSE_UNIT_MAP:
        return form_name
    return "other"


def route_for_type(drug_type: str) -> tuple[str, str]:
    return ROUTE_MAP.get(drug_type, DEFAULT_ROUTE)


def instruction_texts_for_type(drug_type: str) -> list[str]:
    return list(INSTRUCTION_MAP.get(drug_type, []))
