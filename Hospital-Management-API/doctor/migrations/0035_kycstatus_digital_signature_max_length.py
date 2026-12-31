import doctor.utils.uploads
from django.db import migrations, models


def backfill_missing_kyc_status(apps, schema_editor):
    Doctor = apps.get_model("doctor", "doctor")
    KYCStatus = apps.get_model("doctor", "KYCStatus")
    approved_doctors = Doctor.objects.filter(application_status="approved")
    for row in approved_doctors.iterator():
        if KYCStatus.objects.filter(doctor_id=row.id).exists():
            continue
        KYCStatus.objects.create(
            doctor_id=row.id,
            kya_verified=True,
            registration_status="approved",
            pan_status="approved",
            aadhar_status="approved",
        )


class Migration(migrations.Migration):

    dependencies = [
        ("doctor", "0034_doctor_onboarding_review"),
    ]

    operations = [
        migrations.AlterField(
            model_name="kycstatus",
            name="digital_signature",
            field=models.FileField(
                blank=True,
                max_length=255,
                null=True,
                upload_to=doctor.utils.uploads.digital_signature_upload_path,
            ),
        ),
        migrations.RunPython(backfill_missing_kyc_status, migrations.RunPython.noop),
    ]
