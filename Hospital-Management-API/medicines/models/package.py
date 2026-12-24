import uuid

from django.core.exceptions import ValidationError
from django.db import models

from .product import MedicineProduct


def _trim_or_none(value):
    if value is None:
        return None
    text = str(value).strip()
    return text or None


class MedicinePackage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        MedicineProduct,
        on_delete=models.CASCADE,
        related_name="packages",
    )
    package_type = models.CharField(max_length=50, blank=True, null=True)
    pack_qty = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
    )
    pack_unit = models.CharField(max_length=50, blank=True, null=True)
    pack_label = models.CharField(max_length=100, blank=True, null=True)
    mrp = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    hsn_code = models.CharField(max_length=20, blank=True, null=True)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_primary = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_primary", "pack_label"]
        indexes = [models.Index(fields=["product"])]

    def clean(self):
        if not self.product_id:
            raise ValidationError("Product is required.")
        self.package_type = _trim_or_none(self.package_type)
        self.pack_unit = _trim_or_none(self.pack_unit)
        self.pack_label = _trim_or_none(self.pack_label)
        self.hsn_code = _trim_or_none(self.hsn_code)
        if self.pack_qty is not None and self.pack_qty < 0:
            raise ValidationError("pack_qty cannot be negative.")
        if self.mrp is not None and self.mrp < 0:
            raise ValidationError("mrp cannot be negative.")
        if self.gst_rate is not None and (self.gst_rate < 0 or self.gst_rate > 100):
            raise ValidationError("gst_rate must be between 0 and 100.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.pack_label or f"Package for {self.product.brand_name}"


__all__ = ["MedicinePackage"]
