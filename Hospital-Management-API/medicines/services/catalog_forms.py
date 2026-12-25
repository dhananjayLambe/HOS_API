from __future__ import annotations

import re

_QTY_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)?)\s*([a-zA-Z%]+)?\s*$",
    re.IGNORECASE,
)
_STRENGTH_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|%|iu|w/v)"
    r"(?:\s*/\s*\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|%|iu|w/v))*",
    re.IGNORECASE,
)


def infer_strength_from_text(*parts: str) -> str:
    for part in parts:
        text = (part or "").strip()
        if not text:
            continue
        match = _STRENGTH_RE.search(text)
        if match:
            return match.group(0).replace(" ", "")[:100]
    return ""


def parse_pack_qty(raw: str) -> tuple[object | None, str | None]:
    text = (raw or "").strip()
    if not text or text.upper() == "#N/A":
        return None, None
    match = _QTY_RE.match(text)
    if not match:
        return None, None
    qty = match.group(1)
    unit = (match.group(2) or "").strip().lower() or None
    return qty, unit


def _norm(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


def normalize_formulation(
    product_form: str,
    *,
    brand_name: str = "",
    package: str = "",
    qty: str = "",
) -> str:
    """Map Excel Product Form / pack signals to an autofill formulation key."""
    form = _norm(product_form)
    if form in {"", "#n/a", "n/a", "na"}:
        form = ""
    pack = _norm(package)
    qty_text = _norm(qty)
    blob = f"{form} {_norm(brand_name)} {pack} {qty_text}".strip()

    def has(*needles: str) -> bool:
        return any(n in blob for n in needles)

    if form:
        if "drop" in form:
            return "drop"
        if any(token in form for token in ("injection", "infusion", "powder for injection")):
            return "injection"
        if "inhaler" in form or form == "mdi" or "nasal spray" in form or form == "spray":
            return "inhaler" if "inhaler" in form or form == "mdi" else "spray"
        if "cream" in form:
            return "cream"
        if "ointment" in form:
            return "ointment"
        if form == "gel" or form.endswith(" gel"):
            return "gel"
        if "lotion" in form:
            return "lotion"
        if "capsule" in form or form.startswith("soft gelat"):
            return "capsule"
        if "tablet" in form or form.startswith("tablet"):
            return "tablet"
        if any(
            token in form
            for token in (
                "syrup",
                "suspension",
                "oral solution",
                "expectorant",
                "dry syrup",
            )
        ):
            return "syrup"
        if form in {"liquid", "solution", "bottle"} or " ml" in qty_text or qty_text.endswith("ml"):
            if "drop" not in blob and "injection" not in blob and "spray" not in blob:
                return "syrup"

    if has("eye drop", "oral drop", "nasal drop") or re.search(r"\bdrops?\b", blob):
        if "ointment" not in blob:
            return "drop"
    if has("injection", "infusion", "ampoule", "vial") or pack in {"vial", "ampoule"}:
        return "injection"
    if "inhaler" in blob or " mdi" in f" {blob}":
        return "inhaler"
    if "cream" in blob and "cream of" not in blob:
        return "cream"
    if "ointment" in blob:
        return "ointment"
    if re.search(r"\bgel\b", blob) and "angel" not in blob:
        return "gel"
    if "capsule" in blob:
        return "capsule"
    if "tablet" in blob:
        return "tablet"
    if any(token in blob for token in ("syrup", "suspension", "solution")):
        return "syrup"
    if pack in {"bottle", "pump bottle", "pumpbottle"} or " ml" in qty_text or qty_text.endswith("ml"):
        return "syrup"
    if pack == "tube":
        return "ointment"
    return "other"
