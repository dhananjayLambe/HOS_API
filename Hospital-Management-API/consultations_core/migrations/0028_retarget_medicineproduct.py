from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("consultations_core", "0027_clinicaltemplate_usage_count"),
        ("medicines", "0010_medicineproduct_strengthunitmaster"),
    ]

    operations = [
        migrations.AlterField(
            model_name="custommedicine",
            name="normalized_drug",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to="medicines.medicineproduct",
            ),
        ),
        migrations.AlterField(
            model_name="prescriptionline",
            name="drug",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                to="medicines.medicineproduct",
            ),
        ),
    ]
