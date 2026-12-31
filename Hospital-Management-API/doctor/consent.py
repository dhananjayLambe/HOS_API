"""Record versioned doctor policy consents during onboarding."""

from __future__ import annotations

from django.utils import timezone

from doctor.consent_policies import CONSENT_SOURCE, POLICY_VERSION, policy_text_hash
from doctor.models import DoctorPolicyConsent, doctor


def record_phase1_consents(doctor_obj: doctor) -> list[DoctorPolicyConsent]:
    """Create consent records only for accepted phase-1 boolean flags."""
    accepted_types: list[str] = []
    if doctor_obj.terms_and_conditions_acceptance:
        accepted_types.append("terms")
    if doctor_obj.consent_for_data_storage:
        accepted_types.append("data_processing")
    if doctor_obj.digital_signature_consent:
        accepted_types.append("digital_signature")

    records: list[DoctorPolicyConsent] = []
    accepted_at = timezone.now()
    for consent_type in accepted_types:
        record, _created = DoctorPolicyConsent.objects.get_or_create(
            doctor=doctor_obj,
            consent_type=consent_type,
            policy_version=POLICY_VERSION,
            source=CONSENT_SOURCE,
            defaults={
                "user": doctor_obj.user,
                "accepted": True,
                "accepted_at": accepted_at,
                "policy_text_hash": policy_text_hash(consent_type),
            },
        )
        records.append(record)
    return records
