"""PNG validation helpers for doctor handwritten signatures."""

from __future__ import annotations

from io import BytesIO

from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

MAX_SIGNATURE_BYTES = 2 * 1024 * 1024
MAX_SIGNATURE_WIDTH = 4000
MAX_SIGNATURE_HEIGHT = 2000
MAX_SIGNATURE_PIXELS = 8_000_000


def _read_uploaded_bytes(uploaded_file) -> bytes:
    uploaded_file.seek(0)
    data = uploaded_file.read()
    uploaded_file.seek(0)
    return data


def inspect_signature_png_bytes(data: bytes) -> tuple[int, int]:
    if not data:
        raise ValueError("Signature image is empty.")
    try:
        with Image.open(BytesIO(data)) as probe:
            probe.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
            if image.format != "PNG":
                raise ValueError("Signature image must be a PNG.")
            width, height = image.size
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ValueError("Signature image is not a valid PNG.") from exc

    if width > MAX_SIGNATURE_WIDTH or height > MAX_SIGNATURE_HEIGHT:
        raise ValueError("Signature image dimensions are too large.")
    if width * height > MAX_SIGNATURE_PIXELS:
        raise ValueError("Signature image dimensions are too large.")
    return width, height


def validate_signature_png_upload(uploaded_file) -> None:
    name = getattr(uploaded_file, "name", "") or ""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext != "png":
        raise serializers.ValidationError({"digital_signature": "Only PNG files are allowed."})

    size = getattr(uploaded_file, "size", None)
    if size is not None and size > MAX_SIGNATURE_BYTES:
        raise serializers.ValidationError(
            {"digital_signature": "Digital signature file size should be under 2MB."}
        )

    data = _read_uploaded_bytes(uploaded_file)
    if len(data) > MAX_SIGNATURE_BYTES:
        raise serializers.ValidationError(
            {"digital_signature": "Digital signature file size should be under 2MB."}
        )
    try:
        inspect_signature_png_bytes(data)
    except ValueError as exc:
        raise serializers.ValidationError({"digital_signature": str(exc)}) from exc


def is_valid_signature_png_bytes(data: bytes) -> bool:
    try:
        inspect_signature_png_bytes(data)
    except ValueError:
        return False
    return True
