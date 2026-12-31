from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Dict, List

from django.db import transaction
from openpyxl import load_workbook

from diagnostics_engine.models.catalog import DiagnosticServiceMaster
from diagnostics_engine.services.pricing_templates import constants as C
from diagnostics_engine.services.pricing_templates.excel_utils import (
    find_pricing_header_row,
    iter_table_rows,
    parse_bool,
    parse_decimal,
    parse_int,
    read_metadata_sheet,
    validate_import_metadata,
)
from diagnostics_engine.services.pricing_templates.validators import (
    validate_import_headers,
    validate_supported_pricing_row,
)
from labs.models import LabBranch
from labs.services.branch_service_pricing import active_pricing_row, apply_branch_service_pricing


class LabPricingImportStrictAbort(Exception):
    """First row failure in --strict mode; rolls back transaction."""

    def __init__(self, message: str, stats: ImportStats | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.stats = stats


@dataclass
class ImportStats:
    """Import counters: skipped = not offered (FALSE/blank gate); unchanged = TRUE row, DB already matched."""

    created: int = 0
    updated: int = 0
    skipped: int = 0
    unchanged: int = 0
    deactivated: int = 0
    failed: int = 0
    errors: List[str] = field(default_factory=list)


def _load_branch(meta: Dict[str, str], explicit_branch_code: str | None) -> LabBranch:
    code = (explicit_branch_code or meta.get("branch_code") or "").strip()
    if not code:
        raise ValueError("Metadata missing branch_code.")
    meta_code = (meta.get("branch_code") or "").strip()
    if explicit_branch_code and meta_code and explicit_branch_code != meta_code:
        raise ValueError(
            f"branch_code mismatch: metadata={meta_code!r}, argument={explicit_branch_code!r}"
        )
    try:
        return LabBranch.objects.select_related("organization").prefetch_related("address").get(
            branch_code=code,
            is_deleted=False,
        )
    except LabBranch.DoesNotExist as exc:
        raise ValueError(f"LabBranch not found for branch_code={code!r}") from exc


def _resolve_service(code: str) -> DiagnosticServiceMaster:
    return DiagnosticServiceMaster.objects.get(
        code=code,
        is_active=True,
        deleted_at__isnull=True,
    )


def _upsert_row(
    branch: LabBranch,
    svc: DiagnosticServiceMaster,
    *,
    selling_price: Decimal | None,
    cost_price: Decimal | None,
    report_hours: int | None,
    home_collection: bool | None,
    remarks: str,
    is_available: bool | None,
    dry_run: bool,
) -> str:
    """Create, update, version, or hide branch pricing from one workbook row."""
    outcome, _row, _history = apply_branch_service_pricing(
        branch,
        svc,
        selling_price=selling_price,
        cost_price=cost_price,
        report_delivery_hours=report_hours,
        home_collection_supported=home_collection,
        is_available=is_available,
        remarks=remarks,
        dry_run=dry_run,
    )
    if outcome == "skipped":
        return "unchanged" if active_pricing_row(branch, svc) is not None else "skipped"
    return outcome


def import_lab_pricing(
    path: Path,
    *,
    branch_code: str | None = None,
    dry_run: bool = False,
    strict: bool = False,
) -> ImportStats:
    stats = ImportStats()
    wb = load_workbook(filename=str(path), data_only=True)
    try:
        if C.METADATA_SHEET_NAME not in wb.sheetnames:
            raise ValueError(f"Missing sheet: {C.METADATA_SHEET_NAME!r}")
        if C.PRICING_SHEET_NAME not in wb.sheetnames:
            raise ValueError(f"Missing sheet: {C.PRICING_SHEET_NAME!r}")

        meta = read_metadata_sheet(wb[C.METADATA_SHEET_NAME])
        validate_import_metadata(meta)
        branch = _load_branch(meta, branch_code)

        ws_price = wb[C.PRICING_SHEET_NAME]
        header_row = find_pricing_header_row(ws_price)
        fieldnames, rows_iter = iter_table_rows(ws_price, header_row=header_row)
        validate_import_headers(fieldnames)

        def _row_fail(excel_row: int, message: str) -> None:
            stats.failed += 1
            stats.errors.append(f"Row {excel_row}: {message}")
            if strict:
                raise LabPricingImportStrictAbort(
                    f"Row {excel_row}: {message}", stats
                ) from None

        def _process() -> None:
            for excel_row, row in rows_iter:
                avail_raw = row.get("is_available")
                try:
                    availability = parse_bool(avail_raw) if avail_raw not in (None, "") else None
                except ValueError as exc:
                    _row_fail(excel_row, str(exc))
                    continue

                svc_code = str(row.get("service_code", "")).strip()
                if not svc_code:
                    _row_fail(excel_row, "Missing service_code")
                    continue

                try:
                    svc = _resolve_service(svc_code)
                except DiagnosticServiceMaster.DoesNotExist:
                    _row_fail(excel_row, f"Unknown service_code {svc_code!r}")
                    continue

                existing = active_pricing_row(branch, svc)

                if availability is False:
                    try:
                        outcome = _upsert_row(
                            branch,
                            svc,
                            selling_price=None,
                            cost_price=None,
                            report_hours=None,
                            home_collection=None,
                            remarks="",
                            is_available=False,
                            dry_run=dry_run,
                        )
                    except Exception as exc:
                        _row_fail(excel_row, str(exc))
                        continue
                    if outcome == "deactivated":
                        stats.deactivated += 1
                    elif outcome == "unchanged":
                        stats.unchanged += 1
                    else:
                        stats.skipped += 1
                    continue

                if availability is None and existing is None:
                    stats.skipped += 1
                    continue

                if availability is True or (
                    availability is None
                    and (row.get("selling_price") not in (None, "") or row.get("cost_price") not in (None, ""))
                ):
                    err = validate_supported_pricing_row(row)
                    if err:
                        _row_fail(excel_row, err)
                        continue
                elif availability is None:
                    stats.skipped += 1
                    continue

                sp = parse_decimal(row.get("selling_price"))
                cp = parse_decimal(row.get("cost_price"))
                if availability is True:
                    assert sp is not None and cp is not None

                tat_raw = row.get("report_delivery_hours")
                if tat_raw not in (None, ""):
                    report_hours = parse_int(tat_raw) or svc.tat_hours_default
                else:
                    report_hours = None if availability is None else svc.tat_hours_default

                hc_raw = row.get("home_collection_supported")
                if hc_raw not in (None, ""):
                    home_collection = bool(parse_bool(hc_raw))
                elif availability is None:
                    home_collection = None
                else:
                    home_collection = bool(svc.home_collection_possible)
                remarks = str(row.get("remarks") or "").strip()

                try:
                    outcome = _upsert_row(
                        branch,
                        svc,
                        selling_price=sp,
                        cost_price=cp,
                        report_hours=report_hours,
                        home_collection=home_collection,
                        remarks=remarks,
                        is_available=True if availability is True else None,
                        dry_run=dry_run,
                    )
                except Exception as exc:
                    _row_fail(excel_row, str(exc))
                    continue

                if outcome == "created":
                    stats.created += 1
                elif outcome == "updated":
                    stats.updated += 1
                elif outcome == "deactivated":
                    stats.deactivated += 1
                elif outcome == "skipped":
                    stats.skipped += 1
                else:
                    stats.unchanged += 1

        if dry_run:
            _process()
        else:
            with transaction.atomic():
                _process()

        return stats
    finally:
        wb.close()
