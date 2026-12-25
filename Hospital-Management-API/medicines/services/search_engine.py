from __future__ import annotations

"""
Google-like medicine typeahead: prefix first, then stem + edit-distance fallback.

Exact prefix hits return immediately when they fill the cap. Short prefixes such
as ``cro`` rank those hits by closeness to the typed query: exact brand, first
token match, then catalog frequency of the brand token. Typo queries such as
``crocn`` collect a 3-letter stem with indexed ILIKE, then rank in Python.
Transpositions and extra letters such as ``oitnment`` try nearby spellings with
bounded contains lookups, then rank against any brand or salt token. Full
trigram sorts over the catalog are skipped so typeahead stays inside the latency
budget. Candidate rows are not package-prefetched.
"""

import re

from django.db import connection
from django.db.models import QuerySet

from medicines.models import MedicineProduct
from medicines.services.ranking import MedicineRanker

MAX_CANDIDATES = 50
FUZZY_MIN_QUERY_LEN = 3
STEM_LEN = 3
MAX_EDIT_DISTANCE = 2
VARIANT_MIN_QUERY_LEN = 4
VARIANT_FETCH_LIMIT = 40
_TOKEN_RE = re.compile(r"[a-z0-9]+")

_ONLY_FIELDS = (
    "id",
    "brand_name",
    "composition_text",
    "strength_label",
    "formulation",
    "is_common",
    "is_otc",
    "prescription_required",
    "search_vector",
)


def _first_token(value: str) -> str:
    text = (value or "").strip().lower()
    if not text:
        return ""
    token = text.replace("|", " ").split()[0]
    return token.split("(")[0].strip(" ,;/")


def _tokens(value: str) -> list[str]:
    return _TOKEN_RE.findall((value or "").lower())


def _token_query_edits(q: str, token: str) -> int:
    """Distance from the typed query to a token or a prefix of that token."""
    if not q or not token:
        return 99
    if token.startswith(q):
        return 0
    max_edits = _max_edits(q)
    best = 99
    if abs(len(token) - len(q)) <= max_edits + 1:
        best = _edit_distance(q, token)
        if best <= max_edits:
            return best
    if len(token) <= len(q):
        return best
    lo = max(1, len(q) - max_edits)
    hi = min(len(token), len(q) + max_edits)
    for n in range(lo, hi + 1):
        if n == len(token):
            continue
        distance = _edit_distance(q, token[:n])
        if distance < best:
            best = distance
            if best == 0:
                return 0
    return best


def _best_token_edits(q: str, text: str) -> int:
    best = 99
    for token in _tokens(text):
        distance = _token_query_edits(q, token)
        if distance < best:
            best = distance
            if best == 0:
                break
    return best


def _best_full_token_edits(q: str, text: str) -> int:
    best = 99
    max_edits = _max_edits(q)
    for token in _tokens(text):
        if abs(len(token) - len(q)) > max_edits + 1:
            continue
        distance = _edit_distance(q, token)
        if distance < best:
            best = distance
            if best == 0:
                break
    return best


def _best_common_prefix(q: str, text: str) -> int:
    best = 0
    for token in _tokens(text):
        n = 0
        for left, right in zip(q, token):
            if left != right:
                break
            n += 1
        if n > best:
            best = n
    return best


def _edit_distance(left: str, right: str) -> int:
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)
    if abs(len(left) - len(right)) > MAX_EDIT_DISTANCE + 1:
        return MAX_EDIT_DISTANCE + 2
    prev2 = None
    prev = list(range(len(right) + 1))
    for i, ca in enumerate(left, 1):
        cur = [i]
        row_min = i
        for j, cb in enumerate(right, 1):
            ins = cur[j - 1] + 1
            delete = prev[j] + 1
            sub = prev[j - 1] + (ca != cb)
            val = ins if ins < delete else delete
            if sub < val:
                val = sub
            if (
                prev2 is not None
                and i > 1
                and j > 1
                and ca == right[j - 2]
                and left[i - 2] == cb
            ):
                transposed = prev2[j - 2] + 1
                if transposed < val:
                    val = transposed
            cur.append(val)
            if val < row_min:
                row_min = val
        if row_min > MAX_EDIT_DISTANCE + 1:
            return row_min
        prev2 = prev
        prev = cur
    return prev[-1]


