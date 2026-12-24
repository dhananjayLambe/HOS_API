import uuid

from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector, SearchVectorField
from django.core.exceptions import ValidationError
from django.db import models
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


class FormulationMaster(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_formulation_lower")
        ]
        indexes = [models.Index(fields=["is_active"])]

    def clean(self):
        if not self.name:
            raise ValidationError("Formulation name required.")
        self.name = self.name.strip().lower()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Hard delete not allowed. Deactivate instead.")

    def __str__(self):
        return self.name


class StrengthUnitMaster(models.Model):
    """Catalog strength units (mg, mcg, %, IU). Not prescription dose units."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=20)
    symbol = models.CharField(max_length=20)
    name = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(Lower("code"), name="unique_strength_unit_code_lower")
        ]
        indexes = [models.Index(fields=["is_active"], name="medicines_su_is_acti_idx")]

    def clean(self):
        if not self.code:
            raise ValidationError("Strength unit code required.")
        if not self.symbol:
            raise ValidationError("Strength unit symbol required.")
        if not self.name:
            raise ValidationError("Strength unit name required.")
        self.code = self.code.strip().lower()
        self.symbol = self.symbol.strip()
        self.name = self.name.strip()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Hard delete not allowed. Deactivate instead.")

    def __str__(self):
        return self.symbol


class DoseUnitMaster(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_dose_unit_lower")
        ]
        indexes = [models.Index(fields=["is_active"])]

    def clean(self):
        if not self.name:
            raise ValidationError("Dose unit required.")
        self.name = self.name.strip().lower()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Hard delete not allowed.")

    def __str__(self):
        return self.name


class RouteMaster(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    search_vector = SearchVectorField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(Lower("name"), name="unique_route_lower")]
        indexes = [
            GinIndex(fields=["search_vector"]),
            models.Index(fields=["is_active"]),
        ]

    def clean(self):
        if not self.name:
            raise ValidationError("Route name required.")
        self.name = self.name.strip().lower()

    def save(self, *args, **kwargs):
        # UUID pk is set before first DB insert; use _state.adding, not self.pk, for create vs update.
        if not self._state.adding:
            old = type(self).objects.only("code").get(pk=self.pk)
            if old.code != self.code:
                raise ValidationError("Route code cannot be modified.")

        self.full_clean()
        super().save(*args, **kwargs)
        type(self).objects.filter(pk=self.pk).update(search_vector=SearchVector("name"))

    def delete(self, *args, **kwargs):
        raise ValidationError("Hard delete not allowed.")

    def __str__(self):
        return self.name


class FrequencyMaster(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    times_per_day = models.PositiveSmallIntegerField(null=True, blank=True)
    interval_hours = models.PositiveSmallIntegerField(null=True, blank=True)
    is_prn = models.BooleanField(default=False)
    is_stat = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    search_vector = SearchVectorField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_name"]
        indexes = [
            GinIndex(fields=["search_vector"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
        ]

    def clean(self):
        if not self.code or not self.display_name:
            raise ValidationError("Code and display name required.")
        if self.times_per_day and self.interval_hours:
            raise ValidationError("Use either times_per_day OR interval_hours.")

    def save(self, *args, **kwargs):
        if not self._state.adding:
            old = type(self).objects.only("code").get(pk=self.pk)
            if old.code != self.code:
                raise ValidationError("Frequency code cannot be modified.")

        self.full_clean()
        super().save(*args, **kwargs)
        type(self).objects.filter(pk=self.pk).update(
            search_vector=SearchVector("display_name")
        )

    def delete(self, *args, **kwargs):
        raise ValidationError("Hard delete not allowed.")

    def __str__(self):
        return self.display_name


__all__ = [
    "DoseUnitMaster",
    "FormulationMaster",
    "FrequencyMaster",
    "RouteMaster",
    "StrengthUnitMaster",
]
