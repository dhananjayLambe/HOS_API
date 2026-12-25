import uuid

from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector, SearchVectorField
from django.core.exceptions import ValidationError
from django.db import models

from .masters import FormulationMaster, RouteMaster, StrengthUnitMaster
from .parties import Manufacturer, Marketer


class MedicineProduct(models.Model):
    """Canonical marketed medicine SKU (replaces DrugMaster)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True)
    brand_name = models.CharField(max_length=512, db_index=True)
    composition_text = models.TextField(
        blank=True,
        default="",
        help_text="Salt composition or OTC key ingredients, stored as catalog text.",
    )
    formulation = models.ForeignKey(
        FormulationMaster,
        on_delete=models.PROTECT,
        related_name="products",
    )
    strength_label = models.CharField(max_length=100, blank=True, null=True)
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
        related_name="products",
    )
    manufacturer = models.ForeignKey(
        Manufacturer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    marketer = models.ForeignKey(
        Marketer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    default_route = models.ForeignKey(
        RouteMaster,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="default_for_products",
    )
    schedule_type = models.CharField(max_length=20, blank=True, null=True)
    is_otc = models.BooleanField(default=False)
    prescription_required = models.BooleanField(
        default=False,
        help_text="True when the catalog row requires a prescription.",
    )
    is_common = models.BooleanField(
        default=False,
        db_index=True,
        help_text="High-volume / commonly prescribed; boosts global fallback ordering.",
    )
    is_active = models.BooleanField(default=True)
    search_vector = SearchVectorField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["brand_name"]
        indexes = [
            GinIndex(fields=["search_vector"]),
            GinIndex(
                fields=["brand_name"],
                name="medicines_m_brand_trgm_gin",
                opclasses=["gin_trgm_ops"],
            ),
            GinIndex(
                fields=["composition_text"],
                name="medicines_m_comp_trgm_gin",
                opclasses=["gin_trgm_ops"],
            ),
            models.Index(fields=["is_active", "brand_name"]),
            models.Index(fields=["is_active", "is_common", "brand_name"]),
            models.Index(fields=["is_active", "is_otc"]),
        ]

    def clean(self):
        if not self.brand_name:
            raise ValidationError("Brand name is required.")
        if not self.formulation:
            raise ValidationError("Formulation is required.")
        self.brand_name = self.brand_name.strip()
        if self.strength_label:
            self.strength_label = self.strength_label.strip()
        self.composition_text = (self.composition_text or "").strip()
        has_value = self.strength_value is not None
        has_unit = self.strength_unit_id is not None
        if has_value and not has_unit:
            raise ValidationError("strength_value requires strength_unit.")
        if has_unit and not has_value:
            raise ValidationError("strength_unit requires strength_value.")

    def save(self, *args, **kwargs):
        if not self._state.adding:
            old = type(self).objects.only("code").get(pk=self.pk)
            if old.code != self.code:
                raise ValidationError("Product code cannot be modified.")

        self.full_clean()
        super().save(*args, **kwargs)
        type(self).objects.filter(pk=self.pk).update(
            search_vector=(
                SearchVector("brand_name", weight="A")
                + SearchVector("composition_text", weight="B")
            )
        )

    def delete(self, *args, **kwargs):
        raise ValidationError("Hard delete not allowed.")

    def __str__(self):
        return f"{self.brand_name} {self.strength_label or ''}".strip()


__all__ = ["MedicineProduct"]