def _max_edits(q: str) -> int:
    if len(q) <= 4:
        return 1
    if len(q) <= 8:
        return 2
    return 2


def _raw_search_score(
    drug: MedicineProduct,
    q: str,
    fts_rank: float = 0.0,
    fuzzy_sim: float = 0.0,
) -> int:
    bn = (drug.brand_name or "").lower()
    composition = (getattr(drug, "composition_text", None) or "").lower()
    brand_token = _first_token(bn)
    salt_token = _first_token(composition)
    raw = 0
    if bn == q:
        raw = 120
    elif bn.startswith(q):
        raw = 100
    elif brand_token.startswith(q):
        raw = 95
    elif q in bn:
        raw = 60
    elif composition.startswith(q) or q in composition:
        raw = 50
    else:
        max_edits = _max_edits(q)
        brand_full = min(
            _edit_distance(q, brand_token) if brand_token else 99,
            _best_full_token_edits(q, bn),
        )
        salt_full = min(
            _edit_distance(q, salt_token) if salt_token else 99,
            _best_full_token_edits(q, composition),
        )
        brand_prefix = _best_token_edits(q, bn)
        salt_prefix = _best_token_edits(q, composition)
        if brand_full <= max_edits:
            raw = 80 - (brand_full * 8)
        elif brand_prefix <= max_edits:
            raw = 70 - (brand_prefix * 8)
        elif salt_full <= max_edits:
            raw = 48 - (salt_full * 8)
        elif salt_prefix <= max_edits:
            raw = 40 - (salt_prefix * 8)
        elif fuzzy_sim >= 0.3:
            raw = 35 + int(25 * min(1.0, fuzzy_sim))
        elif fts_rank and fts_rank > 0:
            raw = min(60, int(60 * min(1.0, float(fts_rank))))
    if drug.is_common:
        raw += 20
    return raw


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _base_qs() -> QuerySet[MedicineProduct]:
    return (
        MedicineProduct.objects.filter(is_active=True)
        .select_related("formulation")
        .only(*_ONLY_FIELDS)
    )


def _ilike(qs: QuerySet[MedicineProduct], field: str, pattern: str) -> QuerySet[MedicineProduct]:
    table = MedicineProduct._meta.db_table
    return qs.extra(
        where=[f'"{table}"."{field}" ILIKE %s ESCAPE %s'],
        params=[pattern, "\\"],
    )


def _candidate_values(field: str, pattern: str, limit: int | None = None) -> list[tuple]:
    table = MedicineProduct._meta.db_table
    sql = (
        f'SELECT id, brand_name, composition_text, is_common '
        f'FROM "{table}" '
        f'WHERE is_active AND "{field}" ILIKE %s ESCAPE %s'
    )
    params: list = [pattern, "\\"]
    if limit is not None:
        sql += " LIMIT %s"
        params.append(int(limit))
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return list(cursor.fetchall())


def _score_values(brand_name: str, composition_text: str, is_common: bool, q: str) -> int:
    dummy = MedicineProduct(
        brand_name=brand_name or "",
        composition_text=composition_text or "",
        is_common=bool(is_common),
    )
    return _raw_search_score(dummy, q)


