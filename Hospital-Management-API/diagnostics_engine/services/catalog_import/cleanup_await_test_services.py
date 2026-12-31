"""Soft-remove leftover test services from the active diagnostic catalogue."""

from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from diagnostics_engine.models.catalog import DiagnosticCategory, DiagnosticServiceMaster


def _unused_leftover_categories(category_ids, *, excluding_service_ids):
    unused = []
    for category in DiagnosticCategory.objects.filter(
        id__in=category_ids,
        name__startswith="Cat ",
        deleted_at__isnull=True,
    ):
        remaining = category.services.filter(
            is_active=True,
            deleted_at__isnull=True,
        ).exclude(id__in=excluding_service_ids)
        if remaining.exists():
            continue
        unused.append(category)
    return unused


@dataclass
class LeftoverCleanupResult:
    services: int
    categories: int
    service_codes: list[str]


AwaitCleanupResult = LeftoverCleanupResult


def _active_leftover_services(*, name_regex: str | None = None, name: str | None = None):
    qs = DiagnosticServiceMaster.objects.filter(
        is_active=True,
        deleted_at__isnull=True,
        code__startswith="svc_",
    )
    if name_regex:
        qs = qs.filter(name__regex=name_regex)
    if name:
        qs = qs.filter(name=name)
    return qs.select_related("category")


def await_test_services_queryset():
    return _active_leftover_services(name_regex=r"^Await [0-9]+$")


def booking_test_services_queryset():
    return _active_leftover_services(name="Booking Test")


def perf_panel_test_services_queryset():
    return _active_leftover_services(name_regex=r"^Perf Panel [0-9]+$")


def _cleanup_services(queryset, *, dry_run: bool = False) -> LeftoverCleanupResult:
    services = list(queryset.order_by("name", "code"))
    service_ids = [row.id for row in services]
    category_ids = {row.category_id for row in services}
    unused_categories = _unused_leftover_categories(
        category_ids,
        excluding_service_ids=service_ids,
    )
    result = LeftoverCleanupResult(
        services=len(services),
        categories=len(unused_categories),
        service_codes=[row.code for row in services],
    )
    if dry_run or not services:
        return result

    now = timezone.now()
    with transaction.atomic():
        DiagnosticServiceMaster.objects.filter(id__in=service_ids).update(
            is_active=False,
            deleted_at=now,
            updated_at=now,
        )
        for category in unused_categories:
            category.is_active = False
            category.deleted_at = now
            category.save(update_fields=["is_active", "deleted_at", "updated_at"])
    return result


def cleanup_await_test_services(*, dry_run: bool = False) -> LeftoverCleanupResult:
    return _cleanup_services(await_test_services_queryset(), dry_run=dry_run)


def cleanup_booking_test_services(*, dry_run: bool = False) -> LeftoverCleanupResult:
    return _cleanup_services(booking_test_services_queryset(), dry_run=dry_run)


def cleanup_perf_panel_test_services(*, dry_run: bool = False) -> LeftoverCleanupResult:
    return _cleanup_services(perf_panel_test_services_queryset(), dry_run=dry_run)
