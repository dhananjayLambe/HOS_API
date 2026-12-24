from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from medicines.models import (
    FormulationMaster,
    Ingredient,
    Manufacturer,
    Marketer,
    MedicineClinicalProfile,
    MedicineComposition,
    MedicinePackage,
    MedicineProduct,
    RouteMaster,
    StrengthUnitMaster,
)


class StrengthUnitMasterTests(TestCase):
    def test_phase1_seed_includes_percent_and_ml(self):
        percent = StrengthUnitMaster.objects.get(code="percent")
        self.assertEqual(percent.symbol, "%")
        self.assertEqual(percent.name, "Percent")
        self.assertTrue(StrengthUnitMaster.objects.filter(code="ml").exists())
        self.assertTrue(StrengthUnitMaster.objects.filter(code="mg").exists())

    def test_code_is_lowercased(self):
        unit = StrengthUnitMaster.objects.create(code="IU-X", symbol="IUx", name="Test IU")
        self.assertEqual(unit.code, "iu-x")

    def test_hard_delete_forbidden(self):
        unit = StrengthUnitMaster.objects.get(code="mg")
        with self.assertRaises(ValidationError):
            unit.delete()


class MedicineProductTests(TestCase):
    def setUp(self):
        self.form = FormulationMaster.objects.create(name="tablet")
        self.mg = StrengthUnitMaster.objects.get(code="mg")

    def test_create_minimal_product(self):
        product = MedicineProduct.objects.create(
            code="P1",
            brand_name="1-AL Tablet",
            formulation=self.form,
        )
        self.assertEqual(str(product), "1-AL Tablet")
        self.assertTrue(product.is_active)

    def test_code_immutable(self):
        product = MedicineProduct.objects.create(
            code="P2",
            brand_name="Keep Code",
            formulation=self.form,
        )
        product.code = "P2-CHANGED"
        with self.assertRaises(ValidationError):
            product.save()

    def test_strength_value_requires_unit(self):
        with self.assertRaises(ValidationError):
            MedicineProduct.objects.create(
                code="P3",
                brand_name="Bad Strength",
                formulation=self.form,
                strength_value=500,
            )

    def test_strength_unit_requires_value(self):
        with self.assertRaises(ValidationError):
            MedicineProduct.objects.create(
                code="P4",
                brand_name="Bad Unit",
                formulation=self.form,
                strength_unit=self.mg,
            )

    def test_paired_strength_ok(self):
        product = MedicineProduct.objects.create(
            code="P5",
            brand_name="Dolo",
            formulation=self.form,
            strength_label="500 mg",
            strength_value=500,
            strength_unit=self.mg,
        )
        self.assertEqual(product.strength_label, "500 mg")

    def test_hard_delete_forbidden(self):
        product = MedicineProduct.objects.create(
            code="P6",
            brand_name="No Delete",
            formulation=self.form,
        )
        with self.assertRaises(ValidationError):
            product.delete()

    def test_manufacturer_and_marketer_may_differ(self):
        mfr = Manufacturer.objects.create(name="Glenmark Pharmaceuticals")
        mkt = Marketer.objects.create(name="FDC Limited")
        oral = RouteMaster.objects.get(code="oral")
        product = MedicineProduct.objects.create(
            code="P7",
            brand_name="1-AL",
            formulation=self.form,
            manufacturer=mfr,
            marketer=mkt,
            default_route=oral,
        )
        self.assertNotEqual(product.manufacturer_id, product.marketer_id)
        self.assertEqual(product.default_route.code, "oral")

    def test_manufacturer_queryset_delete_nulls_fk(self):
        mfr = Manufacturer.objects.create(name="Temp Mfr")
        product = MedicineProduct.objects.create(
            code="P8",
            brand_name="Set Null",
            formulation=self.form,
            manufacturer=mfr,
        )
        with self.assertRaises(ValidationError):
            mfr.delete()
        Manufacturer.objects.filter(pk=mfr.pk).delete()
        product.refresh_from_db()
        self.assertIsNone(product.manufacturer_id)


