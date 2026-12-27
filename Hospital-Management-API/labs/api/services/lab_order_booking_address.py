"""Lab-scoped patient/booking address helpers for diagnostic order drawers."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction

from labs.choices.workflow import LabAssignmentStatus
from patient_account.models import PatientAddress

ADDRESS_TYPES = {PatientAddress.HOME, PatientAddress.WORK, PatientAddress.OTHER}
BOOKING_ADDRESS_KEY = "booking_address"
_PLACEHOLDER_LOCATION_VALUES = {"", "na", "n/a", "none", "-", "null"}


class BookingAddressError(ValueError):
    """Invalid booking-address write."""

    def __init__(self, message: str, *, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def normalize_address_type(value: str | None) -> str:
    raw = (value or PatientAddress.HOME).strip().lower()
    return raw if raw in ADDRESS_TYPES else PatientAddress.HOME


def format_patient_address(address: PatientAddress | dict[str, Any] | None) -> str:
    if address is None:
        return ""
    if isinstance(address, PatientAddress):
        parts = [
            address.street or "",
            address.city or "",
            address.state or "",
            address.pincode or "",
        ]
        return ", ".join(p for p in parts if p).strip()
    parts = [
        address.get("address_line_1") or address.get("street") or address.get("line1") or "",
        address.get("address_line_2") or address.get("line2") or "",
        address.get("landmark") or "",
        address.get("city") or "",
        address.get("state") or "",
        address.get("pincode") or "",
    ]
    return ", ".join(p for p in parts if p).strip()


def serialize_patient_address(address: PatientAddress) -> dict[str, Any]:
    payload = {
        "id": str(address.id),
        "address_type": normalize_address_type(address.address_type),
        "street": address.street or "",
        "city": address.city or "",
        "state": address.state or "",
        "country": address.country or "",
        "pincode": address.pincode or "",
    }
    payload["formatted"] = format_patient_address(address)
    return payload


def snapshot_from_patient_address(address: PatientAddress) -> dict[str, Any]:
    return {
        "patient_address_id": str(address.id),
        "address_type": normalize_address_type(address.address_type),
        "address_line_1": address.street or "",
        "city": address.city or "",
        "state": address.state or "",
        "country": address.country or "",
        "pincode": address.pincode or "",
    }


def snapshot_from_payload(payload: dict[str, Any], *, address_id: str | None = None) -> dict[str, Any]:
    street = (payload.get("street") or payload.get("address_line_1") or "").strip()
    snapshot = {
        "address_type": normalize_address_type(payload.get("address_type")),
        "address_line_1": street,
        "city": (payload.get("city") or "").strip(),
        "state": (payload.get("state") or "").strip(),
        "country": (payload.get("country") or "").strip() or "India",
        "pincode": (payload.get("pincode") or "").strip(),
    }
    if address_id:
        snapshot["patient_address_id"] = str(address_id)
    area = (payload.get("area") or "").strip()
    landmark = (payload.get("landmark") or "").strip()
    if area:
        snapshot["area"] = area
    if landmark:
        snapshot["landmark"] = landmark
    return snapshot


def list_patient_addresses_for_order(order) -> list[PatientAddress]:
    profile = getattr(order, "patient_profile", None)
    account_id = getattr(profile, "account_id", None) if profile else None
    if not account_id:
        return []
    prefetched = getattr(getattr(profile, "account", None), "addresses", None)
    if prefetched is not None and hasattr(order.patient_profile.account, "_prefetched_objects_cache"):
        cache = order.patient_profile.account._prefetched_objects_cache
        if "addresses" in cache:
            return list(cache["addresses"])
    return list(PatientAddress.objects.filter(account_id=account_id).order_by("created_at"))


def usable_location_value(value: Any) -> str:
    raw = str(value or "").strip()
    if raw.lower() in _PLACEHOLDER_LOCATION_VALUES:
        return ""
    return raw


def _location_payload(*, city: str = "", state: str = "", pincode: str = "", country: str = "", source: str = "") -> dict[str, str]:
    return {
        "city": city,
        "state": state,
        "pincode": pincode,
        "country": country or "India",
        "source": source,
    }


def _clinic_address_for_order(order):
    consultation = getattr(order, "consultation", None)
    encounter = getattr(consultation, "encounter", None) if consultation else None
    clinic = getattr(encounter, "clinic", None) if encounter else None
    if clinic is None:
        return None
    try:
        return clinic.address
    except ObjectDoesNotExist:
        return None


def _lab_address_for_assignment(assignment):
    branch = getattr(assignment, "lab_branch", None)
    if branch is None:
        return None
    try:
        return branch.address
    except ObjectDoesNotExist:
        return None


def _single_home_service_pincode(assignment) -> str:
    branch = getattr(assignment, "lab_branch", None)
    if branch is None:
        return ""
    prefetched = getattr(branch, "_prefetched_objects_cache", {}).get("service_areas")
    if prefetched is not None:
        areas = [
            area
            for area in prefetched
            if getattr(area, "is_active", False) and getattr(area, "is_home_collection_available", False)
        ]
    else:
        from labs.models import BranchServiceArea

        areas = list(
            BranchServiceArea.objects.filter(
                branch=branch,
                is_active=True,
                is_home_collection_available=True,
            )
        )
    pincodes = [usable_location_value(area.pincode) for area in areas]
    pincodes = [pin for pin in pincodes if pin]
    unique = list(dict.fromkeys(pincodes))
    return unique[0] if len(unique) == 1 else ""


def address_defaults_for_assignment(assignment, booking_address: dict[str, Any] | None = None) -> dict[str, str]:
    """City/state/pincode defaults for Add address. Street is never included."""
    booking = booking_address or {}
    booking_city = usable_location_value(booking.get("city"))
    booking_state = usable_location_value(booking.get("state"))
    booking_pincode = usable_location_value(booking.get("pincode"))
    if booking_city or booking_state or booking_pincode:
        return _location_payload(
            city=booking_city,
            state=booking_state,
            pincode=booking_pincode,
            country=usable_location_value(booking.get("country")) or "India",
            source="booking",
        )

    clinic_address = _clinic_address_for_order(assignment.diagnostic_order)
    if clinic_address is not None:
        city = usable_location_value(getattr(clinic_address, "city", ""))
        state = usable_location_value(getattr(clinic_address, "state", ""))
        pincode = usable_location_value(getattr(clinic_address, "pincode", ""))
        if city and state and pincode:
            return _location_payload(
                city=city,
                state=state,
                pincode=pincode,
                country=usable_location_value(getattr(clinic_address, "country", "")) or "India",
                source="clinic",
            )

    lab_address = _lab_address_for_assignment(assignment)
    city = usable_location_value(getattr(lab_address, "city", "") if lab_address else "")
    state = usable_location_value(getattr(lab_address, "state", "") if lab_address else "")
    country = usable_location_value(getattr(lab_address, "country", "") if lab_address else "") or "India"
    pincode = _single_home_service_pincode(assignment)
    if city or state or pincode:
        return _location_payload(city=city, state=state, pincode=pincode, country=country, source="lab")
    return _location_payload(country="India", source="")


def booking_address_for_order(order) -> dict[str, Any] | None:
    meta = getattr(order, "operational_metadata", None) or {}
    booking = meta.get(BOOKING_ADDRESS_KEY) if isinstance(meta, dict) else None
    if isinstance(booking, dict) and format_patient_address(booking):
        booking = dict(booking)
        booking["address_type"] = normalize_address_type(booking.get("address_type"))
        booking["formatted"] = format_patient_address(booking)
        return booking

    collection = getattr(order, "collection_request", None)
    snapshot = getattr(collection, "address_snapshot", None) if collection is not None else None
    if isinstance(snapshot, dict) and format_patient_address(snapshot):
        payload = dict(snapshot)
        payload["address_type"] = normalize_address_type(payload.get("address_type"))
        payload["formatted"] = format_patient_address(payload)
        return payload

    addresses = list_patient_addresses_for_order(order)
    if not addresses:
        return None
    home = next((a for a in addresses if a.address_type == PatientAddress.HOME), None)
    chosen = home or addresses[0]
    payload = snapshot_from_patient_address(chosen)
    payload["formatted"] = format_patient_address(chosen)
    return payload


def _require_pending(assignment) -> None:
    if assignment.status != LabAssignmentStatus.PENDING:
        raise BookingAddressError(
            "Booking address can only be changed while the assignment is pending.",
            status_code=409,
        )


def _account_for_order(order):
    profile = getattr(order, "patient_profile", None)
    account = getattr(profile, "account", None) if profile else None
    if account is None:
        raise BookingAddressError("Patient account is missing for this order.")
    return account


def _get_owned_address(account, address_id) -> PatientAddress:
    try:
        return PatientAddress.objects.get(pk=address_id, account=account)
    except (PatientAddress.DoesNotExist, ValueError, TypeError) as exc:
        raise BookingAddressError("Saved address was not found for this patient.") from exc


def _validate_writable_fields(payload: dict[str, Any]) -> None:
    street = (payload.get("street") or payload.get("address_line_1") or "").strip()
    city = (payload.get("city") or "").strip()
    pincode = (payload.get("pincode") or "").strip()
    if not street:
        raise BookingAddressError("Street is required.")
    if not city:
        raise BookingAddressError("City is required.")
    if not pincode:
        raise BookingAddressError("Pincode is required.")


def save_booking_address(assignment, payload: dict[str, Any]) -> dict[str, Any]:
    """Create/select/update a PatientAddress and store the order booking snapshot."""
    _require_pending(assignment)
    order = assignment.diagnostic_order
    account = _account_for_order(order)
    address_id = payload.get("patient_address_id") or None
    street = (payload.get("street") or payload.get("address_line_1") or "").strip()

    with transaction.atomic():
        if address_id and not street:
            address = _get_owned_address(account, address_id)
        elif address_id:
            _validate_writable_fields(payload)
            address = _get_owned_address(account, address_id)
            address.address_type = normalize_address_type(payload.get("address_type") or address.address_type)
            address.street = street
            address.city = (payload.get("city") or "").strip()
            address.state = (payload.get("state") or "").strip()
            address.country = (payload.get("country") or "").strip() or address.country or "India"
            address.pincode = (payload.get("pincode") or "").strip()
            address.save(
                update_fields=["address_type", "street", "city", "state", "country", "pincode", "updated_at"]
            )
        else:
            _validate_writable_fields(payload)
            address = PatientAddress.objects.create(
                account=account,
                address_type=normalize_address_type(payload.get("address_type")),
                street=street,
                city=(payload.get("city") or "").strip(),
                state=(payload.get("state") or "").strip(),
                country=(payload.get("country") or "").strip() or "India",
                pincode=(payload.get("pincode") or "").strip(),
            )

        snapshot = snapshot_from_patient_address(address)
        area = (payload.get("area") or "").strip()
        landmark = (payload.get("landmark") or "").strip()
        if area:
            snapshot["area"] = area
        if landmark:
            snapshot["landmark"] = landmark
        meta = dict(order.operational_metadata or {})
        meta[BOOKING_ADDRESS_KEY] = snapshot
        order.operational_metadata = meta
        order.save(update_fields=["operational_metadata", "updated_at"])

    snapshot["formatted"] = format_patient_address(snapshot)
    return snapshot


def delete_booking_address(assignment, address_id) -> None:
    """Delete a saved PatientAddress and clear this order's booking snapshot when it matches."""
    _require_pending(assignment)
    order = assignment.diagnostic_order
    account = _account_for_order(order)
    try:
        address = PatientAddress.objects.get(pk=address_id, account=account)
    except (PatientAddress.DoesNotExist, ValueError, TypeError) as exc:
        raise BookingAddressError(
            "Saved address was not found for this patient.",
            status_code=404,
        ) from exc

    with transaction.atomic():
        address.delete()
        meta = dict(order.operational_metadata or {})
        booking = meta.get(BOOKING_ADDRESS_KEY)
        booking_id = ""
        if isinstance(booking, dict):
            booking_id = str(booking.get("patient_address_id") or "")
        if booking_id and booking_id == str(address_id):
            meta.pop(BOOKING_ADDRESS_KEY, None)
            order.operational_metadata = meta
            order.save(update_fields=["operational_metadata", "updated_at"])
