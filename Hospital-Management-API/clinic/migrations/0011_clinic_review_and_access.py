from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def backfill_operational_clinics(apps, schema_editor):
    Clinic = apps.get_model("clinic", "Clinic")
    ClinicAdminProfile = apps.get_model("clinic", "ClinicAdminProfile")
    verified_clinic_ids = ClinicAdminProfile.objects.filter(kya_verified=True).values_list(
        "clinic_id", flat=True
    )
    Clinic.objects.filter(id__in=verified_clinic_ids).update(
        status="approved",
        is_approved=True,
        access_status="active",
    )
    Clinic.objects.exclude(id__in=verified_clinic_ids).update(access_status="inactive")


def reverse_backfill(apps, schema_editor):
    Clinic = apps.get_model("clinic", "Clinic")
    Clinic.objects.all().update(access_status="inactive")


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("clinic", "0010_clinic_code"),
    ]

    operations = [
        migrations.AddField(
            model_name="clinic",
            name="reviewed_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="reviewed_clinics",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="clinic",
            name="reviewed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="clinic",
            name="access_status",
            field=models.CharField(
                choices=[("active", "Active"), ("inactive", "Inactive")],
                default="inactive",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="clinic",
            name="access_reason",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="clinic",
            name="access_changed_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="clinic_access_changes",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="clinic",
            name="access_changed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(backfill_operational_clinics, reverse_backfill),
    ]