class NamedCatalogMasterTests(TestCase):
    def test_manufacturer_create_trim_and_casing(self):
        mfr = Manufacturer.objects.create(name="  Cipla Ltd  ")
        self.assertEqual(mfr.name, "Cipla Ltd")
        self.assertTrue(mfr.is_active)

    def test_manufacturer_case_insensitive_unique(self):
        Manufacturer.objects.create(name="Cipla Ltd")
        with self.assertRaises((ValidationError, IntegrityError)):
            with transaction.atomic():
                Manufacturer.objects.create(name="cipla ltd")

    def test_manufacturer_empty_name_rejected(self):
        with self.assertRaises(ValidationError):
            Manufacturer.objects.create(name="   ")

    def test_manufacturer_inactive_and_hard_delete_blocked(self):
        mfr = Manufacturer.objects.create(name="Inactive Mfr")
        mfr.is_active = False
        mfr.save()
        mfr.refresh_from_db()
        self.assertFalse(mfr.is_active)
        with self.assertRaises(ValidationError):
            mfr.delete()

    def test_marketer_same_rules(self):
        mkt = Marketer.objects.create(name="  FDC Limited  ")
        self.assertEqual(mkt.name, "FDC Limited")
        with self.assertRaises((ValidationError, IntegrityError)):
            with transaction.atomic():
                Marketer.objects.create(name="fdc limited")
        with self.assertRaises(ValidationError):
            mkt.delete()

    def test_ingredient_same_rules(self):
        ing = Ingredient.objects.create(name="  Levocetirizine  ")
        self.assertEqual(ing.name, "Levocetirizine")
        with self.assertRaises((ValidationError, IntegrityError)):
            with transaction.atomic():
                Ingredient.objects.create(name="levocetirizine")
        ing.is_active = False
        ing.save()
        with self.assertRaises(ValidationError):
            ing.delete()


class MedicineCompositionTests(TestCase):
    def setUp(self):
        self.form = FormulationMaster.objects.create(name="tablet")
        self.mg = StrengthUnitMaster.objects.get(code="mg")
        self.ml = StrengthUnitMaster.objects.get(code="ml")
        self.product = MedicineProduct.objects.create(
            code="COMP1",
            brand_name="Combo",
            formulation=self.form,
        )
        self.levo = Ingredient.objects.create(name="Levocetirizine")
        self.mont = Ingredient.objects.create(name="Montelukast")

    def test_single_salt(self):
        row = MedicineComposition.objects.create(
            product=self.product,
            ingredient=self.levo,
            strength_value=5,
            strength_unit=self.mg,
        )
        self.assertEqual(row.strength_value, 5)
        self.assertIsNone(row.basis_value)

    def test_combo_and_sort_order(self):
        MedicineComposition.objects.create(
            product=self.product,
            ingredient=self.mont,
            strength_value=10,
            strength_unit=self.mg,
            sort_order=1,
        )
        MedicineComposition.objects.create(
            product=self.product,
            ingredient=self.levo,
            strength_value=5,
            strength_unit=self.mg,
            sort_order=0,
        )
        ordered = list(self.product.compositions.all())
        self.assertEqual([c.ingredient.name for c in ordered], ["Levocetirizine", "Montelukast"])

    def test_liquid_strength_per_basis(self):
        syrup = FormulationMaster.objects.create(name="syrup")
        product = MedicineProduct.objects.create(
            code="COMP2",
            brand_name="Syrup",
            formulation=syrup,
        )
        row = MedicineComposition.objects.create(
            product=product,
            ingredient=self.levo,
            strength_value=2.5,
            strength_unit=self.mg,
            basis_value=5,
            basis_unit=self.ml,
        )
        self.assertEqual(row.strength_value, 2.5)
        self.assertEqual(row.basis_unit.code, "ml")

    def test_unknown_strength_allowed(self):
        row = MedicineComposition.objects.create(
            product=self.product,
            ingredient=self.levo,
        )
        self.assertIsNone(row.strength_value)
        self.assertIsNone(row.strength_unit_id)

    def test_duplicate_ingredient_rejected(self):
        MedicineComposition.objects.create(
            product=self.product,
            ingredient=self.levo,
            strength_value=5,
            strength_unit=self.mg,
        )
        with self.assertRaises((ValidationError, IntegrityError)):
            with transaction.atomic():
                MedicineComposition.objects.create(
                    product=self.product,
                    ingredient=self.levo,
                    strength_value=10,
                    strength_unit=self.mg,
                )

    def test_unpaired_strength_rejected(self):
        with self.assertRaises(ValidationError):
            MedicineComposition.objects.create(
                product=self.product,
                ingredient=self.levo,
                strength_value=5,
            )
        with self.assertRaises(ValidationError):
            MedicineComposition.objects.create(
                product=self.product,
                ingredient=self.mont,
                strength_unit=self.mg,
            )

    def test_unpaired_basis_rejected(self):
        with self.assertRaises(ValidationError):
            MedicineComposition.objects.create(
                product=self.product,
                ingredient=self.levo,
                basis_value=5,
            )

    def test_non_positive_values_rejected(self):
        with self.assertRaises(ValidationError):
            MedicineComposition.objects.create(
                product=self.product,
                ingredient=self.levo,
                strength_value=0,
                strength_unit=self.mg,
            )
        with self.assertRaises(ValidationError):
            MedicineComposition.objects.create(
                product=self.product,
                ingredient=self.mont,
                strength_value=5,
                strength_unit=self.mg,
                basis_value=-1,
                basis_unit=self.ml,
            )


