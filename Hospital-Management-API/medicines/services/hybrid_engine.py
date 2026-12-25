from __future__ import annotations

import time
import uuid
from typing import Any

from medicines.models import MedicineProduct
from medicines.services.autofill import build_autofill, load_master_cache
from medicines.services.cache import (
    HYBRID_SEARCH_TTL_SECONDS,
    HybridSuggestionEntry,
    get_cached_hybrid_suggestion_entries,
    get_cached_suggestions,
    hybrid_search_cache_key,
    hybrid_suggestion_cache_key,
    set_cached_hybrid_suggestion_entries,
    set_cached_suggestions,
)
from medicines.services.ranking import MedicineRanker
from medicines.services.search_engine import search_medicines
from medicines.services.suggestion_engine import MedicineSuggestionEngine
from shared.logging import LogModule, logger


def _display_name(drug: MedicineProduct) -> str:
    return f"{drug.brand_name} {drug.strength_label or ''}".strip()


def format_hybrid_result(drug: MedicineProduct, source: str, score: float) -> dict[str, Any]:
    formulation = drug.formulation
    if formulation:
        form_payload = {"id": str(formulation.id), "name": formulation.name}
        form_key = formulation.name
    else:
        form_payload = {"id": None, "name": "tablet"}
        form_key = "tablet"
    return {
        "id": str(drug.id),
        "display_name": _display_name(drug),
        "brand_name": drug.brand_name,
        "generic_name": drug.composition_text or None,
        "composition": drug.composition_text or None,
        "strength": drug.strength_label or "",
        "drug_type": form_key,
        "formulation": form_payload,
        "is_otc": drug.is_otc,
        "prescription_required": drug.prescription_required,
        "source": source,
        "score": round(float(score), 4),
    }


def _hydrate_drugs(drug_ids: set[uuid.UUID]) -> dict[uuid.UUID, MedicineProduct]:
    if not drug_ids:
        return {}
    qs = (
        MedicineProduct.objects.filter(id__in=drug_ids, is_active=True)
        .select_related("formulation")
        .prefetch_related("packages")
        .only(
            "id",
            "brand_name",
            "composition_text",
            "strength_label",
            "formulation",
            "is_otc",
            "prescription_required",
        )
    )
    return {d.id: d for d in qs}


def _rows_to_cache_entries(rows: list[dict]) -> list[HybridSuggestionEntry]:
    out: list[HybridSuggestionEntry] = []
    for r in rows:
        drug = r["drug"]
        out.append(
            {
                "drug_id": str(drug.id),
                "score": float(r["final_score"]),
                "dominant_signal": str(r["dominant_signal"]),
            }
        )
    return out


def _filter_entries_by_brand_q(
    entries: list[HybridSuggestionEntry],
    drugs_by_id: dict[uuid.UUID, MedicineProduct],
    q_norm: str,
) -> list[HybridSuggestionEntry]:
    if not q_norm:
        return entries
    out: list[HybridSuggestionEntry] = []
    for e in entries:
        try:
            did = uuid.UUID(e["drug_id"])
        except (ValueError, TypeError):
            continue
        d = drugs_by_id.get(did)
        if not d:
            continue
        bn = (d.brand_name or "").lower()
        if q_norm in bn:
            out.append(e)
    return out


def _resolve_source(search_norm: float, suggestion_norm: float, dominant_signal: str) -> str:
    if search_norm > suggestion_norm:
        return "search"
    return dominant_signal


def run_hybrid(
    *,
    doctor_id: uuid.UUID,
    patient_id: uuid.UUID | None,
    diagnosis_ids: list[uuid.UUID],
    symptom_ids: list[uuid.UUID],
    limit: int,
    q_raw: str | None,
) -> dict[str, Any]:
    t0 = time.monotonic()
    cap = min(max(int(limit), 1), 15)
    q_stripped = (q_raw or "").strip()
    q_norm = q_stripped.lower()

    diagnosis_ids_for_cache = sorted(str(x) for x in diagnosis_ids)
    patient_key = str(patient_id) if patient_id else "np"
    cache_key = hybrid_suggestion_cache_key(
        str(doctor_id),
        diagnosis_ids_for_cache,
        patient_key,
        cap,
    )

    if not q_norm:
        entries = get_cached_hybrid_suggestion_entries(cache_key)
        if entries is None:
            engine = MedicineSuggestionEngine(
                doctor_id=doctor_id,
                patient_id=patient_id,
                diagnosis_ids=diagnosis_ids,
                symptom_ids=symptom_ids,
                limit=cap,
            )
            rows = engine.run_ranked_rows()
            entries = _rows_to_cache_entries(rows)
            set_cached_hybrid_suggestion_entries(cache_key, entries)

        ids = set()
        for e in entries:
            try:
                ids.add(uuid.UUID(e["drug_id"]))
            except (ValueError, TypeError):
                continue
        drugs_by_id = _hydrate_drugs(ids)
        master_cache = load_master_cache()
        results: list[dict[str, Any]] = []
        for e in entries:
            try:
                did = uuid.UUID(e["drug_id"])
            except (ValueError, TypeError):
                continue
            drug = drugs_by_id.get(did)
            if not drug:
                continue
            sn = float(e["score"])
            dom = str(e["dominant_signal"])
            fs = MedicineRanker.hybrid_merge_score(0.0, sn)
            src = _resolve_source(0.0, sn, dom)
            row = format_hybrid_result(drug, src, fs)
            row["autofill"] = build_autofill(drug, master_cache=master_cache)
            results.append(row)

        results.sort(key=lambda r: r["score"], reverse=True)
        timing_ms = (time.monotonic() - t0) * 1000.0
        return {
            "results": results[:cap],
            "meta": {"mode": "suggestion", "timing_ms": round(timing_ms, 2)},
        }

    mode = "hybrid_light" if len(q_norm) <= 2 else "hybrid_strong"
    search_cache_key = hybrid_search_cache_key(q_norm, cap)
    cached_payload = get_cached_suggestions(search_cache_key)
    if isinstance(cached_payload, dict) and "results" in cached_payload:
        timing_ms = (time.monotonic() - t0) * 1000.0
        meta = dict(cached_payload.get("meta") or {})
        meta["mode"] = mode
        meta["timing_ms"] = round(timing_ms, 2)
        meta["cached"] = True
        return {"results": cached_payload["results"], "meta": meta}

    include_fts = mode == "hybrid_strong"
    try:
        search_hits = search_medicines(q_norm, include_fts=include_fts, limit=cap)
    except Exception:
        logger.exception(
            "Hybrid medicine search failed",
            module=LogModule.PRESCRIPTION,
            action="medicines.hybrid.search_failed",
        )
        search_hits = []

    drugs_by_id = _hydrate_drugs({drug.id for drug, _ in search_hits})
    master_cache = load_master_cache()
    results: list[dict[str, Any]] = []
    for drug, search_norm in search_hits[:cap]:
        hydrated = drugs_by_id.get(drug.id) or drug
        row = format_hybrid_result(hydrated, "search", float(search_norm))
        row["autofill"] = build_autofill(hydrated, master_cache=master_cache)
        results.append(row)

    timing_ms = (time.monotonic() - t0) * 1000.0
    payload = {
        "results": results,
        "meta": {"mode": mode, "timing_ms": round(timing_ms, 2)},
    }
    set_cached_suggestions(search_cache_key, payload, ttl_seconds=HYBRID_SEARCH_TTL_SECONDS)
    return payload
