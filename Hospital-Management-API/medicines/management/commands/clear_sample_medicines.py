from django.core.management.base import BaseCommand
from django.db import transaction

from analytics.models import DiagnosisMedicineMap, DoctorMedicineUsage, PatientMedicineUsage
from consultations_core.models import PrescriptionLine
from medicines.models import MedicineProduct


class Command(BaseCommand):
    help = "Detach prescriptions from the current sample catalog and delete those medicine rows."

    def handle(self, *args, **options):
        product_ids = list(MedicineProduct.objects.values_list("id", flat=True))
        if not product_ids:
            self.stdout.write(self.style.SUCCESS("Catalog already empty."))
            return

        with transaction.atomic():
            detached = PrescriptionLine.objects.filter(drug_id__in=product_ids).update(drug=None)
            doctor_deleted, _ = DoctorMedicineUsage.objects.filter(drug_id__in=product_ids).delete()
            patient_deleted, _ = PatientMedicineUsage.objects.filter(drug_id__in=product_ids).delete()
            map_deleted, _ = DiagnosisMedicineMap.objects.filter(drug_id__in=product_ids).delete()
            deleted, _ = MedicineProduct.objects.filter(id__in=product_ids).delete()

        remaining = MedicineProduct.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                "Cleared sample catalog: "
                f"detached_lines={detached}, "
                f"doctor_usage={doctor_deleted}, "
                f"patient_usage={patient_deleted}, "
                f"diagnosis_map={map_deleted}, "
                f"deleted_rows={deleted}, "
                f"remaining_products={remaining}"
            )
        )
