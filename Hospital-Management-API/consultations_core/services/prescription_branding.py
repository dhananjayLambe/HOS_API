"""Brand assets used when rendering prescription HTML and PDFs."""

from __future__ import annotations

import base64
from pathlib import Path

from django.conf import settings

from shared.logging import LogModule, logger

LOGO_FILENAME = "biggcare_ai_logo.png"
STATIC_LOGO_PATH = (
    Path(__file__).resolve().parent.parent / "static" / "prescriptions" / LOGO_FILENAME
)


def _media_logo_path() -> Path:
    return Path(settings.MEDIA_ROOT) / "branding" / LOGO_FILENAME


def ensure_prescription_logo_in_media() -> Path | None:
    """Copy the committed logo into MEDIA_ROOT/branding when missing or stale."""
    if not STATIC_LOGO_PATH.is_file():
        logger.warning(
            "prescription_brand_logo_missing",
            module=LogModule.PRESCRIPTION,
            action="prescription.brand.logo_missing",
            metadata={"path": str(STATIC_LOGO_PATH)},
        )
        return None

    destination = _media_logo_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    source_bytes = STATIC_LOGO_PATH.read_bytes()
    if not destination.is_file() or destination.read_bytes() != source_bytes:
        destination.write_bytes(source_bytes)
    return destination


def get_prescription_brand_logo_src() -> str:
    """Return a data URI so HTML preview iframes and WeasyPrint can both render the logo."""
    logo_path = ensure_prescription_logo_in_media()
    if logo_path is None:
        return ""
    encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def with_prescription_branding(summary: dict) -> dict:
    """Attach brand_logo_src without changing clinical summary fields."""
    branded = dict(summary)
    branded["brand_logo_src"] = get_prescription_brand_logo_src()
    return branded
