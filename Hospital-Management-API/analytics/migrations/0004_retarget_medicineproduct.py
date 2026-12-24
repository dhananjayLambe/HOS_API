from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("analytics", "0003_rename_analytics_p_patient_0a1b2c_idx_analytics_p_patient_26d6cb_idx"),
        ("medicines", "0010_medicineproduct_strengthunitmaster"),
    ]

    operations = [
        migrations.AlterField(
            model_name="doctormedicineusage",
            name="drug",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                to="medicines.medicineproduct",
            ),
        ),
        migrations.AlterField(
            model_name="diagnosismedicinemap",
            name="drug",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                to="medicines.medicineproduct",
            ),
        ),
        migrations.AlterField(
            model_name="patientmedicineusage",
            name="drug",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                to="medicines.medicineproduct",
            ),
        ),
    ]
