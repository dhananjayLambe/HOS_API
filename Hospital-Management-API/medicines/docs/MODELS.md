---
owner: medicines-team
module: medicines
version: 1.1
last_updated: 2026-12-24
reviewed_by: —
status: draft
---

# Models — medicines

See [shared_docs](../../shared_docs/) for cross-app registries.

<!-- auto-generated:start -->
## Model reference (auto-generated from source)

### `MedicineProduct`

- **Source:** `medicines/models/product.py`
- **Fields:** `id`, `code`, `brand_name`, `composition_text`, `formulation`, `strength_label`, `strength_value`, `strength_unit`, `schedule_type`, `is_otc`, `prescription_required`, `is_common`, `is_active`, `search_vector`, `created_at`, `updated_at`

### `StrengthUnitMaster`

- **Source:** `medicines/models/masters.py`
- **Fields:** `id`, `code`, `symbol`, `name`, `is_active`, `created_at`, `updated_at`

### `FormulationMaster`

- **Source:** `medicines/models/masters.py`
- **Fields:** `id`, `name`, `is_active`, `created_at`, `updated_at`

### `DoseUnitMaster`

- **Source:** `medicines/models/masters.py`
- **Fields:** `id`, `name`, `is_active`, `created_at`, `updated_at`

### `RouteMaster`

- **Source:** `medicines/models/masters.py`
- **Fields:** `id`, `code`, `name`, `description`, `is_active`, `search_vector`, `created_at`, `updated_at`

### `FrequencyMaster`

- **Source:** `medicines/models/masters.py`
- **Fields:** `id`, `code`, `display_name`, `description`, `times_per_day`, `interval_hours`, `is_prn`, `is_stat`, `is_active`, `search_vector`, `created_at`, `updated_at`

<!-- auto-generated:end -->
