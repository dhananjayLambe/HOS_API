from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("diagnostics_engine", "0024_diagnosticorder_booking_fields"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE diagnostics_engine_diagnosticorder
                    ALTER COLUMN booking_info_source SET DEFAULT 'not_provided';
                ALTER TABLE diagnostics_engine_diagnosticorder
                    ALTER COLUMN patient_agreed_to_booking SET DEFAULT false;
            """,
            reverse_sql="""
                ALTER TABLE diagnostics_engine_diagnosticorder
                    ALTER COLUMN booking_info_source DROP DEFAULT;
                ALTER TABLE diagnostics_engine_diagnosticorder
                    ALTER COLUMN patient_agreed_to_booking DROP DEFAULT;
            """,
        ),
    ]
