from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations, models


def seed_capsule_dose_unit(apps, schema_editor):
    DoseUnitMaster = apps.get_model("medicines", "DoseUnitMaster")
    for name in ("capsule", "spray"):
        DoseUnitMaster.objects.update_or_create(
            name=name,
            defaults={"is_active": True},
        )


def unseed_capsule_dose_unit(apps, schema_editor):
    DoseUnitMaster = apps.get_model("medicines", "DoseUnitMaster")
    DoseUnitMaster.objects.filter(name__in=["capsule", "spray"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("medicines", "0011_catalog_relationships"),
    ]

    operations = [
        TrigramExtension(),
        migrations.AlterField(
            model_name="medicineproduct",
            name="brand_name",
            field=models.CharField(db_index=True, max_length=512),
        ),
        migrations.AddField(
            model_name="medicineproduct",
            name="composition_text",
            field=models.TextField(
                blank=True,
                default="",
                help_text="Salt composition or OTC key ingredients, stored as catalog text.",
            ),
        ),
        migrations.AddField(
            model_name="medicineproduct",
            name="prescription_required",
            field=models.BooleanField(
                default=False,
                help_text="True when the catalog row requires a prescription.",
            ),
        ),
        migrations.AddIndex(
            model_name="medicineproduct",
            index=GinIndex(
                fields=["brand_name"],
                name="medicines_m_brand_trgm_gin",
                opclasses=["gin_trgm_ops"],
            ),
        ),
        migrations.AddIndex(
            model_name="medicineproduct",
            index=GinIndex(
                fields=["composition_text"],
                name="medicines_m_comp_trgm_gin",
                opclasses=["gin_trgm_ops"],
            ),
        ),
        migrations.AddIndex(
            model_name="medicineproduct",
            index=models.Index(fields=["is_active", "is_otc"], name="medicines_m_is_acti_otc_idx"),
        ),
        migrations.RunPython(seed_capsule_dose_unit, unseed_capsule_dose_unit),
    ]
