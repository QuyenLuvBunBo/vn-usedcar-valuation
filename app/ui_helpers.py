"""Pure UI helper logic for the Streamlit app (no Streamlit or Plotly imports).

Reads only the frozen `models/v2/` JSON files and delegates predictions to `Predictor`,
so CI unit tests run cleanly without UI dependencies or `data/master/` CSVs.
"""

from __future__ import annotations

import base64
import csv
import io
import json
import mimetypes
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

AUTO_IMPUTE_LABEL = "Auto-impute (Leave blank)"
CUSTOM_BRAND_OPTION = "Other / Enter custom brand..."
CUSTOM_MODEL_OPTION = "Other / Enter custom model..."
ALL_MODELS_OPTION = "All Models"
ALL_BODY_OPTION = "All Body Types"
ALL_TRANS_OPTION = "All Transmissions"
ALL_FUEL_OPTION = "All Fuel Types"
BUDGET_SORT_OPTIONS: tuple[str, ...] = (
    "Best Budget Fit",
    "Newest Model Year",
    "Most Liquid in Market",
    "Lowest Estimated Price",
)
_PLACEHOLDER_MODELS = frozenset({"unknown", "dòng khác", "other"})
_PLACEHOLDER_BRANDS = frozenset({"all", "unknown", "hãng khác", "other"})
LINEUP_COLUMNS: tuple[str, ...] = (
    "brand",
    "model",
    "nameplate",
    "manufacture_year",
    "price_vnd",
    "p10_vnd",
    "p50_vnd",
    "p90_vnd",
    "body_type",
    "transmission",
    "fuel_type",
    "seats",
    "engine_capacity",
    "mileage_km",
    "train_rows",
    "retention_rate",
)
LOGO_EXTENSIONS = (".png", ".svg", ".webp", ".jpg", ".jpeg")
LOGO_PREFERRED_STEMS = ("hust_logo", "logo", "bachkhoa", "hust")

ASSESSMENT_META: dict[str, dict[str, str]] = {
    "Fair": {
        "title": "Fair Market",
        "glyph": "●",
        "fg": "#166534",
        "bg": "#F0FDF4",
        "border": "#BBF7D0",
        "guidance": "Asking price sits inside the calibrated 80% market band (P10–P90).",
    },
    "Bargain": {
        "title": "Below Market",
        "glyph": "▼",
        "fg": "#1D4ED8",
        "bg": "#EFF6FF",
        "border": "#BFDBFE",
        "guidance": "Asking price is below P10 without structural flags. Verify vehicle condition and history.",
    },
    "Overpriced": {
        "title": "Above Market",
        "glyph": "▲",
        "fg": "#9A3412",
        "bg": "#FFF7ED",
        "border": "#FED7AA",
        "guidance": "Asking price exceeds P90 for comparable listings in this segment.",
    },
    "Suspicious": {
        "title": "Suspicious Listing",
        "glyph": "◆",
        "fg": "#881337",
        "bg": "#FFF1F2",
        "border": "#FECDD3",
        "guidance": "Deposit-style asking price or out-of-band price combined with structural ad warnings.",
    },
}

WARNING_CATALOG: dict[str, dict[str, str]] = {
    "unseen_brand_model": {
        "title": "Unseen Nameplate",
        "severity": "high",
        "summary": "This brand|model has zero training listings; estimate relies on segment-level signals.",
    },
    "thin_group": {
        "title": "Sparse Training Support",
        "severity": "medium",
        "summary": "Fewer than 20 training listings exist for this nameplate; expect a wider P10–P90 band.",
    },
    "implausible_year": {
        "title": "Implausible Model Year",
        "severity": "high",
        "summary": "Manufacture year falls outside the valid 1980–2026 training window.",
    },
    "placeholder_odometer": {
        "title": "Placeholder Odometer",
        "severity": "medium",
        "summary": "Odometer is <= 100 km or >= 900,000 km; treated as missing and imputed by age band.",
    },
    "deposit_suspect": {
        "title": "Deposit Bait Suspected",
        "severity": "high",
        "summary": "Asking price is below 25% of the segment median (typical down-payment / bait ad).",
    },
    "engine_out_of_range": {
        "title": "Engine Displacement Out of Range",
        "severity": "low",
        "summary": "Engine displacement falls outside the typical 0.6–8.0 L passenger-car range.",
    },
    "no_band": {
        "title": "Prediction Band Unavailable",
        "severity": "low",
        "summary": "Bundle was exported with --fast and contains no P10/P90 quantile models.",
    },
}

