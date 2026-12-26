# Generated manually for DoctorPolicyConsent audit records.

import uuid

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("doctor", "0031_doctor_public_id"),
    ]

    operations = [
        migrations.CreateModel(
            name="DoctorPolicyConsent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("consent_type", models.CharField(choices=[("terms", "Terms and Conditions"), ("data_processing", "Data storage and processing"), ("digital_signature", "Digital signature")], max_length=32)),
                ("policy_version", models.CharField(max_length=32)),
                ("accepted", models.BooleanField(default=True)),
                ("accepted_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("source", models.CharField(default="doctor_onboarding_phase1", max_length=64)),
                ("policy_text_hash", models.CharField(max_length=64)),
                ("doctor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="policy_consents", to="doctor.doctor")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="doctor_policy_consents", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddIndex(
            model_name="doctorpolicyconsent",
            index=models.Index(fields=["doctor", "consent_type"], name="doctor_doct_doctor__consent_idx"),
        ),
        migrations.AddConstraint(
            model_name="doctorpolicyconsent",
            constraint=models.UniqueConstraint(fields=("doctor", "consent_type", "policy_version", "source"), name="uniq_doctor_policy_consent_version_source"),
        ),
    ]