def _rank_value_rows(rows: list[tuple], q: str, cap: int, seen: set) -> list:
    scored: list[tuple[int, int, str, object]] = []
    max_edits = _max_edits(q)
    for drug_id, brand_name, composition_text, is_common in rows:
        if drug_id in seen:
            continue
        brand_token = _first_token(brand_name or "")
        salt_token = _first_token(composition_text or "")
        bn = (brand_name or "").lower()
        composition = (composition_text or "").lower()
        keep = (
            bn.startswith(q)
            or q in bn
            or composition.startswith(q)
            or q in composition
            or (brand_token and _edit_distance(q, brand_token) <= max_edits)
            or (salt_token and _edit_distance(q, salt_token) <= max_edits)
            or _best_token_edits(q, bn) <= max_edits
            or _best_token_edits(q, composition) <= max_edits
        )
        if not keep:
            continue
        scored.append(
            (
                _score_values(brand_name or "", composition_text or "", bool(is_common), q),
                _best_common_prefix(q, f"{bn} {composition}"),
                bn,
                drug_id,
            )
        )
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
    picked = []
    for _, _, _, drug_id in scored:
        if drug_id in seen:
            continue
        seen.add(drug_id)
        picked.append(drug_id)
        if len(picked) >= cap:
            break
    return picked


def _hydrate(ids: list) -> list[MedicineProduct]:
    if not ids:
        return []
    by_id = {drug.id: drug for drug in _base_qs().filter(id__in=ids)}
    return [by_id[drug_id] for drug_id in ids if drug_id in by_id]


def _hits_in_order(
    candidates: list[MedicineProduct], q: str
) -> list[tuple[MedicineProduct, float]]:
    return [
        (drug, MedicineRanker.search_norm_from_raw(_raw_search_score(drug, q)))
        for drug in candidates
    ]


def _ranked_prefix_ids(q: str, escaped: str, cap: int) -> list:
    """
    Rank brand-prefix hits by closeness to the typed query.

    Alphabetical LIMIT hid common completions such as Crocin behind earlier
    ``cro*`` brands. Frequency of the first brand token surfaces the closer,
    better-represented completion while the prefix scan stays indexed.
    One-character prefixes keep alphabetical LIMIT so typeahead stays fast.
    """
    if len(q) < 2:
        return list(
            _ilike(_base_qs(), "brand_name", f"{escaped}%")
            .order_by("brand_name")
            .values_list("id", flat=True)[:cap]
        )

    table = MedicineProduct._meta.db_table
    sql = (
        f'WITH prefix AS ('
        f'  SELECT id, brand_name, is_common, '
        f'         lower(split_part(brand_name, \' \', 1)) AS token '
        f'  FROM "{table}" '
        f'  WHERE is_active AND brand_name ILIKE %s ESCAPE %s'
        f'), freq AS ('
        f'  SELECT token, COUNT(*) AS n FROM prefix GROUP BY token'
        f') '
        f'SELECT p.id '
        f'FROM prefix p '
        f'JOIN freq f ON f.token = p.token '
        f'ORDER BY '
        f'  (lower(p.brand_name) = %s) DESC, '
        f'  (p.token = %s) DESC, '
        f'  (p.token LIKE %s) DESC, '
        f'  p.is_common DESC, '
        f'  f.n DESC, '
        f'  p.brand_name '
        f'LIMIT %s'
    )
    with connection.cursor() as cursor:
        cursor.execute(
            sql,
            [f"{escaped}%", "\\", q, q, f"{escaped}%", cap],
        )
        return [row[0] for row in cursor.fetchall()]


