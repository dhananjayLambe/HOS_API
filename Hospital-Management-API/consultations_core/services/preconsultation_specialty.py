"""Resolve doctor profile specialty labels to pre-consultation template keys."""

from __future__ import annotations

from typing import Iterable

DEFAULT_TEMPLATE_SPECIALTY = "physician"

# Doctor profiles store display names or short codes. Template JSON uses catalog keys.
SPECIALTY_ALIASES = {
    "general": DEFAULT_TEMPLATE_SPECIALTY,
    "general_practitioner": DEFAULT_TEMPLATE_SPECIALTY,
    "gen": DEFAULT_TEMPLATE_SPECIALTY,
    "gp": DEFAULT_TEMPLATE_SPECIALTY,
    "physician": DEFAULT_TEMPLATE_SPECIALTY,
    "gynecologist": "gynecology",
    "gyn": "gynecology",
    "pediatrician": "pediatrics",
    "ped": "pediatrics",
    "diabetologist": "diabetologist",
}

_NON_SPECIALTY_KEYS = frozenset({"meta", "version"})


def normalize_specialty_token(raw: str | None) -> str:
    return (raw or "").strip().lower().replace("-", "_").replace(" ", "_")


def configured_specialty_keys(specialty_cfg: dict | None) -> list[str]:
    if not specialty_cfg:
        return []
    return [
        key
        for key in specialty_cfg.keys()
        if key not in _NON_SPECIALTY_KEYS and not str(key).startswith("_")
    ]


def resolve_preconsultation_specialty(
    raw_specialty: str | None,
    specialty_cfg: dict | None,
) -> tuple[str, bool]:
    """
    Map a doctor specialty to a configured pre-consultation template key.

    Returns (specialty_key, used_fallback). Unknown specialties fall back to
    physician when that catalog entry exists, so default General doctors can
    still load vitals and other pre-consult forms.
    """
    available = set(configured_specialty_keys(specialty_cfg))
    token = normalize_specialty_token(raw_specialty)

    if token in available:
        return token, False

    aliased = SPECIALTY_ALIASES.get(token)
    if aliased and aliased in available:
        return aliased, False

    if DEFAULT_TEMPLATE_SPECIALTY in available:
        return DEFAULT_TEMPLATE_SPECIALTY, True

    return token, False


def specialty_is_configured(specialty_key: str, available: Iterable[str]) -> bool:
    return specialty_key in set(available)
