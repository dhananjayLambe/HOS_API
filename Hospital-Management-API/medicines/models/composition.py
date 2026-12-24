import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower

from .masters import StrengthUnitMaster
from .parties import NamedCatalogMaster
from .product import MedicineProduct


class Ingredient(NamedCatalogMaster):
    class Meta(NamedCatalogMaster.Meta):
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_ingredient_name_lower")
        ]
        indexes = [models.Index(fields=["is_active"])]


class MedicineComposition(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        MedicineProduct,
        on_delete=models.CASCADE,
        related_name="compositions",
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="compositions",
    )
    strength_value = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
    )
    strength_unit = models.ForeignKey(
        StrengthUnitMaster,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="composition_strengths",
    )
    basis_value = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
    )
    basis_unit = models.ForeignKey(
        StrengthUnitMaster,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="composition_bases",
    )
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "ingredient__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "ingredient"],
                name="unique_ingredient_per_product",
            )
        ]
        indexes = [models.Index(fields=["product"])]

    def clean(self):
        has_strength_value = self.strength_value is not None
        has_strength_unit = self.strength_unit_id is not None
        if has_strength_value and not has_strength_unit:
            raise ValidationError("strength_value requires strength_unit.")
        if has_strength_unit and not has_strength_value:
            raise ValidationError("strength_unit requires strength_value.")
        if has_strength_value and self.strength_value <= 0:
            raise ValidationError("strength_value must be greater than zero.")

        has_basis_value = self.basis_value is not None
        has_basis_unit = self.basis_unit_id is not None
        if has_basis_value and not has_basis_unit:
            raise ValidationError("basis_value requires basis_unit.")
        if has_basis_unit and not has_basis_value:
            raise ValidationError("basis_unit requires basis_value.")
        if has_basis_value and self.basis_value <= 0:
            raise ValidationError("basis_value must be greater than zero.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ingredient} ({self.product.brand_name})"


__all__ = ["Ingredient", "MedicineComposition"]