PRESETS: tuple[dict, ...] = (
    {
        "id": "cx5_clean",
        "label": "Mazda CX-5 · Fair",
        "caption": "2022 2.0L Luxury · full specs · 700M VND asking",
        "title": "Mazda CX-5",
        "subtitle": "2.0L Luxury · 32,000 km · 700M asking",
        "year": 2022,
        "badge": "Fair Market",
        "badge_tone": "fair",
        "image": "preset_cx5.jpg",
        "record": {
            "brand": "Mazda",
            "model": "CX-5",
            "sub_model_trim": "2.0L Luxury",
            "manufacture_year": 2022,
            "mileage_km": 32_000,
            "transmission": "Automatic",
            "fuel_type": "Gasoline",
            "body_type": "SUV",
            "engine_capacity": 2.0,
            "seats": 5,
            "origin": "CKD",
            "seller_type": "Private Individual",
            "location_province": "Hà Nội",
            "price_vnd": 700_000_000,
        },
    },
    {
        "id": "corolla_missing",
        "label": "Corolla Cross · 5 Blanks",
        "caption": "2023 1.8HV · auto-imputes missing fields & parses 1.8L",
        "title": "Toyota Corolla Cross",
        "subtitle": "1.8HV Hybrid · 5 blanks auto-imputed",
        "year": 2023,
        "badge": "Imputation Demo",
        "badge_tone": "info",
        "image": "preset_corolla_cross.jpg",
        "record": {
            "brand": "Toyota",
            "model": "Corolla Cross",
            "sub_model_trim": "1.8HV",
            "manufacture_year": 2023,
            "mileage_km": 18_000,
            "transmission": "Automatic",
            "fuel_type": "Hybrid",
            "location_province": "Hà Nội",
        },
    },
    {
        "id": "seltos_suspicious",
        "label": "Kia Seltos · Suspicious",
        "caption": "2021 1.4 Luxury · 50 km odometer · 120M deposit bait",
        "title": "Kia Seltos",
        "subtitle": "1.4 Luxury · 50 km · 120M deposit bait",
        "year": 2021,
        "badge": "Suspicious Bait",
        "badge_tone": "danger",
        "image": "preset_seltos.jpg",
        "record": {
            "brand": "Kia",
            "model": "Seltos",
            "sub_model_trim": "1.4 Luxury",
            "manufacture_year": 2021,
            "mileage_km": 50,
            "transmission": "Automatic",
            "fuel_type": "Gasoline",
            "body_type": "SUV",
            "engine_capacity": 1.4,
            "seats": 5,
            "origin": "CKD",
            "seller_type": "Private Individual",
            "location_province": "Hà Nội",
            "price_vnd": 120_000_000,
        },
    },
    {
        "id": "chery_unseen",
        "label": "Chery Tiggo 7 · Unseen",
        "caption": "2023 1.5T Luxury · zero training rows · wide band",
        "title": "Chery Tiggo 7 Pro",
        "subtitle": "1.5T Luxury · 0 train rows · wide band",
        "year": 2023,
        "badge": "Unseen Nameplate",
        "badge_tone": "warn",
        "image": "preset_tiggo7.jpg",
        "record": {
            "brand": "Chery",
            "model": "Tiggo 7 Pro",
            "sub_model_trim": "1.5T Luxury",
            "manufacture_year": 2023,
            "mileage_km": 20_000,
            "transmission": "Automatic",
            "fuel_type": "Gasoline",
            "body_type": "SUV",
            "engine_capacity": 1.5,
            "seats": 5,
            "origin": "CBU",
            "seller_type": "Dealership/Salon",
            "location_province": "Hà Nội",
        },
    },
)

BATCH_REQUIRED_COLUMNS = ("brand", "model", "manufacture_year")

SAMPLE_BATCH_ROWS: tuple[dict, ...] = (
    {
        "listing_id": "DEMO_FAIR_01",
        "brand": "Mazda",
        "model": "CX-5",
        "sub_model_trim": "2.0L Luxury",
        "manufacture_year": 2022,
        "mileage_km": 32000,
        "transmission": "Automatic",
        "fuel_type": "Gasoline",
        "body_type": "SUV",
        "engine_capacity": 2.0,
        "seats": 5,
        "origin": "CKD",
        "seller_type": "Private Individual",
        "location_province": "Hà Nội",
        "price_vnd": 700000000,
    },
    {
        "listing_id": "DEMO_BARGAIN_02",
        "brand": "Toyota",
        "model": "Vios",
        "sub_model_trim": "1.5G CVT",
        "manufacture_year": 2020,
        "mileage_km": 52000,
        "transmission": "Automatic",
        "fuel_type": "Gasoline",
        "body_type": "Sedan",
        "engine_capacity": 1.5,
        "seats": 5,
        "origin": "CKD",
        "seller_type": "Private Individual",
        "location_province": "TP. Hồ Chí Minh",
        "price_vnd": 310000000,
    },
    {
        "listing_id": "DEMO_OVER_03",
        "brand": "Hyundai",
        "model": "Accent",
        "sub_model_trim": "1.4 AT Đặc biệt",
        "manufacture_year": 2021,
        "mileage_km": 45000,
        "transmission": "Automatic",
        "fuel_type": "Gasoline",
        "body_type": "Sedan",
        "engine_capacity": 1.4,
        "seats": 5,
        "origin": "CKD",
        "seller_type": "Dealership/Salon",
        "location_province": "Hà Nội",
        "price_vnd": 560000000,
    },
    {
        "listing_id": "DEMO_SUSP_04",
        "brand": "Kia",
        "model": "Seltos",
        "sub_model_trim": "1.4 Luxury",
        "manufacture_year": 2021,
        "mileage_km": 50,
        "transmission": "Automatic",
        "fuel_type": "Gasoline",
        "body_type": "SUV",
        "engine_capacity": 1.4,
        "seats": 5,
        "origin": "CKD",
        "seller_type": "Private Individual",
        "location_province": "Hà Nội",
        "price_vnd": 120000000,
    },
    {
        "listing_id": "DEMO_IMPUTE_05",
        "brand": "Toyota",
        "model": "Corolla Cross",
        "sub_model_trim": "1.8HV",
        "manufacture_year": 2023,
        "mileage_km": 18000,
        "transmission": "Automatic",
        "fuel_type": "Hybrid",
        "body_type": "",
        "engine_capacity": "",
        "seats": "",
        "origin": "",
        "seller_type": "",
        "location_province": "Hà Nội",
        "price_vnd": "",
    },
    {
        "listing_id": "DEMO_UNSEEN_06",
        "brand": "Chery",
        "model": "Tiggo 7 Pro",
        "sub_model_trim": "1.5T Luxury",
        "manufacture_year": 2023,
        "mileage_km": 20000,
        "transmission": "Automatic",
        "fuel_type": "Gasoline",
        "body_type": "SUV",
        "engine_capacity": 1.5,
        "seats": 5,
        "origin": "CBU",
        "seller_type": "Dealership/Salon",
        "location_province": "Đà Nẵng",
        "price_vnd": 540000000,
    },
)