class MedicinePackageTests(TestCase):
    def setUp(self):
        self.form = FormulationMaster.objects.create(name="tablet")
        self.product = MedicineProduct.objects.create(
            code="PKG1",
            brand_name="Pack Product",
            formulation=self.form,
        )

    def test_multiple_packs_without_unique_primary(self):
        a = MedicinePackage.objects.create(
            product=self.product,
            package_type="strip",
            pack_qty=10,
            pack_unit="tablet",
            pack_label="10's strip",
            mrp=45.50,
            hsn_code="3004",
            gst_rate=12,
            is_primary=True,
        )
        b = MedicinePackage.objects.create(
            product=self.product,
            package_type="bottle",
            pack_qty=100,
            pack_unit="ml",
            pack_label="100 ml",
            mrp=90,
            gst_rate=0,
            is_primary=True,
        )
        self.assertTrue(a.is_primary)
        self.assertTrue(b.is_primary)
        self.assertEqual(self.product.packages.count(), 2)

    def test_trim_and_validation(self):
        pkg = MedicinePackage.objects.create(
            product=self.product,
            package_type="  strip  ",
            hsn_code="  3004  ",
            pack_qty=0,
            mrp=0,
            gst_rate=100,
        )
        self.assertEqual(pkg.package_type, "strip")
        self.assertEqual(pkg.hsn_code, "3004")

    def test_negative_qty_and_mrp_rejected(self):
        with self.assertRaises(ValidationError):
            MedicinePackage.objects.create(product=self.product, pack_qty=-1)
        with self.assertRaises(ValidationError):
            MedicinePackage.objects.create(product=self.product, mrp=-0.01)

    def test_gst_rate_bounds(self):
        with self.assertRaises(ValidationError):
            MedicinePackage.objects.create(product=self.product, gst_rate=101)
        with self.assertRaises(ValidationError):
            MedicinePackage.objects.create(product=self.product, gst_rate=-1)


class MedicineClinicalProfileTests(TestCase):
    def setUp(self):
        self.form = FormulationMaster.objects.create(name="tablet")
        self.product = MedicineProduct.objects.create(
            code="CLIN1",
            brand_name="Clinical Product",
            formulation=self.form,
        )

    def test_one_profile_with_text_and_narcotic_flag(self):
        profile = MedicineClinicalProfile.objects.create(
            product=self.product,
            therapeutic_class="Antihistamine",
            atc_code="R06AE09",
            indications="Allergic rhinitis",
            side_effects="Drowsiness",
            contraindications="Severe renal impairment",
            precautions="Avoid alcohol",
            storage_conditions="Store below 30 C",
            is_narcotic=True,
        )
        self.assertTrue(profile.is_narcotic)
        self.assertEqual(self.product.clinical_profile.atc_code, "R06AE09")

    def test_duplicate_onetoone_rejected(self):
        MedicineClinicalProfile.objects.create(product=self.product, indications="First")
        with self.assertRaises((ValidationError, IntegrityError)):
            with transaction.atomic():
                MedicineClinicalProfile.objects.create(
                    product=self.product,
                    indications="Second",
                )
