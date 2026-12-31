"""Soft-deactivate catalogue rows that are missing from the CSV master files."""

from __future__ import annotations

from pathlib import Path

from django.utils import timezone

from diagnostics_engine.models.catalog import (
    DiagnosticCategory,
    DiagnosticPackage,
    DiagnosticServiceMaster,
)
from diagnostics_engine.services.catalog_import.import_stats import ImportRunResult
from diagnostics_engine.services.catalog_import.utils import discover_csv_files, read_csv_rows
from shared.logging import LogModule, logger


def collect_service_codes(data_dir: Path) -> set[str]:
    codes: set[str] = set()
    for path in discover_csv_files(data_dir / "services"):
        for row in read_csv_rows(path):
            code = row.get("code")
            if code:
                codes.add(code)
    return codes


def collect_package_keys(data_dir: Path) -> set[tuple[str, int]]:
    keys: set[tuple[str, int]] = set()
    for path in discover_csv_files(data_dir / "packages"):
        for row in read_csv_rows(path):
            lineage = row.get("lineage_code")
            version_raw = row.get("version") or "1"
            if not lineage:
                continue
            try:
                version = int(version_raw)
            except ValueError:
                continue
            keys.add((lineage, version))
    return keys


def _deactivate_unused_categories(category_ids: set, *, dry_run: bool) -> int:
    deactivated = 0
    now = timezone.now()
    for category in DiagnosticCategory.objects.filter(
        id__in=category_ids,
        deleted_at__isnull=True,
    ):
        has_services = category.services.filter(is_active=True, deleted_at__isnull=True).exists()
        has_packages = category.packages.filter(is_active=True, deleted_at__isnull=True).exists()
        if has_services or has_packages:
            continue
        deactivated += 1
        if dry_run:
            continue
        category.is_active = False
        category.deleted_at = now
        category.save(update_fields=["is_active", "deleted_at", "updated_at"])
    return deactivated


def deactivate_services_missing_from_csv(
    *,
    data_dir: Path,
    dry_run: bool = False,
) -> ImportRunResult:
    result = ImportRunResult()
    master_codes = collect_service_codes(data_dir)
    if not master_codes:
        result.errors.append(f"No master service codes found under {data_dir / 'services'}")
        result.stats.failed += 1
        return result

    extras = list(
        DiagnosticServiceMaster.objects.filter(
            is_active=True,
            deleted_at__isnull=True,
        ).exclude(code__in=master_codes)
    )
    result.stats.deactivated = len(extras)
    for svc in extras:
        result.warnings.append(
            f"Extra service not in CSV master: {svc.code} ({svc.name})"
        )
    if dry_run or not extras:
        _deactivate_unused_categories({svc.category_id for svc in extras}, dry_run=True)
        return result

    now = timezone.now()
    DiagnosticServiceMaster.objects.filter(id__in=[svc.id for svc in extras]).update(
        is_active=False,
        deleted_at=now,
        updated_at=now,
    )
    _deactivate_unused_categories({svc.category_id for svc in extras}, dry_run=False)
    logger.info(
        "Deactivated diagnostic services missing from CSV master",
        module=LogModule.LABORATORY,
        action="diagnostics.catalog_import.services_deactivated",
        metadata={"count": len(extras)},
    )
    return result


def deactivate_packages_missing_from_csv(
    *,
    data_dir: Path,
    dry_run: bool = False,
) -> ImportRunResult:
    result = ImportRunResult()
    master_keys = collect_package_keys(data_dir)
    if not master_keys:
        result.errors.append(f"No master package keys found under {data_dir / 'packages'}")
        result.stats.failed += 1
        return result

    extras = []
    for pkg in DiagnosticPackage.objects.filter(is_active=True, deleted_at__isnull=True):
        if (pkg.lineage_code, pkg.version) not in master_keys:
            extras.append(pkg)
    result.stats.deactivated = len(extras)
    for pkg in extras:
        result.warnings.append(
            f"Extra package not in CSV master: {pkg.lineage_code} v{pkg.version} ({pkg.name})"
        )
    if dry_run or not extras:
        _deactivate_unused_categories({pkg.category_id for pkg in extras}, dry_run=True)
        return result

    now = timezone.now()
    DiagnosticPackage.objects.filter(id__in=[pkg.id for pkg in extras]).update(
        is_active=False,
        deleted_at=now,
        updated_at=now,
    )
    _deactivate_unused_categories({pkg.category_id for pkg in extras}, dry_run=False)
    logger.info(
        "Deactivated diagnostic packages missing from CSV master",
        module=LogModule.LABORATORY,
        action="diagnostics.catalog_import.packages_deactivated",
        metadata={"count": len(extras)},
    )
    return result
