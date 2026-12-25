import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.contrib.postgres.search import SearchVector
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from openpyxl import load_workbook

from medicines.models import FormulationMaster, MedicinePackage, MedicineProduct
from medicines.services.catalog_forms import (
    infer_strength_from_text,
    normalize_formulation,
    parse_pack_qty,
)

BATCH_SIZE = 1000


def _normalize_header(value):
    if value is None:
        return ""
    return str(value).strip().lower().replace(" ", "_")


def _cell(row, *keys):
    for key in keys:
        raw = row.get(key)
        if raw is None:
            continue
        text = str(raw).strip()
        if text and text.upper() != "#N/A":
            return text
    return ""


def _iter_rows_csv(path):
    last_error = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            with open(path, newline="", encoding=encoding) as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    yield {_normalize_header(k): (v or "").strip() for k, v in row.items()}
            return
        except UnicodeDecodeError as exc:
            last_error = exc
    raise CommandError(f"Could not decode CSV (tried utf-8, cp1252, latin-1): {last_error}")


def _iter_rows_xlsx(path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        rows = sheet.iter_rows(values_only=True)
        header = next(rows, None)
        if not header:
            return
        fieldnames = [_normalize_header(h) for h in header]
        for row in rows:
            if row is None:
                continue
            cells = list(row)
            if all(c is None or str(c).strip() == "" for c in cells):
                continue
            data = {}
            for key, val in zip(fieldnames, cells):
                if not key:
                    continue
                data[key] = "" if val is None else str(val).strip()
            yield data
    finally:
        workbook.close()


def iter_medicine_rows(file_path):
    path = Path(file_path)
    if not path.is_file():
        raise CommandError(f"File not found: {file_path}")
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        yield from _iter_rows_xlsx(path)
    elif suffix == ".xls":
        raise CommandError("Legacy .xls is not supported; save the sheet as .xlsx and retry.")
    else:
        yield from _iter_rows_csv(path)


def _prescription_required(row, *, is_otc: bool) -> bool:
    if is_otc:
        return False
    raw = _cell(row, "prescription_required").lower()
    if not raw:
        return True
    if "not" in raw or raw in {"no", "false", "0", "otc"}:
        return False
    return "prescription" in raw or raw in {"yes", "true", "1", "required"}


def _decimal_or_none(value):
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


class Command(BaseCommand):
    help = "Import medicines from a CSV or Excel (.xlsx) file. Upserts by Product_id / code."

    def add_arguments(self, parser):
        parser.add_argument("file_path", type=str)
        parser.add_argument(
            "--otc",
            action="store_true",
            help="Treat the file as the OTC catalog.",
        )

    def handle(self, *args, **options):
        file_path = options["file_path"]
        is_otc = bool(options["otc"])
        created = 0
        updated = 0
        skipped = 0
        duplicate_ids = []
        seen_codes = set()
        formulations = {
            form.name: form
            for form in FormulationMaster.objects.all()
        }

        batch = []
        for row in iter_medicine_rows(file_path):
            parsed = self._parse_row(row, is_otc=is_otc)
            if parsed is None:
                skipped += 1
                continue
            code = parsed["code"]
            if code in seen_codes:
                duplicate_ids.append(code)
                skipped += 1
                continue
            seen_codes.add(code)
            batch.append(parsed)
            if len(batch) >= BATCH_SIZE:
                c, u = self._flush_batch(batch, formulations)
                created += c
                updated += u
                batch = []
                self.stdout.write(f"Imported {created + updated} rows from {Path(file_path).name}...")

        if batch:
            c, u = self._flush_batch(batch, formulations)
            created += c
            updated += u

        MedicineProduct.objects.update(
            search_vector=(
                SearchVector("brand_name", weight="A")
                + SearchVector("composition_text", weight="B")
            )
        )

        if duplicate_ids:
            preview = ", ".join(duplicate_ids[:20])
            self.stdout.write(
                self.style.WARNING(
                    f"Skipped {len(duplicate_ids)} duplicate Product_id rows: {preview}"
                )
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"Import completed: {created} created, {updated} updated, {skipped} skipped"
            )
        )

    def _parse_row(self, row, *, is_otc: bool):
        code = _cell(row, "product_id", "code")[:50]
        brand_name = _cell(row, "name", "brand_name", "product_name")[:512]
        if not code or not brand_name:
            return None
        composition = _cell(row, "salt_composition", "key_ingredients", "composition")
        product_form = _cell(row, "product_form", "formulation", "medicine_type")
        package = _cell(row, "package")
        qty_raw = _cell(row, "qty")
        pack_label = _cell(row, "packaging_detail", "packaging detail")[:100]
        formulation_name = normalize_formulation(
            product_form,
            brand_name=brand_name,
            package=package,
            qty=qty_raw,
        )
        strength = infer_strength_from_text(brand_name, composition)
        pack_qty, pack_unit = parse_pack_qty(qty_raw)
        return {
            "code": code,
            "brand_name": brand_name,
            "composition_text": composition,
            "formulation_name": formulation_name,
            "strength_label": strength or None,
            "is_otc": is_otc,
            "prescription_required": _prescription_required(row, is_otc=is_otc),
            "package_type": package[:50] if package else None,
            "pack_qty": _decimal_or_none(pack_qty),
            "pack_unit": pack_unit,
            "pack_label": pack_label or None,
        }

    def _formulation(self, name, cache):
        key = (name or "other").strip().lower() or "other"
        form = cache.get(key)
        if form is None:
            form, _ = FormulationMaster.objects.get_or_create(name=key)
            cache[key] = form
        return form

    def _flush_batch(self, batch, formulations):
        codes = [row["code"] for row in batch]
        existing = {
            product.code: product
            for product in MedicineProduct.objects.filter(code__in=codes)
        }
        to_create = []
        to_update = []
        for row in batch:
            formulation = self._formulation(row["formulation_name"], formulations)
            current = existing.get(row["code"])
            if current is None:
                to_create.append(
                    MedicineProduct(
                        code=row["code"],
                        brand_name=row["brand_name"],
                        composition_text=row["composition_text"],
                        formulation=formulation,
                        strength_label=row["strength_label"],
                        is_otc=row["is_otc"],
                        prescription_required=row["prescription_required"],
                        is_active=True,
                    )
                )
            else:
                current.brand_name = row["brand_name"]
                current.composition_text = row["composition_text"]
                current.formulation = formulation
                current.strength_label = row["strength_label"]
                current.is_otc = row["is_otc"]
                current.prescription_required = row["prescription_required"]
                current.is_active = True
                to_update.append(current)

        with transaction.atomic():
            if to_create:
                MedicineProduct.objects.bulk_create(to_create, batch_size=BATCH_SIZE)
            if to_update:
                MedicineProduct.objects.bulk_update(
                    to_update,
                    [
                        "brand_name",
                        "composition_text",
                        "formulation",
                        "strength_label",
                        "is_otc",
                        "prescription_required",
                        "is_active",
                    ],
                    batch_size=BATCH_SIZE,
                )
            products = {
                product.code: product
                for product in MedicineProduct.objects.filter(code__in=codes)
            }
            self._upsert_packages(batch, products)
        return len(to_create), len(to_update)

    def _upsert_packages(self, batch, products):
        product_ids = [products[row["code"]].id for row in batch if row["code"] in products]
        existing = {
            package.product_id: package
            for package in MedicinePackage.objects.filter(product_id__in=product_ids, is_primary=True)
        }
        to_create = []
        to_update = []
        for row in batch:
            product = products.get(row["code"])
            if product is None:
                continue
            if not any([row["package_type"], row["pack_qty"], row["pack_unit"], row["pack_label"]]):
                continue
            current = existing.get(product.id)
            if current is None:
                to_create.append(
                    MedicinePackage(
                        product=product,
                        package_type=row["package_type"],
                        pack_qty=row["pack_qty"],
                        pack_unit=row["pack_unit"],
                        pack_label=row["pack_label"],
                        is_primary=True,
                    )
                )
            else:
                current.package_type = row["package_type"]
                current.pack_qty = row["pack_qty"]
                current.pack_unit = row["pack_unit"]
                current.pack_label = row["pack_label"]
                to_update.append(current)
        if to_create:
            MedicinePackage.objects.bulk_create(to_create, batch_size=BATCH_SIZE)
        if to_update:
            MedicinePackage.objects.bulk_update(
                to_update,
                ["package_type", "pack_qty", "pack_unit", "pack_label"],
                batch_size=BATCH_SIZE,
            )
