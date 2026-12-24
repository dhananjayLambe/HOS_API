import uuid

from django.db import migrations, models
from django.db.models.functions import Lower


STRENGTH_UNIT_SEEDS = (
    ("mg", "mg", "Milligram"),
    ("mcg", "mcg", "Microgram"),
    ("g", "g", "Gram"),
    ("kg", "kg", "Kilogram"),
    ("ml", "mL", "Millilitre"),
    ("l", "L", "Litre"),
    ("percent", "%", "Percent"),
    ("iu", "IU", "International Unit"),
    ("meq", "mEq", "Milliequivalent"),
)


def seed_strength_units(apps, schema_editor):
    StrengthUnitMaster = apps.get_model("medicines", "StrengthUnitMaster")
    existing = set(
        StrengthUnitMaster.objects.values_list("code", flat=True)
    )
    rows = [
        StrengthUnitMaster(code=code, symbol=symbol, name=name, is_active=True)
        for code, symbol, name in STRENGTH_UNIT_SEEDS
        if code not in existing
    ]
    if rows:
        StrengthUnitMaster.objects.bulk_create(rows)


def unseed_strength_units(apps, schema_editor):
    StrengthUnitMaster = apps.get_model("medicines", "StrengthUnitMaster")
    StrengthUnitMaster.objects.filter(
        code__in=[code for code, _symbol, _name in STRENGTH_UNIT_SEEDS]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("medicines", "0009_seed_autofill_route_and_dose_masters"),
    ]

    operations = [
        migrations.CreateModel(
            name="StrengthUnitMaster",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("code", models.CharField(max_length=20)),
                ("symbol", models.CharField(max_length=20)),
                ("name", models.CharField(max_length=50)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["code"],
            },
        ),
        migrations.AddIndex(
            model_name="strengthunitmaster",
            index=models.Index(fields=["is_active"], name="medicines_su_is_acti_idx"),
        ),
        migrations.AddConstraint(
            model_name="strengthunitmaster",
            constraint=models.UniqueConstraint(
                Lower("code"),
                name="unique_strength_unit_code_lower",
            ),
        ),
        migrations.RunPython(seed_strength_units, unseed_strength_units),
        migrations.RenameModel(old_name="DrugMaster", new_name="MedicineProduct"),
        migrations.RemoveIndex(
            model_name="medicineproduct",
            name="medicines_d_generic_288aa3_idx",
        ),
        migrations.RemoveIndex(
            model_name="medicineproduct",
            name="medicines_d_manufac_8e3abc_idx",
        ),
        migrations.RenameIndex(
            model_name="medicineproduct",
            new_name="medicines_m_search__f35a4a_gin",
            old_name="medicines_d_search__f353f2_gin",
        ),
        migrations.RenameIndex(
            model_name="medicineproduct",
            new_name="medicines_m_is_acti_f20098_idx",
            old_name="medicines_d_is_acti_8d5c17_idx",
        ),
        migrations.RenameIndex(
            model_name="medicineproduct",
            new_name="medicines_m_is_acti_8103ea_idx",
            old_name="medicines_d_is_acti_1ae5fc_idx",
        ),
        migrations.RemoveField(model_name="medicineproduct", name="composition"),
        migrations.RemoveField(model_name="medicineproduct", name="drug_type"),
        migrations.RemoveField(model_name="medicineproduct", name="generic_name"),
        migrations.RemoveField(model_name="medicineproduct", name="manufacturer"),
        migrations.RemoveField(model_name="medicineproduct", name="strength"),
        migrations.AddField(
            model_name="medicineproduct",
            name="strength_label",
            field=models.CharField(blank=True, max_length=100, null=True),
        ),
        migrations.AddField(
            model_name="medicineproduct",
            name="strength_value",
            field=models.DecimalField(
                blank=True, decimal_places=4, max_digits=12, null=True
            ),
        ),
        migrations.AddField(
            model_name="medicineproduct",
            name="strength_unit",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=models.SET_NULL,
                related_name="products",
                to="medicines.strengthunitmaster",
            ),
        ),
        migrations.AlterField(
            model_name="medicineproduct",
            name="formulation",
            field=models.ForeignKey(
                on_delete=models.PROTECT,
                related_name="products",
                to="medicines.formulationmaster",
            ),
        ),
        migrations.DeleteModel(name="DrugComposition"),
    ]
