"""Normalize clinical template content so identical snapshots can be detected."""

from __future__ import annotations

import json
from typing import Any

from consultations_core.models.clinical_templates import ClinicalTemplate

UI_ONLY_KEYS = {
    "id",
    "is_complete",
    "isCustom",
    "frequency_ui_mode",
    "price_snapshot",
}

DEFAULT_DIAGNOSIS_META = {
    "notes": "",
    "status": "provisional",
    "chronic": False,
    "primary": False,
}

DUPLICATE_TEMPLATE_DETAIL = "An identical prescription template already exists."
EMPTY_TEMPLATE_DETAIL = "Template data must not be empty."


def _is_empty(value: Any) -> bool:
    return value is None or value is False or value == "" or value == [] or value == {}


def _sort_key(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=str)


def _normalize(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        normalized = {}
        for key, item in value.items():
            if key in UI_ONLY_KEYS:
                continue
            next_value = _normalize(item)
            if _is_empty(next_value):
                continue
            normalized[str(key)] = next_value
        return normalized
    if isinstance(value, list):
        items = [_normalize(item) for item in value]
        items = [item for item in items if not _is_empty(item)]
        return sorted(items, key=_sort_key)
    return value


def _normalize_diagnosis_item(item: Any) -> Any:
    normalized = _normalize(item)
    if not isinstance(normalized, dict):
        return normalized
    meta = normalized.get("meta")
    merged_meta = dict(DEFAULT_DIAGNOSIS_META)
    if isinstance(meta, dict):
        merged_meta.update(meta)
    cleaned_meta = {
        key: value
        for key, value in merged_meta.items()
        if not _is_empty(value) and DEFAULT_DIAGNOSIS_META.get(key) != value
    }
    if cleaned_meta:
        normalized["meta"] = cleaned_meta
    else:
        normalized.pop("meta", None)
    return normalized


def _follow_up_has_content(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, dict):
        parsed = value
    else:
        text = str(value).strip()
        if not text:
            return False
        try:
            parsed = json.loads(text)
        except (TypeError, ValueError):
            return True
        if not isinstance(parsed, dict):
            return True
    if str(parsed.get("date") or "").strip():
        return True
    try:
        if int(parsed.get("interval") or 0) > 0:
            return True
    except (TypeError, ValueError):
        pass
    if str(parsed.get("reason") or "").strip():
        return True
    return bool(parsed.get("early_if_persist"))


def template_has_clinical_content(template_data: Any) -> bool:
    if not isinstance(template_data, dict) or not template_data:
        return False
    diagnosis = template_data.get("diagnosis") if isinstance(template_data.get("diagnosis"), list) else []
    medicines = template_data.get("medicines") if isinstance(template_data.get("medicines"), list) else []
    investigations = (
        template_data.get("investigations") if isinstance(template_data.get("investigations"), list) else []
    )
    advice = str(template_data.get("advice") or "").strip()
    if diagnosis or medicines or investigations or advice:
        return True
    if _follow_up_has_content(template_data.get("follow_up")):
        return True
    # Legacy payloads used by older clients/tests may store other clinical keys.
    known = {"diagnosis", "medicines", "investigations", "advice", "follow_up"}
    return any(key not in known and not _is_empty(_normalize(value)) for key, value in template_data.items())


def fingerprint_template_content(consultation_type: str, template_data: Any) -> str:
    data = template_data if isinstance(template_data, dict) else {}
    diagnosis = data.get("diagnosis") if isinstance(data.get("diagnosis"), list) else []
    payload = {
        "consultation_type": (consultation_type or "").strip(),
        "diagnosis": sorted(
            [_normalize_diagnosis_item(item) for item in diagnosis],
            key=_sort_key,
        ),
        "medicines": _normalize(data.get("medicines") if isinstance(data.get("medicines"), list) else []),
        "investigations": _normalize(
            data.get("investigations") if isinstance(data.get("investigations"), list) else []
        ),
        "advice": _normalize(data.get("advice") or ""),
        "follow_up": _normalize(data.get("follow_up") or ""),
    }
    if _is_empty(payload["advice"]):
        payload["advice"] = ""
    if _is_empty(payload["follow_up"]):
        payload["follow_up"] = ""
    return json.dumps(payload, sort_keys=True, default=str)


def find_duplicate_clinical_template(
    *,
    doctor,
    consultation_type: str,
    template_data: Any,
    exclude_id=None,
):
    target = fingerprint_template_content(consultation_type, template_data)
    queryset = ClinicalTemplate.objects.filter(doctor=doctor, is_active=True)
    if exclude_id is not None:
        queryset = queryset.exclude(pk=exclude_id)
    for template in queryset:
        if fingerprint_template_content(template.consultation_type, template.template_data) == target:
            return template
    return None


def lock_doctor_templates(doctor) -> None:
    """Serialize template writes for one doctor without touching other doctors."""
    type(doctor).objects.select_for_update().get(pk=doctor.pk)
    list(ClinicalTemplate.objects.select_for_update().filter(doctor=doctor))
