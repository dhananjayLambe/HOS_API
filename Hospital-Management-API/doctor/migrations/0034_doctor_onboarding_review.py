from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import doctor.models
import uuid


def backfill_existing_doctors(apps, schema_editor):
    Doctor = apps.get_model("doctor", "doctor")
    for row in Doctor.objects.select_related("user").all():
        user = row.user
        if user and user.is_active:
            row.application_status = "approved"
            row.account_access_status = "active"
            row.kyc_overall_status = "verified" if row.kyc_verified else "pending_review"
            if row.status != "rejected":
                row.status = "approved"
                row.is_approved = True
        else:
            row.application_status = "submitted"
            row.account_access_status = "blocked"
            row.kyc_overall_status = "pending_review"
        row.save(
            update_fields=[
                "application_status",
                "account_access_status",
                "kyc_overall_status",
                "status",
                "is_approved",
            ]
        )


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("doctor", "0033_rename_doctor_doct_doctor__consent_idx_doctor_doct_doctor__ca8f94_idx"),
    ]

    operations = [
        migrations.AddField(
            model_name="doctor",
            name="application_status",
            field=models.CharField(
                choices=[
                    ("draft", "Draft"),
                    ("submitted", "Submitted"),
                    ("correction_requested", "Correction requested"),
                    ("resubmitted", "Resubmitted"),
                    ("approved", "Approved"),
                    ("rejected", "Rejected"),
                ],
                db_index=True,
                default="approved",
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="doctor",
            name="kyc_overall_status",
            field=models.CharField(
                choices=[
                    ("incomplete", "Incomplete"),
                    ("pending_review", "Pending review"),
                    ("verified", "Verified"),
                    ("failed", "Failed"),
                ],
                db_index=True,
                default="verified",
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="doctor",
            name="account_access_status",
            field=models.CharField(
                choices=[
                    ("blocked", "Blocked"),
                    ("active", "Active"),
                    ("suspended", "Suspended"),
                    ("deactivated", "Deactivated"),
                ],
                db_index=True,
                default="active",
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="doctor",
            name="assigned_reviewer",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="assigned_doctor_applications",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="doctor",
            name="submitted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="doctor",
            name="correction_note",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="doctor",
            name="duplicate_warning",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="doctor",
            name="duplicate_details",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="doctor",
            name="sla_due_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name="DoctorDocumentVersion",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("kind", models.CharField(choices=[("pan", "PAN card"), ("aadhaar", "Aadhaar card"), ("registration", "Medical registration certificate"), ("education", "Education certificate")], max_length=32)),
                ("version", models.PositiveIntegerField(default=1)),
                ("file", models.FileField(upload_to=doctor.models.doctor_document_version_upload_path)),
                ("original_name", models.CharField(blank=True, default="", max_length=255)),
                ("content_type", models.CharField(blank=True, default="", max_length=128)),
                ("size_bytes", models.PositiveIntegerField(default=0)),
                ("sha256", models.CharField(blank=True, default="", max_length=64)),
                ("verification_status", models.CharField(choices=[("missing", "Missing"), ("uploaded", "Uploaded"), ("under_review", "Under review"), ("verified", "Verified"), ("rejected", "Rejected"), ("reupload_required", "Re-upload required")], default="uploaded", max_length=32)),
                ("rejection_reason", models.TextField(blank=True, null=True)),
                ("is_current", models.BooleanField(default=True)),
                ("uploaded_at", models.DateTimeField(auto_now_add=True)),
                ("doctor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="document_versions", to="doctor.doctor")),
                ("education", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="document_versions", to="doctor.education")),
            ],
            options={"ordering": ["kind", "-version"]},
        ),
        migrations.CreateModel(
            name="DoctorReviewNote",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("note", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("author", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="doctor_review_notes", to=settings.AUTH_USER_MODEL)),
                ("doctor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="review_notes", to="doctor.doctor")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="DoctorReviewEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("action", models.CharField(max_length=64)),
                ("details", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("doctor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="review_events", to="doctor.doctor")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="DoctorDocumentAccessLog",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("action", models.CharField(max_length=32)),
                ("kind", models.CharField(blank=True, default="", max_length=32)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("doctor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="document_access_logs", to="doctor.doctor")),
                ("document", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="access_logs", to="doctor.doctordocumentversion")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="DoctorDuplicateAlert",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("attempted_mobile", models.CharField(max_length=15)),
                ("match_fields", models.JSONField(default=list)),
                ("details", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("existing_doctor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="duplicate_alerts", to="doctor.doctor")),
            ],
        ),
        migrations.AddIndex(
            model_name="doctordocumentversion",
            index=models.Index(fields=["doctor", "kind", "is_current"], name="doc_docver_kind_cur_idx"),
        ),
        migrations.RunPython(backfill_existing_doctors, migrations.RunPython.noop),
    ]
