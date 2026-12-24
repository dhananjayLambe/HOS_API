from decimal import Decimal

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


class Gate2OneAlCatalogTests(TestCase):
    """In-test fixtures for the four 1-AL SKUs (no Excel / importer)."""

    def setUp(self):
        self.tablet = FormulationMaster.objects.create(name="tablet")
        self.syrup = FormulationMaster.objects.create(name="syrup")
        self.mg = StrengthUnitMaster.objects.get(code="mg")
        self.ml = StrengthUnitMaster.objects.get(code="ml")
        self.oral = RouteMaster.objects.get(code="oral")
        self.mfr = Manufacturer.objects.create(name="FDC Limited")
        self.mkt = Marketer.objects.create(name="FDC Ltd")
        self.levo = Ingredient.objects.create(name="Levocetirizine")
        self.mont = Ingredient.objects.create(name="Montelukast")
        self.ambroxol = Ingredient.objects.create(name="Ambroxol")
        self.pcm = Ingredient.objects.create(name="Paracetamol")
        self.phenyl = Ingredient.objects.create(name="Phenylephrine")

    def _compose(self, product, ingredient, strength, *, basis=None, order=0):
        kwargs = {
            "product": product,
            "ingredient": ingredient,
            "strength_value": strength,
            "strength_unit": self.mg,
            "sort_order": order,
        }
        if basis is not None:
            kwargs["basis_value"] = basis
            kwargs["basis_unit"] = self.ml
        return MedicineComposition.objects.create(**kwargs)

    def test_1_al_tablet_single_salt(self):
        product = MedicineProduct.objects.create(
            code="1AL-TAB",
            brand_name="1-AL Tablet",
            formulation=self.tablet,
            strength_label="5 mg",
            strength_value=5,
            strength_unit=self.mg,
            manufacturer=self.mfr,
            marketer=self.mkt,
            default_route=self.oral,
        )
        self._compose(product, self.levo, 5)
        MedicinePackage.objects.create(
            product=product,
            package_type="strip",
            pack_qty=10,
            pack_unit="tablet",
            pack_label="10's",
            mrp=Decimal("32.50"),
            hsn_code="3004",
            gst_rate=12,
            is_primary=True,
        )
        MedicineClinicalProfile.objects.create(
            product=product,
            therapeutic_class="Antihistamine",
            indications="Allergic rhinitis",
            is_narcotic=False,
        )

        product.refresh_from_db()
        self.assertEqual(product.compositions.count(), 1)
        row = product.compositions.get()
        self.assertEqual(row.ingredient.name, "Levocetirizine")
        self.assertEqual(row.strength_value, Decimal("5.0000"))
        self.assertIsNone(row.basis_value)
        self.assertEqual(product.manufacturer.name, "FDC Limited")
        self.assertEqual(product.marketer.name, "FDC Ltd")
        self.assertEqual(product.default_route.code, "oral")
        self.assertEqual(product.packages.get().hsn_code, "3004")
        self.assertFalse(product.clinical_profile.is_narcotic)

    def test_1_al_m_tablet_combo(self):
        product = MedicineProduct.objects.create(
            code="1AL-M-TAB",
            brand_name="1-AL M Tablet",
            formulation=self.tablet,
            manufacturer=self.mfr,
            default_route=self.oral,
        )
        self._compose(product, self.levo, 5, order=0)
        self._compose(product, self.mont, 10, order=1)
        names = list(product.compositions.values_list("ingredient__name", flat=True))
        self.assertEqual(names, ["Levocetirizine", "Montelukast"])
        strengths = {
            c.ingredient.name: c.strength_value for c in product.compositions.all()
        }
        self.assertEqual(strengths["Levocetirizine"], Decimal("5.0000"))
        self.assertEqual(strengths["Montelukast"], Decimal("10.0000"))

    def test_1_al_m_syrup_per_volume(self):
        product = MedicineProduct.objects.create(
            code="1AL-M-SYR",
            brand_name="1-AL M Syrup",
            formulation=self.syrup,
            manufacturer=self.mfr,
            marketer=self.mkt,
            default_route=self.oral,
        )
        self._compose(product, self.levo, Decimal("2.5"), basis=5, order=0)
        self._compose(product, self.mont, 4, basis=5, order=1)
        MedicinePackage.objects.create(
            product=product,
            package_type="bottle",
            pack_qty=60,
            pack_unit="ml",
            pack_label="60 ml",
            mrp=Decimal("85.00"),
            is_primary=True,
        )

        rows = {c.ingredient.name: c for c in product.compositions.all()}
        self.assertEqual(rows["Levocetirizine"].strength_value, Decimal("2.5000"))
        self.assertEqual(rows["Levocetirizine"].basis_value, Decimal("5.0000"))
        self.assertEqual(rows["Levocetirizine"].basis_unit.code, "ml")
        self.assertEqual(rows["Montelukast"].strength_value, Decimal("4.0000"))
        self.assertEqual(rows["Montelukast"].basis_unit.code, "ml")
        self.assertEqual(product.packages.get().pack_unit, "ml")

    def test_1_al_total_tablet_four_salts(self):
        product = MedicineProduct.objects.create(
            code="1AL-TOTAL",
            brand_name="1-AL Total Tablet",
            formulation=self.tablet,
            manufacturer=self.mfr,
            default_route=self.oral,
        )
        self._compose(product, self.ambroxol, 60, order=0)
        self._compose(product, self.levo, Decimal("2.5"), order=1)
        self._compose(product, self.pcm, 500, order=2)
        self._compose(product, self.phenyl, 5, order=3)
        MedicineClinicalProfile.objects.create(
            product=product,
            therapeutic_class="Cough and cold",
            indications="Productive cough with allergy",
        )

        expected = {
            "Ambroxol": Decimal("60.0000"),
            "Levocetirizine": Decimal("2.5000"),
            "Paracetamol": Decimal("500.0000"),
            "Phenylephrine": Decimal("5.0000"),
        }
        actual = {
            c.ingredient.name: c.strength_value for c in product.compositions.all()
        }
        self.assertEqual(actual, expected)
        self.assertEqual(product.compositions.count(), 4)
        self.assertEqual(product.clinical_profile.therapeutic_class, "Cough and cold")
