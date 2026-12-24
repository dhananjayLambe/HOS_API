import uuid

from django.db import models

from .product import MedicineProduct


class MedicineClinicalProfile(models.Model):
    """Sparse catalog knowledge for a product (not prescription logic)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.OneToOneField(
        MedicineProduct,
        on_delete=models.CASCADE,
        related_name="clinical_profile",
    )
    therapeutic_class = models.CharField(max_length=255, blank=True)
    atc_code = models.CharField(max_length=20, blank=True)
    indications = models.TextField(blank=True)
    side_effects = models.TextField(blank=True)
    contraindications = models.TextField(blank=True)
    precautions = models.TextField(blank=True)
    storage_conditions = models.CharField(max_length=255, blank=True)
    is_narcotic = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        self.therapeutic_class = (self.therapeutic_class or "").strip()
        self.atc_code = (self.atc_code or "").strip()
        self.indications = (self.indications or "").strip()
        self.side_effects = (self.side_effects or "").strip()
        self.contraindications = (self.contraindications or "").strip()
        self.precautions = (self.precautions or "").strip()
        self.storage_conditions = (self.storage_conditions or "").strip()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Clinical profile for {self.product.brand_name}"


__all__ = ["MedicineClinicalProfile"]
