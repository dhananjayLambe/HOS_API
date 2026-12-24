import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower


class NamedCatalogMaster(models.Model):
    """Shared identity for manufacturer / marketer / ingredient names."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def clean(self):
        if not self.name or not str(self.name).strip():
            raise ValidationError("Name is required.")
        self.name = str(self.name).strip()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Hard delete not allowed. Deactivate instead.")

    def __str__(self):
        return self.name


class Manufacturer(NamedCatalogMaster):
    class Meta(NamedCatalogMaster.Meta):
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_manufacturer_name_lower")
        ]
        indexes = [models.Index(fields=["is_active"])]


class Marketer(NamedCatalogMaster):
    class Meta(NamedCatalogMaster.Meta):
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_marketer_name_lower")
        ]
        indexes = [models.Index(fields=["is_active"])]


__all__ = ["Manufacturer", "Marketer"]