def _key(value: object) -> str:
    return " ".join(str(value or "").strip().split()).casefold()


def find_logo_path(assets_dir: Path, variant: str = "emblem") -> Path | None:
    """Discover a user-provided HUST logo image inside `app/assets/`.

    `variant="emblem"` prefers upright crests (`-01.png` or `hust_logo.*`);
    `variant="horizontal"` prefers wide institutional lockups (`-06.png`, `-14.png`, `-04.png`, `-03.png`).
    """
    directory = Path(assets_dir)
    if not directory.is_dir():
        return None
    images = [
        path for path in sorted(directory.iterdir())
        if path.is_file() and path.suffix.lower() in LOGO_EXTENSIONS
    ]
    if not images:
        return None
    by_name = {path.name.lower(): path for path in images}

    if variant == "horizontal":
        for suffix in ("-06.png", "-14.png", "-04.png", "-03.png"):
            for name, path in by_name.items():
                if name.endswith(suffix):
                    return path

    for stem in LOGO_PREFERRED_STEMS:
        for ext in LOGO_EXTENSIONS:
            match = by_name.get(f"{stem}{ext}")
            if match is not None:
                return match

    for name, path in by_name.items():
        if name.endswith("-01.png"):
            return path
    return images[0]


def logo_data_uri(path: Path | None) -> str | None:
    """Return an inline base64 data URI for embedding a logo safely inside HTML."""
    if path is None or not Path(path).is_file():
        return None
    suffix = Path(path).suffix.lower()
    mime_map = {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".webp": "image/webp",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
    }
    mime = mime_map.get(suffix) or mimetypes.guess_type(str(path))[0] or "image/png"
    encoded = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def find_asset_image(assets_dir: Path, relative_path: str) -> Path | None:
    """Return `(assets_dir / relative_path)` if it exists as a regular file, else None."""
    if not relative_path:
        return None
    target = Path(assets_dir) / relative_path
    return target if target.is_file() else None


def format_vnd(value: int | float | None) -> str:
    """Format an integer VND value with comma grouping, or 'N/A'."""
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "N/A"
    return f"{int(round(float(value))):,} VND"


def format_short_vnd(value: int | float | None) -> str:
    """Compact readable VND string: '696.6M VND' or '1.22B VND'."""
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "N/A"
    num = float(value)
    if abs(num) >= 1_000_000_000:
        return f"{num / 1_000_000_000:.2f}B VND"
    if abs(num) >= 1_000_000:
        return f"{num / 1_000_000:.1f}M VND"
    return f"{int(round(num)):,} VND"


def load_catalog(bundle_dir: Path) -> dict:
    """Load dropdown options, counts, medians, and metadata from `models/v2/` JSON files."""
    bundle = Path(bundle_dir)
    read_json = lambda name: json.loads((bundle / name).read_text(encoding="utf-8"))
    known = read_json("known.json")
    categories = read_json("categories.json").get("categories", {})
    feature_stats = read_json("feature_stats.json")
    metadata = read_json("metadata.json")

    raw_counts: dict[str, int] = known.get("brand_model_counts", {})
    raw_medians: dict[str, int] = known.get("segment_median_vnd", {})

    grouped: dict[str, list[tuple[str, int]]] = defaultdict(list)
    brand_totals: dict[str, int] = defaultdict(int)
    for combo, count in raw_counts.items():
        if "|" not in combo:
            continue
        brand, model = combo.split("|", 1)
        n = int(count)
        grouped[brand].append((model, n))
        brand_totals[brand] += n

    models_by_brand: dict[str, list[tuple[str, int]]] = {
        brand: sorted(items, key=lambda pair: (-pair[1], pair[0]))
        for brand, items in grouped.items()
    }
    brands = sorted(models_by_brand.keys(), key=lambda b: (-brand_totals[b], b))

    counts_lookup = {_key(k): int(v) for k, v in raw_counts.items()}
    medians_lookup = {_key(k): int(v) for k, v in raw_medians.items()}

    return {
        "brands": brands,
        "models_by_brand": models_by_brand,
        "brand_totals": dict(brand_totals),
        "brand_model_counts": counts_lookup,
        "segment_median_vnd": medians_lookup,
        "national_median_vnd": int(known.get("national_median_vnd") or 0),
        "provinces": list(feature_stats.get("provinces_kept", [])),
        "categories": categories,
        "year_min": int(known.get("year_min") or 1980),
        "capture_year": int(known.get("capture_year") or 2026),
        "engine_range": list(known.get("engine_range") or [0.6, 8.0]),
        "metadata": metadata,
    }


def lookup_segment_stats(catalog: dict, brand: str, model: str) -> tuple[int, int | None]:
    """Return `(training_rows, segment_median_vnd)` for a `brand|model` pair."""
    combo = _key(f"{brand.strip()}|{model.strip()}")
    count = int(catalog.get("brand_model_counts", {}).get(combo, 0))
    median_vnd = catalog.get("segment_median_vnd", {}).get(combo)
    return count, int(median_vnd) if median_vnd is not None else None


