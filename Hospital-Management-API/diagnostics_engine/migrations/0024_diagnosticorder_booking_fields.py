from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("diagnostics_engine", "0023_routing_patient_profile_fk"),
    ]

    operations = [
        migrations.AddField(
            model_name="diagnosticorder",
            name="booking_info_source",
            field=models.CharField(
                choices=[
                    ("not_provided", "Not provided"),
                    ("lab_admin", "Lab admin"),
                    ("whatsapp", "WhatsApp"),
                ],
                db_index=True,
                default="not_provided",
                help_text="How booking details were collected. Independent of order creation source.",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="diagnosticorder",
            name="patient_agreed_to_booking",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="diagnosticorder",
            name="patient_agreed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="diagnosticorder",
            name="patient_agreed_amount",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Collected selling amount the patient agreed to.",
                max_digits=12,
                null=True,
            ),
        ),
    ]