def search_medicines(
    q: str,
    *,
    include_fts: bool,
    limit: int | None = None,
) -> list[tuple[MedicineProduct, float]]:
    """
    Returns (drug, search_norm). Prefix hits keep closeness order; later
    fallback hits are sorted by search_norm descending.
    q must already be strip().lower().
    """
    del include_fts  # Prefix/stem ranking replaces FTS on the typeahead path.
    if not q:
        return []

    cap = MAX_CANDIDATES if limit is None else min(max(int(limit), 1), MAX_CANDIDATES)
    escaped = _escape_like(q)
    seen: set = set()
    ordered_ids: list = []

    prefix_ids = _ranked_prefix_ids(q, escaped, cap)
    for drug_id in prefix_ids:
        seen.add(drug_id)
        ordered_ids.append(drug_id)
    if len(ordered_ids) >= cap:
        return _hits_in_order(_hydrate(ordered_ids), q)

    if len(q) < FUZZY_MIN_QUERY_LEN:
        extra = _rank_value_rows(
            _candidate_values("brand_name", f"%{escaped}%"),
            q,
            cap - len(ordered_ids),
            seen,
        )
        ordered_ids.extend(extra)
        return _rank(_hydrate(ordered_ids), q)

    extra = _rank_value_rows(
        _candidate_values("brand_name", f"%{escaped}%"),
        q,
        cap - len(ordered_ids),
        seen,
    )
    ordered_ids.extend(extra)

    if len(ordered_ids) < cap:
        extra = _rank_value_rows(
            _candidate_values("composition_text", f"{escaped}%"),
            q,
            cap - len(ordered_ids),
            seen,
        )
        ordered_ids.extend(extra)

    stem = _escape_like(q[:STEM_LEN])
    if len(ordered_ids) < cap and len(q) > STEM_LEN:
        extra = _rank_value_rows(
            _candidate_values("brand_name", f"{stem}%"),
            q,
            cap - len(ordered_ids),
            seen,
        )
        ordered_ids.extend(extra)

    if len(ordered_ids) < cap and len(q) > STEM_LEN:
        salt_stem = _escape_like(q[: max(STEM_LEN, min(4, len(q) - 1))])
        extra = _rank_value_rows(
            _candidate_values("composition_text", f"{salt_stem}%"),
            q,
            cap - len(ordered_ids),
            seen,
        )
        ordered_ids.extend(extra)
        if len(ordered_ids) < cap and salt_stem != stem:
            extra = _rank_value_rows(
                _candidate_values("composition_text", f"{stem}%"),
                q,
                cap - len(ordered_ids),
                seen,
            )
            ordered_ids.extend(extra)

    if len(ordered_ids) < cap and len(q) >= VARIANT_MIN_QUERY_LEN:
        extra = _typo_variant_ids(q, cap - len(ordered_ids), seen)
        ordered_ids.extend(extra)

    return _rank(_hydrate(ordered_ids), q)


def _typo_variants(q: str) -> list[str]:
    """Nearby spellings for one transposition or one extra typed letter."""
    seen = {q}
    variants: list[str] = []
    for i in range(len(q) - 1):
        swapped = q[:i] + q[i + 1] + q[i] + q[i + 2 :]
        if len(swapped) >= VARIANT_MIN_QUERY_LEN and swapped not in seen:
            seen.add(swapped)
            variants.append(swapped)
    for i in range(len(q)):
        shortened = q[:i] + q[i + 1 :]
        if len(shortened) >= VARIANT_MIN_QUERY_LEN and shortened not in seen:
            seen.add(shortened)
            variants.append(shortened)
    return variants


def _typo_variant_ids(q: str, need: int, seen: set) -> list:
    picked: list = []
    for field in ("brand_name", "composition_text"):
        for variant in _typo_variants(q):
            if len(picked) >= need:
                return picked
            extra = _rank_value_rows(
                _candidate_values(
                    field,
                    f"%{_escape_like(variant)}%",
                    VARIANT_FETCH_LIMIT,
                ),
                q,
                need - len(picked),
                seen,
            )
            picked.extend(extra)
    return picked


def _rank(candidates: list[MedicineProduct], q: str) -> list[tuple[MedicineProduct, float]]:
    scored: list[tuple[MedicineProduct, float, int]] = []
    for drug in candidates:
        raw = _raw_search_score(drug, q)
        scored.append(
            (
                drug,
                MedicineRanker.search_norm_from_raw(raw),
                _best_common_prefix(
                    q,
                    f"{drug.brand_name or ''} {drug.composition_text or ''}",
                ),
            )
        )
    scored.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return [(drug, score) for drug, score, _ in scored]