def _clean_optional_text(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if not text or text == AUTO_IMPUTE_LABEL:
        return ""
    return text


def build_record(
    brand: str,
    model: str,
    manufacture_year: int,
    *,
    sub_model_trim: str = "",
    mileage_km: float | None = None,
    transmission: str = "",
    fuel_type: str = "",
    origin: str = "",
    body_type: str = "",
    engine_capacity: float | None = None,
    seats: int | None = None,
    location_province: str = "",
    seller_type: str = "",
    price_vnd: float | None = None,
) -> dict:
    """Build a clean record dictionary ready for `Predictor.predict_one()`."""
    record: dict = {
        "brand": str(brand).strip(),
        "model": str(model).strip(),
        "manufacture_year": int(manufacture_year),
    }
    text_fields = {
        "sub_model_trim": sub_model_trim,
        "transmission": transmission,
        "fuel_type": fuel_type,
        "origin": origin,
        "body_type": body_type,
        "location_province": location_province,
        "seller_type": seller_type,
    }
    for key, raw_val in text_fields.items():
        cleaned = _clean_optional_text(raw_val)
        if cleaned:
            record[key] = cleaned

    if mileage_km is not None and np.isfinite(float(mileage_km)) and float(mileage_km) >= 0:
        record["mileage_km"] = float(mileage_km)
    if engine_capacity is not None and np.isfinite(float(engine_capacity)) and float(engine_capacity) > 0:
        record["engine_capacity"] = float(engine_capacity)
    if seats is not None and int(seats) > 0:
        record["seats"] = int(seats)
    if price_vnd is not None and np.isfinite(float(price_vnd)) and float(price_vnd) > 0:
        record["price_vnd"] = float(price_vnd)
    return record


def what_if_year_curve(
    predictor,
    record: dict,
    year_min: int = 1980,
    year_max: int = 2026,
    span: int = 3,
) -> pd.DataFrame:
    """Vary `manufacture_year` around the current car to inspect depreciation sensitivity."""
    base = {k: v for k, v in record.items() if k != "price_vnd"}
    center = int(base["manufacture_year"])
    lo = max(year_min, min(center, year_max) - span)
    hi = min(year_max, max(center, year_min) + span)
    years = sorted({*range(lo, hi + 1), center})
    rows = []
    for yr in years:
        res = predictor.predict_one({**base, "manufacture_year": int(yr)})
        rows.append({
            "manufacture_year": int(yr),
            "price_vnd": res["price_vnd"],
            "p10_vnd": res["p10_vnd"],
            "p90_vnd": res["p90_vnd"],
        })
    return pd.DataFrame(rows)


def what_if_mileage_curve(predictor, record: dict) -> pd.DataFrame:
    """Vary `mileage_km` across standard odometer milestones for sensitivity analysis."""
    base = {k: v for k, v in record.items() if k != "price_vnd"}
    milestones = {5_000, 20_000, 45_000, 80_000, 120_000, 180_000}
    raw_km = base.get("mileage_km")
    if raw_km is not None:
        km_val = int(round(float(raw_km)))
        if 100 < km_val < 900_000:
            milestones.add(km_val)
    rows = []
    for km in sorted(milestones):
        res = predictor.predict_one({**base, "mileage_km": km})
        rows.append({
            "mileage_km": int(km),
            "price_vnd": res["price_vnd"],
            "p10_vnd": res["p10_vnd"],
            "p90_vnd": res["p90_vnd"],
        })
    return pd.DataFrame(rows)


def sample_batch_csv() -> str:
    """Return a 6-row sample CSV string covering all assessment classes and warnings."""
    fieldnames = list(SAMPLE_BATCH_ROWS[0].keys())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(SAMPLE_BATCH_ROWS)
    return buf.getvalue()


def batch_summary(scored: pd.DataFrame) -> dict[str, int]:
    """Summarize counts by `assessment` label, warnings, and invalid records."""
    labels = scored.get("assessment", pd.Series(dtype=str)).fillna("").astype(str)
    warnings = scored.get("warnings", pd.Series(dtype=str)).fillna("").astype(str)
    invalid_mask = warnings.str.contains("invalid_record", regex=False)
    valid_mask = ~invalid_mask
    return {
        "total": int(len(scored)),
        "fair": int((labels == "Fair").sum()),
        "bargain": int((labels == "Bargain").sum()),
        "overpriced": int((labels == "Overpriced").sum()),
        "suspicious": int((labels == "Suspicious").sum()),
        "unassessed": int(((labels == "") & valid_mask).sum()),
        "invalid": int(invalid_mask.sum()),
        "with_warnings": int((warnings.str.strip() != "").sum()),
    }


def market_tables(bundle_dir: Path) -> dict[str, pd.DataFrame]:
    """Build market-insight tables solely from `known.json` and `feature_stats.json`."""
    bundle = Path(bundle_dir)
    known = json.loads((bundle / "known.json").read_text(encoding="utf-8"))
    fstats = json.loads((bundle / "feature_stats.json").read_text(encoding="utf-8"))

    counts = known.get("brand_model_counts", {})
    medians = known.get("segment_median_vnd", {})
    nameplate_rows = []
    for combo, count in counts.items():
        if "|" not in combo:
            continue
        brand, model = combo.split("|", 1)
        nameplate_rows.append({
            "brand": brand,
            "model": model,
            "nameplate": f"{brand} {model}",
            "train_rows": int(count),
            "median_price_vnd": int(medians.get(combo, 0)),
        })
    top_nameplates = (
        pd.DataFrame(nameplate_rows)
        .sort_values(["train_rows", "nameplate"], ascending=[False, True])
        .reset_index(drop=True)
    )

    retention_rows = [
        {"brand": str(brand), "retention_rate": float(rate)}
        for brand, rate in fstats.get("brand_retention_rate", {}).items()
    ]
    brand_retention = (
        pd.DataFrame(retention_rows)
        .sort_values("retention_rate", ascending=False)
        .reset_index(drop=True)
    )

    province_rows = [
        {"province": str(province), "price_index": float(idx)}
        for province, idx in fstats.get("province_price_index", {}).items()
    ]
    province_index = (
        pd.DataFrame(province_rows)
        .sort_values("price_index", ascending=False)
        .reset_index(drop=True)
    )

    return {
        "top_nameplates": top_nameplates,
        "brand_retention": brand_retention,
        "province_index": province_index,
    }


def budget_brand_options(catalog: dict) -> list[str]:
    """Return real brand names for Budget Search (excluding corpus noise like 'All'/'Unknown')."""
    brands = [
        str(b)
        for b in catalog.get("brands", [])
        if str(b).strip() and _key(b) not in _PLACEHOLDER_BRANDS
    ]
    return brands if brands else [str(b) for b in catalog.get("brands", []) if str(b).strip()]


def brand_candidate_models(
    catalog: dict,
    brand: str,
    min_train_rows: int = 5,
    max_models: int = 80,
) -> list[tuple[str, int]]:
    """Return representative `(model, count)` pairs for `brand`, omitting placeholder labels."""
    pairs = catalog.get("models_by_brand", {}).get(brand, [])
    valid = [
        (str(m), int(c))
        for m, c in pairs
        if str(m).strip() and _key(m) not in _PLACEHOLDER_MODELS
    ]
    if not valid:
        valid = [(str(m), int(c)) for m, c in pairs if str(m).strip()]
    popular = [(m, c) for m, c in valid if c >= min_train_rows]
    chosen = popular if popular else valid
    return chosen[:max_models]


def score_brand_lineup(
    predictor,
    catalog: dict,
    brand: str,
    year_min: int,
    year_max: int,
    model: str = ALL_MODELS_OPTION,
) -> pd.DataFrame:
    """Vectorized LightGBM v2 valuation across `(brand, model, year)` configurations."""
    from src.data_prep import missing
    from src.features import build_features, extend
    from src.models.predict import CATEGORICAL_FILLS

    lo_yr = int(min(year_min, year_max))
    hi_yr = int(max(year_min, year_max))
    if model and model != ALL_MODELS_OPTION:
        target_models = [(str(model).strip(), lookup_segment_stats(catalog, brand, model)[0])]
    else:
        target_models = brand_candidate_models(catalog, brand)

    if not target_models or hi_yr < lo_yr:
        return pd.DataFrame(columns=list(LINEUP_COLUMNS))

    rows: list[dict] = []
    idx = 0
    for model_name, _ in target_models:
        for yr in range(lo_yr, hi_yr + 1):
            idx += 1
            rows.append(
                predictor._normalise({
                    "listing_id": f"BS_{idx}",
                    "brand": brand,
                    "model": model_name,
                    "manufacture_year": yr,
                })
            )

    missing.fill_engine_from_trim(rows)
    for col in CATEGORICAL_FILLS:
        missing.fill_categorical(rows, predictor.impute["categorical"][col])
    missing.fill_seats_from_mapping(rows, predictor.impute["seats"])
    missing.fill_median_by_age(rows, predictor.impute["mileage_by_age"], reference_year=predictor.reference_year)
    missing.fill_median_by_group(rows, predictor.impute["engine_by_model"])
    missing.fill_median_by_age(rows, predictor.impute["engine_by_age"], reference_year=predictor.reference_year)
    for target in rows:
        val = str(target.get("model") or "")
        target["model_group"] = "Other" if (not val or _key(val) in predictor.rare_models) else val

    frame = pd.DataFrame(rows)
    frame["manufacture_year"] = pd.to_numeric(frame["manufacture_year"], errors="coerce")
    for col in ("mileage_km", "engine_capacity", "seats"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")

    prepared = build_features.apply_stats(
        build_features.add_stateless(frame, predictor.reference_year),
        predictor.feature_stats,
    )
    cohort = frame[["listing_id", "model", "sub_model_trim", "engine_capacity", "imputed"]].copy()
    extended = extend.extend_split(cohort, prepared)
    matrix = predictor._matrix(extended)

    prices = np.round(np.exp(predictor.model.predict(matrix))).astype(np.int64)
    if predictor.quantiles is not None:
        raw_low = np.exp(predictor.quantiles[0.10].predict(matrix) + predictor.shift_low)
        raw_mid = np.exp(predictor.quantiles[0.50].predict(matrix))
        raw_high = np.exp(predictor.quantiles[0.90].predict(matrix) + predictor.shift_high)
        p10_vals: object = np.round(np.minimum(raw_low, raw_high)).astype(np.int64)
        p50_vals: object = np.round(raw_mid).astype(np.int64)
        p90_vals: object = np.round(np.maximum(raw_low, raw_high)).astype(np.int64)
    else:
        p10_vals = [None] * len(frame)
        p50_vals = [None] * len(frame)
        p90_vals = [None] * len(frame)

    retention_map = {_key(k): float(v) for k, v in (predictor.feature_stats.get("brand_retention_rate") or {}).items()}
    ret_rate = retention_map.get(_key(brand), float("nan"))

    train_counts = [
        int(predictor.brand_model_counts.get(_key(f"{row['brand']}|{row['model']}"), 0))
        for row in rows
    ]
    seats_clean = pd.to_numeric(frame["seats"], errors="coerce").fillna(5).round().astype(int)
    eng_clean = pd.to_numeric(frame["engine_capacity"], errors="coerce").round(1)
    km_clean = pd.to_numeric(frame["mileage_km"], errors="coerce").fillna(0).round().astype(int)

    out = pd.DataFrame({
        "brand": frame["brand"].astype(str),
        "model": frame["model"].astype(str),
        "nameplate": (frame["brand"].astype(str) + " " + frame["model"].astype(str)),
        "manufacture_year": frame["manufacture_year"].astype(int),
        "price_vnd": prices,
        "p10_vnd": p10_vals,
        "p50_vnd": p50_vals,
        "p90_vnd": p90_vals,
        "body_type": frame["body_type"].astype(str),
        "transmission": frame["transmission"].astype(str),
        "fuel_type": frame["fuel_type"].astype(str),
        "seats": seats_clean,
        "engine_capacity": eng_clean,
        "mileage_km": km_clean,
        "train_rows": train_counts,
        "retention_rate": ret_rate,
    })
    return out[list(LINEUP_COLUMNS)].reset_index(drop=True)


def rank_budget_candidates(
    lineup_df: pd.DataFrame,
    budget_min_vnd: float,
    budget_max_vnd: float,
    *,
    model: str = ALL_MODELS_OPTION,
    body_type: str = ALL_BODY_OPTION,
    transmission: str = ALL_TRANS_OPTION,
    fuel_type: str = ALL_FUEL_OPTION,
    sort_by: str = "Best Budget Fit",
    max_rows: int = 30,
) -> dict:
    """Filter and score `(brand, model, year)` configurations against a buyer budget window."""
    if lineup_df.empty:
        empty = lineup_df.copy()
        return {
            "mode": "empty_filters",
            "ranked": empty,
            "highlights": empty,
            "total_matches": 0,
            "in_budget_count": 0,
        }

    df = lineup_df.copy()
    if model and model != ALL_MODELS_OPTION:
        df = df[df["model"].astype(str).map(_key) == _key(model)]
    if body_type and body_type != ALL_BODY_OPTION:
        df = df[df["body_type"].astype(str).map(_key) == _key(body_type)]
    if transmission and transmission != ALL_TRANS_OPTION:
        df = df[df["transmission"].astype(str).map(_key) == _key(transmission)]
    if fuel_type and fuel_type != ALL_FUEL_OPTION:
        df = df[df["fuel_type"].astype(str).map(_key) == _key(fuel_type)]

    if df.empty:
        return {
            "mode": "empty_filters",
            "ranked": df,
            "highlights": df,
            "total_matches": 0,
            "in_budget_count": 0,
        }

    b_lo = float(min(budget_min_vnd, budget_max_vnd))
    b_hi = float(max(budget_min_vnd, budget_max_vnd))
    b_mid = 0.5 * (b_lo + b_hi)
    b_span = max(b_hi - b_lo, 1.0)
    b_half = max(0.5 * (b_hi - b_lo), 0.08 * max(b_mid, 1.0))

    price = pd.to_numeric(df["price_vnd"], errors="coerce").to_numpy(dtype=float)
    p10 = pd.to_numeric(df["p10_vnd"], errors="coerce").to_numpy(dtype=float)
    p90 = pd.to_numeric(df["p90_vnd"], errors="coerce").to_numpy(dtype=float)
    train_rows = pd.to_numeric(df["train_rows"], errors="coerce").fillna(0.0).to_numpy(dtype=float)
    years = pd.to_numeric(df["manufacture_year"], errors="coerce").fillna(0.0).to_numpy(dtype=float)

    in_budget = (price >= b_lo) & (price <= b_hi)
    budget_gap = np.where(in_budget, 0.0, np.where(price > b_hi, price - b_hi, price - b_lo))

    has_band = np.isfinite(p10) & np.isfinite(p90)
    inter = np.where(has_band, np.maximum(0.0, np.minimum(p90, b_hi) - np.maximum(p10, b_lo)), 0.0)
    band_w = np.where(has_band, np.maximum(p90 - p10, 1.0), 1.0)
    raw_overlap = np.clip(np.maximum(inter / band_w, 0.85 * inter / b_span), 0.0, 1.0)
    overlap_score = np.where(has_band, raw_overlap, in_budget.astype(float))
    band_overlaps = np.where(has_band, (p10 <= b_hi) & (p90 >= b_lo), in_budget)

    gap_scale = max(0.20 * b_mid, 25_000_000.0)
    prox_inside = 1.0 - 0.30 * np.minimum(np.abs(price - b_mid) / b_half, 1.0)
    prox_outside = 0.68 * np.exp(-np.abs(budget_gap) / gap_scale)
    prox_score = np.where(in_budget, prox_inside, prox_outside)

    liq_score = np.minimum(np.log1p(np.maximum(train_rows, 0.0)) / np.log1p(500.0), 1.0)
    band_rel_w = np.where(has_band, (p90 - p10) / np.maximum(price, 1.0), 0.30)
    tight_score = np.where(has_band, 1.0 - np.minimum(band_rel_w / 0.60, 1.0), 0.50)
    conf_score = 0.70 * liq_score + 0.30 * tight_score

    yr_min = float(np.min(years))
    yr_max = float(np.max(years))
    recency_score = (years - yr_min) / max(yr_max - yr_min, 1.0)

    fit_score = np.round(
        100.0 * (0.72 * (0.60 * prox_score + 0.40 * overlap_score) + 0.18 * conf_score + 0.10 * recency_score),
        1,
    )
    match_tier = np.where(
        in_budget,
        "In Budget",
        np.where(band_overlaps, "Band Overlap", "Closest Alternative"),
    )

    df["fit_score"] = fit_score
    df["match_tier"] = match_tier
    df["budget_gap_vnd"] = np.round(budget_gap).astype(np.int64)
    df["in_budget"] = in_budget
    df["band_overlaps"] = band_overlaps

    matched_mask = in_budget | band_overlaps
    if bool(matched_mask.any()):
        mode = "matched"
        pool = df[matched_mask].copy()
    else:
        mode = "closest_fallback"
        pool = (
            df.assign(_abs_gap=np.abs(df["budget_gap_vnd"]))
            .sort_values(["_abs_gap", "fit_score"], ascending=[True, False])
            .drop(columns=["_abs_gap"])
            .head(6)
            .copy()
        )

    pool["_tier_rank"] = np.where(pool["in_budget"], 0, 1)
    pool["_abs_gap"] = np.abs(pool["budget_gap_vnd"])
    if sort_by == "Newest Model Year":
        sort_cols = ["_tier_rank", "manufacture_year", "fit_score", "train_rows"]
        sort_asc = [True, False, False, False]
    elif sort_by == "Most Liquid in Market":
        sort_cols = ["_tier_rank", "train_rows", "fit_score", "manufacture_year"]
        sort_asc = [True, False, False, False]
    elif sort_by == "Lowest Estimated Price":
        sort_cols = ["_tier_rank", "price_vnd", "fit_score"]
        sort_asc = [True, True, False]
    elif mode == "closest_fallback":
        sort_cols = ["_abs_gap", "fit_score", "train_rows", "manufacture_year"]
        sort_asc = [True, False, False, False]
    else:
        sort_cols = ["_tier_rank", "fit_score", "train_rows", "manufacture_year"]
        sort_asc = [True, False, False, False]

    pool = (
        pool.sort_values(sort_cols, ascending=sort_asc)
        .drop(columns=["_tier_rank", "_abs_gap"])
        .reset_index(drop=True)
    )

    if model == ALL_MODELS_OPTION and pool["model"].nunique() > 1:
        picked_indices: list[int] = []
        seen_models: set[str] = set()
        for row_idx, row in pool.iterrows():
            m_key = _key(row["model"])
            if m_key not in seen_models:
                picked_indices.append(int(row_idx))
                seen_models.add(m_key)
                if len(picked_indices) == 3:
                    break
        if len(picked_indices) < min(3, len(pool)):
            for row_idx in pool.index:
                if int(row_idx) not in picked_indices:
                    picked_indices.append(int(row_idx))
                    if len(picked_indices) == min(3, len(pool)):
                        break
        highlights = pool.iloc[picked_indices].reset_index(drop=True)
    else:
        highlights = pool.head(3).reset_index(drop=True)

    return {
        "mode": mode,
        "ranked": pool.head(max_rows).reset_index(drop=True),
        "highlights": highlights,
        "total_matches": int(len(pool)) if mode == "matched" else 0,
        "in_budget_count": int(pool["in_budget"].sum()),
    }


def score_brand_year_snapshot(
    predictor,
    catalog: dict,
    brand: str,
    manufacture_year: int,
    *,
    mileage_km: float | None = None,
    location_province: str = "",
    origin: str = "",
    seller_type: str = "",
    body_type: str = "",
    transmission: str = "",
    fuel_type: str = "",
    seats: int | None = None,
    engine_capacity: float | None = None,
    price_vnd: float | None = None,
) -> pd.DataFrame:
    """Evaluate all representative models of `brand` for one `manufacture_year` in vectorized batch.

    Optional usage/market fields (`mileage_km`, `location_province`, `origin`, `seller_type`,
    `price_vnd`) are passed directly into LightGBM inference (matching `predict_one` with 0-VND
    parity). Optional vehicle-class fields (`body_type`, `transmission`, `fuel_type`, `seats`,
    `engine_capacity`) filter against each model's authentic modal profile so the table never
    fabricates non-existent specs (e.g. a 7-seat hatchback).
    """
    from src.data_prep import missing
    from src.features import build_features, extend
    from src.models.predict import CATEGORICAL_FILLS

    cols = list(LINEUP_COLUMNS) + ["assessment", "delta"]
    target_models = brand_candidate_models(catalog, brand)
    if not target_models:
        return pd.DataFrame(columns=cols)

    asking = (
        float(price_vnd)
        if (price_vnd is not None and np.isfinite(float(price_vnd)) and float(price_vnd) > 0)
        else None
    )

    raw_rows: list[dict] = []
    work_rows: list[dict] = []
    for idx, (model_name, _) in enumerate(target_models, start=1):
        rec = build_record(
            brand,
            model_name,
            int(manufacture_year),
            mileage_km=mileage_km,
            location_province=location_province,
            origin=origin,
            seller_type=seller_type,
            price_vnd=asking,
        )
        rec["listing_id"] = f"SV_{idx}"
        norm = predictor._normalise(rec)
        raw_rows.append(dict(norm))
        row_copy = dict(norm)
        if row_copy.get("odometer_placeholder") is not None:
            row_copy["mileage_km"] = ""
        work_rows.append(row_copy)

    missing.fill_engine_from_trim(work_rows)
    for col in CATEGORICAL_FILLS:
        missing.fill_categorical(work_rows, predictor.impute["categorical"][col])
    missing.fill_seats_from_mapping(work_rows, predictor.impute["seats"])
    missing.fill_median_by_age(work_rows, predictor.impute["mileage_by_age"], reference_year=predictor.reference_year)
    missing.fill_median_by_group(work_rows, predictor.impute["engine_by_model"])
    missing.fill_median_by_age(work_rows, predictor.impute["engine_by_age"], reference_year=predictor.reference_year)
    for target in work_rows:
        val = str(target.get("model") or "")
        target["model_group"] = "Other" if (not val or _key(val) in predictor.rare_models) else val

    frame = pd.DataFrame(work_rows)
    frame["manufacture_year"] = pd.to_numeric(frame["manufacture_year"], errors="coerce")
    for col in ("mileage_km", "engine_capacity", "seats"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")

    prepared = build_features.apply_stats(
        build_features.add_stateless(frame, predictor.reference_year),
        predictor.feature_stats,
    )
    cohort = frame[["listing_id", "model", "sub_model_trim", "engine_capacity", "imputed"]].copy()
    extended = extend.extend_split(cohort, prepared)
    matrix = predictor._matrix(extended)

    prices_float = np.exp(predictor.model.predict(matrix))
    prices = np.round(prices_float).astype(np.int64)
    if predictor.quantiles is not None:
        raw_low = np.exp(predictor.quantiles[0.10].predict(matrix) + predictor.shift_low)
        raw_mid = np.exp(predictor.quantiles[0.50].predict(matrix))
        raw_high = np.exp(predictor.quantiles[0.90].predict(matrix) + predictor.shift_high)
        p10_float = np.minimum(raw_low, raw_high)
        p90_float = np.maximum(raw_low, raw_high)
        p10_vals: object = np.round(p10_float).astype(np.int64)
        p50_vals: object = np.round(raw_mid).astype(np.int64)
        p90_vals: object = np.round(p90_float).astype(np.int64)
    else:
        p10_float = np.full(len(frame), float("nan"))
        p90_float = np.full(len(frame), float("nan"))
        p10_vals = [None] * len(frame)
        p50_vals = [None] * len(frame)
        p90_vals = [None] * len(frame)

    assessments: list[str] = []
    deltas: list[float] = []
    for i in range(len(frame)):
        if asking is not None:
            warns = predictor._warnings(raw_rows[i], extended.iloc[[i]], asking)
            assess = predictor._assess_price(
                asking,
                float(prices_float[i]),
                float(p10_float[i]),
                float(p90_float[i]),
                warns,
            )
            assessments.append(str(assess["label"]) if assess else "")
            deltas.append(float(assess["delta"]) if assess else float("nan"))
        else:
            assessments.append("")
            deltas.append(float("nan"))

    retention_map = {_key(k): float(v) for k, v in (predictor.feature_stats.get("brand_retention_rate") or {}).items()}
    ret_rate = retention_map.get(_key(brand), float("nan"))
    train_counts = [
        int(predictor.brand_model_counts.get(_key(f"{row['brand']}|{row['model']}"), 0))
        for row in work_rows
    ]
    seats_clean = pd.to_numeric(frame["seats"], errors="coerce").fillna(5).round().astype(int)
    eng_clean = pd.to_numeric(frame["engine_capacity"], errors="coerce").round(1)
    km_clean = pd.to_numeric(frame["mileage_km"], errors="coerce").fillna(0).round().astype(int)

    out = pd.DataFrame({
        "brand": frame["brand"].astype(str),
        "model": frame["model"].astype(str),
        "nameplate": (frame["brand"].astype(str) + " " + frame["model"].astype(str)),
        "manufacture_year": frame["manufacture_year"].astype(int),
        "price_vnd": prices,
        "p10_vnd": p10_vals,
        "p50_vnd": p50_vals,
        "p90_vnd": p90_vals,
        "body_type": frame["body_type"].astype(str),
        "transmission": frame["transmission"].astype(str),
        "fuel_type": frame["fuel_type"].astype(str),
        "seats": seats_clean,
        "engine_capacity": eng_clean,
        "mileage_km": km_clean,
        "train_rows": train_counts,
        "retention_rate": ret_rate,
        "assessment": assessments,
        "delta": deltas,
    })

    cleaned_body = _clean_optional_text(body_type)
    cleaned_trans = _clean_optional_text(transmission)
    cleaned_fuel = _clean_optional_text(fuel_type)
    if cleaned_body and cleaned_body != ALL_BODY_OPTION:
        out = out[out["body_type"].map(_key) == _key(cleaned_body)]
    if cleaned_trans and cleaned_trans != ALL_TRANS_OPTION:
        out = out[out["transmission"].map(_key) == _key(cleaned_trans)]
    if cleaned_fuel and cleaned_fuel != ALL_FUEL_OPTION:
        out = out[out["fuel_type"].map(_key) == _key(cleaned_fuel)]
    if seats is not None and int(seats) > 0:
        out = out[out["seats"] == int(seats)]
    if engine_capacity is not None and np.isfinite(float(engine_capacity)) and float(engine_capacity) > 0:
        out = out[(out["engine_capacity"] - float(engine_capacity)).abs() <= 0.25]

    if out.empty:
        return out[cols].reset_index(drop=True)

    if asking is not None:
        out = (
            out.assign(_abs_diff=(out["price_vnd"].astype(float) - asking).abs())
            .sort_values(["_abs_diff", "train_rows"], ascending=[True, False])
            .drop(columns=["_abs_diff"])
        )
    else:
        out = out.sort_values(["train_rows", "price_vnd"], ascending=[False, False])

    return out[cols].reset_index(drop=True)
