"""Local Streamlit web UI for vn-usedcar-valuation (English).

Reads only the frozen serving bundle under `models/v2/` and static figures under
`docs/figures/` — zero access to `data/master/`.

Run:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import charts, ui_helpers  # noqa: E402
from src.models.predict import DEFAULT_BUNDLE, Predictor  # noqa: E402

FIGURES_DIR = ROOT / "docs" / "figures"
ASSETS_DIR = ROOT / "app" / "assets"
_STARTUP_LOGO = ui_helpers.find_logo_path(ASSETS_DIR)
_PAGE_ICON = (
    str(_STARTUP_LOGO)
    if (_STARTUP_LOGO and _STARTUP_LOGO.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"})
    else "🚗"
)

st.set_page_config(
    page_title="VN Used-Car Valuation & Anomaly Screener",
    page_icon=_PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
[data-testid="stDecoration"],
[data-testid="stAppDeployButton"],
.stAppDeployButton,
[data-testid="stMainMenu"],
#MainMenu,
[data-testid="stToolbarActions"],
footer {
    display: none !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}
.block-container {
    padding-top: 0.75rem;
    padding-bottom: 2.5rem;
    max-width: 1320px;
}
.hero-banner {
    background: linear-gradient(135deg, #8C0D14 0%, #B5121B 62%, #C81E2B 100%);
    color: #FFFFFF;
    padding: 1.2rem 1.5rem;
    border-radius: 14px;
    border-bottom: 4px solid #EAB308;
    margin-bottom: 1.25rem;
    display: flex;
    align-items: center;
    gap: 1.15rem;
    box-shadow: 0 4px 14px rgba(140, 13, 20, 0.14);
}
.hero-logo-box {
    background: #FFFFFF;
    border: 2px solid #FACC15;
    border-radius: 12px;
    width: 64px;
    height: 64px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    padding: 6px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.16);
}
.hero-logo-box img {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
}
.hero-monogram {
    color: #B5121B;
    font-weight: 800;
    font-size: 1.45rem;
    letter-spacing: 0.04em;
    line-height: 1;
}
.hero-kicker {
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #FDE047;
    margin-bottom: 0.2rem;
}
.hero-banner h1 {
    margin: 0;
    font-size: 1.6rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #FFFFFF;
}
.hero-banner p {
    margin: 0.3rem 0 0 0;
    font-size: 0.92rem;
    color: #FEE2E2;
}
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E7E2DC;
    border-top: 3px solid #B5121B;
    border-radius: 12px;
    padding: 0.9rem 1.1rem;
    box-shadow: 0 1px 2px rgba(28, 25, 23, 0.04);
}
.kpi-label {
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #78716C;
    margin-bottom: 0.25rem;
}
.kpi-value {
    font-size: 1.45rem;
    font-weight: 700;
    color: #1C1917;
    font-variant-numeric: tabular-nums;
}
.kpi-sub {
    font-size: 0.82rem;
    color: #57534E;
    margin-top: 0.15rem;
    font-variant-numeric: tabular-nums;
}
.badge-box {
    border-radius: 12px;
    padding: 0.85rem 1.1rem;
    margin: 0.75rem 0;
}
.badge-title {
    font-size: 1.05rem;
    font-weight: 700;
    margin-bottom: 0.2rem;
}
.badge-detail {
    font-size: 0.88rem;
    margin: 0;
}
.warn-card {
    border-left: 4px solid;
    border-radius: 8px;
    padding: 0.6rem 0.9rem;
    margin-bottom: 0.5rem;
    font-size: 0.88rem;
}
.limit-card {
    background: #FAF8F5;
    border: 1px solid #E7E2DC;
    border-left: 4px solid #D99B00;
    border-radius: 12px;
    padding: 1rem 1.15rem;
    height: 100%;
}
.limit-card h4 {
    margin: 0 0 0.4rem 0;
    font-size: 0.98rem;
    color: #1C1917;
}
.limit-card p {
    margin: 0;
    font-size: 0.86rem;
    color: #57534E;
    line-height: 1.45;
}
</style>
"""


@st.cache_resource(show_spinner="Loading frozen LightGBM v2 bundle...")
def load_predictor(bundle_path: str) -> Predictor:
    return Predictor.load(bundle_path)


@st.cache_data(show_spinner=False)
def get_catalog(bundle_path: str) -> dict:
    return ui_helpers.load_catalog(Path(bundle_path))


@st.cache_data(show_spinner=False)
def get_market_tables(bundle_path: str) -> dict[str, pd.DataFrame]:
    return ui_helpers.market_tables(Path(bundle_path))


def _apply_preset(preset: dict, catalog: dict) -> None:
    rec = preset["record"]
    brand = rec["brand"]
    model = rec["model"]

    if brand in catalog["models_by_brand"]:
        st.session_state["ui_brand"] = brand
        st.session_state["ui_custom_brand"] = ""
        known_models = [m for m, _ in catalog["models_by_brand"][brand]]
        if model in known_models:
            st.session_state["ui_model"] = model
            st.session_state["ui_custom_model"] = ""
        else:
            st.session_state["ui_model"] = ui_helpers.CUSTOM_MODEL_OPTION
            st.session_state["ui_custom_model"] = model
    else:
        st.session_state["ui_brand"] = ui_helpers.CUSTOM_BRAND_OPTION
        st.session_state["ui_custom_brand"] = brand
        st.session_state["ui_model"] = ui_helpers.CUSTOM_MODEL_OPTION
        st.session_state["ui_custom_model"] = model

    st.session_state["ui_year"] = int(rec["manufacture_year"])
    st.session_state["ui_mileage"] = float(rec["mileage_km"]) if rec.get("mileage_km") is not None else None
    st.session_state["ui_trim"] = str(rec.get("sub_model_trim") or "")
    st.session_state["ui_transmission"] = rec.get("transmission") or ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_province"] = rec.get("location_province") or ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_asking"] = float(rec["price_vnd"]) if rec.get("price_vnd") is not None else None
    st.session_state["ui_engine"] = float(rec["engine_capacity"]) if rec.get("engine_capacity") is not None else None
    st.session_state["ui_body"] = rec.get("body_type") or ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_fuel"] = rec.get("fuel_type") or ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_seats"] = int(rec["seats"]) if rec.get("seats") is not None else None
    st.session_state["ui_origin"] = rec.get("origin") or ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_seller"] = rec.get("seller_type") or ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_active_preset"] = preset["id"]


def _ensure_state(catalog: dict) -> None:
    if "ui_brand" not in st.session_state:
        _apply_preset(ui_helpers.PRESETS[0], catalog)


def _render_sidebar(catalog: dict, logo_path: Path | None) -> None:
    meta = catalog["metadata"]
    val_full = (meta.get("metrics") or {}).get("val_full") or {}
    val_clean = (meta.get("metrics") or {}).get("val_clean") or {}
    quant = meta.get("quantiles") or {}

    with st.sidebar:
        if logo_path is not None:
            c_left, c_img, c_right = st.columns([1, 2, 1])
            with c_img:
                st.image(str(logo_path), width=90)
            st.markdown(
                "<div style='text-align:center;font-weight:700;color:#B5121B;"
                "font-size:0.9rem;margin-bottom:0.5rem;'>HUST · Intro to Data Science</div>",
                unsafe_allow_html=True,
            )
            st.divider()
        else:
            st.caption("Tip: drop `hust_logo.png` into `app/assets/` and reload to show the university logo.")

        st.markdown("### Serving Bundle")
        st.markdown(
            f"- **Model:** LightGBM v2 ({len(meta.get('features', []))} features)\n"
            f"- **Val R²(log):** `{val_full.get('r2_log', 0):.4f}`\n"
            f"- **Val MAPE:** `{val_full.get('mape', 0):.2%}` (clean `{val_clean.get('mape', 0):.2%}`)\n"
            f"- **P10–P90 Coverage:** `{quant.get('val_coverage', 0):.2%}`\n"
            f"- **Bundle Commit:** `{str(meta.get('git_commit', ''))[:7]}`"
        )
        st.warning(
            "**Advertised-Price Scope:** All predictions estimate marketplace asking prices "
            "from the 2026-10 snapshot, not final negotiated transaction prices.",
            icon="⚠️",
        )
        st.markdown("### Workspace Guide")
        st.markdown(
            "1. **Valuation & Check:** Price one vehicle, inspect the 80% band, check asking-price "
            "anomalies, and explore What-If curves.\n"
            "2. **Batch CSV:** Screen multiple marketplace listings at once and export flagged ads.\n"
            "3. **Market Insights:** Compare nameplate medians, brand retention, and regional indexes.\n"
            "4. **Model Card:** Review benchmark metrics, error analysis, and structural limits."
        )
        st.caption("Zero-leakage serving: reads only `models/v2/` and `docs/figures/`.")


def _render_kpi_card(label: str, value: str, sub: str = "") -> None:
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def _render_valuation_tab(predictor: Predictor, catalog: dict) -> None:
    _ensure_state(catalog)

    st.markdown("#### Quick Demo Scenarios (1-Click Presets)")
    preset_cols = st.columns(4)
    for col, preset in zip(preset_cols, ui_helpers.PRESETS):
        is_active = st.session_state.get("ui_active_preset") == preset["id"]
        with col:
            st.button(
                preset["label"],
                key=f"preset_btn_{preset['id']}",
                help=preset["caption"],
                type="primary" if is_active else "secondary",
                width="stretch",
                on_click=_apply_preset,
                args=(preset, catalog),
            )

    st.divider()
    left_col, right_col = st.columns([1.0, 1.32], gap="large")

    with left_col:
        st.markdown("#### Vehicle Specifications")
        brand_options = list(catalog["brands"]) + [ui_helpers.CUSTOM_BRAND_OPTION]
        if st.session_state["ui_brand"] not in brand_options:
            st.session_state["ui_brand"] = brand_options[0]

        selected_brand = st.selectbox(
            "Brand",
            options=brand_options,
            key="ui_brand",
            format_func=lambda b: (
                b if b == ui_helpers.CUSTOM_BRAND_OPTION
                else f"{b} ({catalog['brand_totals'].get(b, 0):,} rows)"
            ),
        )

        if selected_brand == ui_helpers.CUSTOM_BRAND_OPTION:
            brand_value = st.text_input("Custom brand name", key="ui_custom_brand", placeholder="e.g. Chery")
            model_value = st.text_input("Model name", key="ui_custom_model", placeholder="e.g. Tiggo 7 Pro")
        else:
            brand_value = selected_brand
            model_pairs = catalog["models_by_brand"].get(selected_brand, [])
            model_counts = dict(model_pairs)
            model_options = [m for m, _ in model_pairs] + [ui_helpers.CUSTOM_MODEL_OPTION]
            if st.session_state["ui_model"] not in model_options:
                st.session_state["ui_model"] = model_options[0]
            selected_model = st.selectbox(
                "Model",
                options=model_options,
                key="ui_model",
                format_func=lambda m: (
                    m if m == ui_helpers.CUSTOM_MODEL_OPTION
                    else f"{m} ({model_counts.get(m, 0):,} rows)"
                ),
            )
            if selected_model == ui_helpers.CUSTOM_MODEL_OPTION:
                model_value = st.text_input("Custom model name", key="ui_custom_model", placeholder="e.g. Yaris Cross")
            else:
                model_value = selected_model

        c1, c2 = st.columns(2)
        with c1:
            year_val = st.number_input(
                "Manufacture Year",
                min_value=1900,
                max_value=2035,
                step=1,
                key="ui_year",
            )
        with c2:
            mileage_val = st.number_input(
                "Odometer (km, optional)",
                min_value=0.0,
                step=5000.0,
                key="ui_mileage",
                placeholder="Auto-impute if blank",
            )

        trim_val = st.text_input(
            "Sub-model / Trim (optional)",
            key="ui_trim",
            placeholder="e.g. 2.0L Luxury, 1.4 AT Đặc biệt, 1.8HV",
        )

        c3, c4 = st.columns(2)
        trans_options = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("transmission", []))
        if st.session_state["ui_transmission"] not in trans_options:
            st.session_state["ui_transmission"] = ui_helpers.AUTO_IMPUTE_LABEL
        with c3:
            trans_val = st.selectbox("Transmission", options=trans_options, key="ui_transmission")

        prov_options = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["provinces"])
        if st.session_state["ui_province"] not in prov_options:
            st.session_state["ui_province"] = ui_helpers.AUTO_IMPUTE_LABEL
        with c4:
            prov_val = st.selectbox("Location Province", options=prov_options, key="ui_province")

        asking_val = st.number_input(
            "Seller Asking Price (VND — optional, enables anomaly check)",
            min_value=0.0,
            step=10_000_000.0,
            key="ui_asking",
            placeholder="Leave blank for valuation only",
        )

        with st.expander("Advanced Specifications (Optional — leave blank to auto-impute)"):
            a1, a2 = st.columns(2)
            with a1:
                engine_val = st.number_input(
                    "Engine Capacity (L)",
                    min_value=0.0,
                    max_value=12.0,
                    step=0.1,
                    key="ui_engine",
                    placeholder="Auto-parse / impute",
                )
            with a2:
                seats_val = st.number_input(
                    "Seats",
                    min_value=0,
                    max_value=60,
                    step=1,
                    key="ui_seats",
                    placeholder="Auto-impute",
                )

            a3, a4 = st.columns(2)
            body_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("body_type", []))
            fuel_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("fuel_type", []))
            if st.session_state["ui_body"] not in body_opts:
                st.session_state["ui_body"] = ui_helpers.AUTO_IMPUTE_LABEL
            if st.session_state["ui_fuel"] not in fuel_opts:
                st.session_state["ui_fuel"] = ui_helpers.AUTO_IMPUTE_LABEL
            with a3:
                body_val = st.selectbox("Body Type", options=body_opts, key="ui_body")
            with a4:
                fuel_val = st.selectbox("Fuel Type", options=fuel_opts, key="ui_fuel")

            a5, a6 = st.columns(2)
            origin_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("origin", []))
            seller_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("seller_type", []))
            if st.session_state["ui_origin"] not in origin_opts:
                st.session_state["ui_origin"] = ui_helpers.AUTO_IMPUTE_LABEL
            if st.session_state["ui_seller"] not in seller_opts:
                st.session_state["ui_seller"] = ui_helpers.AUTO_IMPUTE_LABEL
            with a5:
                origin_val = st.selectbox("Origin", options=origin_opts, key="ui_origin")
            with a6:
                seller_val = st.selectbox("Seller Type", options=seller_opts, key="ui_seller")

    with right_col:
        st.markdown("#### Valuation & Anomaly Assessment")
        if not brand_value.strip() or not model_value.strip():
            st.info("Enter both a **Brand** and **Model** on the left to compute a valuation.")
            return

        record = ui_helpers.build_record(
            brand_value,
            model_value,
            int(year_val),
            sub_model_trim=trim_val,
            mileage_km=mileage_val,
            transmission=trans_val,
            fuel_type=fuel_val,
            origin=origin_val,
            body_type=body_val,
            engine_capacity=engine_val,
            seats=seats_val,
            location_province=prov_val,
            seller_type=seller_val,
            price_vnd=asking_val,
        )
        result = predictor.predict_one(record)
        train_count, seg_median = ui_helpers.lookup_segment_stats(catalog, brand_value, model_value)

        p10, p90 = result.get("p10_vnd"), result.get("p90_vnd")
        width_ratio = ((p90 - p10) / result["price_vnd"]) if (p10 and p90 and result["price_vnd"]) else None

        k1, k2, k3 = st.columns(3)
        with k1:
            _render_kpi_card(
                "Estimated Asking Price",
                ui_helpers.format_short_vnd(result["price_vnd"]),
                ui_helpers.format_vnd(result["price_vnd"]),
            )
        with k2:
            band_str = (
                f"{ui_helpers.format_short_vnd(p10).replace(' VND', '')} – {ui_helpers.format_short_vnd(p90)}"
                if p10 is not None and p90 is not None
                else "Unavailable"
            )
            band_sub = f"Width: {width_ratio:.1%} of point" if width_ratio is not None else "Fast bundle"
            _render_kpi_card("80% Band (P10–P90)", band_str, band_sub)
        with k3:
            support_sub = (
                f"Median: {ui_helpers.format_short_vnd(seg_median)}"
                if seg_median
                else "Unseen nameplate"
            )
            _render_kpi_card("Training Support", f"{train_count:,} ads", support_sub)

        assessment = result.get("assessment")
        if assessment is not None:
            meta = ui_helpers.ASSESSMENT_META[assessment["label"]]
            flags_note = (
                f" · Flags: <code>{', '.join(assessment['flags'])}</code>"
                if assessment["flags"]
                else ""
            )
            st.markdown(
                f'<div class="badge-box" style="background:{meta["bg"]};border:1px solid {meta["border"]};'
                f'color:{meta["fg"]};">'
                f'<div class="badge-title">{assessment["label"]} — {meta["title"]} '
                f'(Asking {ui_helpers.format_short_vnd(assessment["asking_vnd"])}, '
                f'Δ = {assessment["delta"]:+.1%})</div>'
                f'<p class="badge-detail">{meta["guidance"]}{flags_note}</p></div>',
                unsafe_allow_html=True,
            )

        st.plotly_chart(charts.price_band_figure(result, seg_median), width="stretch")

        warnings = result.get("warnings", [])
        st.markdown("**Reliability & Anomaly Warnings**")
        if not warnings:
            st.success("No data-quality, anomaly, or coverage warnings raised for this listing.")
        else:
            sev_styles = {
                "high": ("#991B1B", "#FEF2F2", "#B5121B"),
                "medium": ("#92400E", "#FFFBEB", "#D99B00"),
                "low": ("#1E40AF", "#EFF6FF", "#2563EB"),
            }
            for w in warnings:
                fg, bg, border = sev_styles.get(w["severity"], sev_styles["low"])
                info = ui_helpers.WARNING_CATALOG.get(w["code"], {})
                title = info.get("title", w["code"])
                st.markdown(
                    f'<div class="warn-card" style="background:{bg};border-left-color:{border};color:{fg};">'
                    f'<strong>[{w["severity"].upper()}] {title}</strong> (<code>{w["code"]}</code>): '
                    f'{w["message"]}</div>',
                    unsafe_allow_html=True,
                )

        trace = result.get("trace", {})
        with st.expander("Transparency & Imputation Trace"):
            t1, t2, t3, t4 = st.columns(4)
            t1.metric("Trim Rank", trace.get("trim_rank", "unknown"))
            t2.metric("Engine Parsed", "Yes" if trace.get("engine_parsed") else "No")
            t3.metric("Canonical Model", trace.get("model_canonical") or "-")
            t4.metric("Variant Tokens", trace.get("variant_tokens") or "none")
            imputed = trace.get("imputed") or []
            if imputed:
                st.caption(f"Fields auto-imputed from frozen training medians/modes: `{', '.join(imputed)}`")
            else:
                st.caption("No missing fields required imputation.")

        with st.expander("What-If Sensitivity Analysis", expanded=True):
            sub_yr, sub_km = st.tabs(["By Manufacture Year", "By Odometer (km)"])
            with sub_yr:
                yr_df = ui_helpers.what_if_year_curve(
                    predictor,
                    record,
                    year_min=catalog["year_min"],
                    year_max=catalog["capture_year"],
                    span=3,
                )
                st.plotly_chart(
                    charts.what_if_figure(yr_df, "manufacture_year", "Manufacture Year", int(year_val)),
                    width="stretch",
                )
            with sub_km:
                km_df = ui_helpers.what_if_mileage_curve(predictor, record)
                cur_km = int(round(mileage_val)) if mileage_val is not None and 100 < mileage_val < 900_000 else None
                st.plotly_chart(
                    charts.what_if_figure(km_df, "mileage_km", "Odometer (km)", cur_km),
                    width="stretch",
                )


def _render_batch_tab(predictor: Predictor) -> None:
    st.markdown("#### Batch Listing Valuation & Anomaly Screening")
    st.write(
        "Upload a CSV of raw listings (required columns: `brand`, `model`, `manufacture_year`; "
        "include `price_vnd` to classify `Fair` / `Bargain` / `Overpriced` / `Suspicious`), "
        "or test immediately with the built-in 6-car sample."
    )

    c_dl, c_sample, _ = st.columns([1.2, 1.2, 2.0])
    sample_csv = ui_helpers.sample_batch_csv()
    with c_dl:
        st.download_button(
            "Download Sample CSV (6 cars)",
            data=sample_csv.encode("utf-8-sig"),
            file_name="sample_used_cars.csv",
            mime="text/csv",
            width="stretch",
        )
    with c_sample:
        use_sample = st.button("Run on Built-in Sample Batch", type="primary", width="stretch")

    uploaded = st.file_uploader("Upload CSV file", type=["csv"], key="batch_uploader")

    frame: pd.DataFrame | None = None
    source_name = ""
    if uploaded is not None:
        frame = pd.read_csv(uploaded, low_memory=False)
        source_name = uploaded.name
    elif use_sample:
        frame = pd.read_csv(pd.io.common.StringIO(sample_csv), low_memory=False)
        source_name = "sample_used_cars.csv"

    if frame is None:
        return

    missing_cols = [col for col in ui_helpers.BATCH_REQUIRED_COLUMNS if col not in frame.columns]
    if missing_cols:
        st.error(f"Uploaded CSV is missing required columns: `{', '.join(missing_cols)}`")
        return

    with st.spinner(f"Scoring {len(frame):,} listings from {source_name}..."):
        scored = predictor.predict_frame(frame)
        summary = ui_helpers.batch_summary(scored)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card("Total Listings", f"{summary['total']:,}", f"Invalid rows: {summary['invalid']}")
    with k2:
        _render_kpi_card("Fair Price", f"{summary['fair']:,}", "Inside P10–P90")
    with k3:
        _render_kpi_card(
            "Bargain / Overpriced",
            f"{summary['bargain']:,} / {summary['overpriced']:,}",
            "Below P10 / Above P90",
        )
    with k4:
        _render_kpi_card(
            "Suspicious Ads",
            f"{summary['suspicious']:,}",
            f"Any warning: {summary['with_warnings']:,}",
        )

    chart_col, filter_col = st.columns([1.0, 1.5], gap="large")
    with chart_col:
        st.plotly_chart(charts.batch_assessment_figure(summary), width="stretch")
    with filter_col:
        st.markdown("**Filter Results**")
        label_opts = sorted({v for v in scored["assessment"].fillna("").astype(str) if v})
        selected_labels = st.multiselect(
            "Filter by Assessment",
            options=label_opts,
            default=label_opts,
            key="batch_filter_assessment",
        )
        warn_only = st.checkbox("Show only rows with warnings", value=False, key="batch_warn_only")

    view = scored.copy()
    if label_opts and selected_labels:
        view = view[view["assessment"].fillna("").isin(selected_labels) | (view["assessment"].fillna("") == "")]
    if warn_only:
        view = view[view["warnings"].fillna("").str.strip() != ""]

    st.dataframe(view, width="stretch", hide_index=True)
    st.download_button(
        "Download Scored Results (CSV)",
        data=scored.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"scored_{source_name or 'listings.csv'}",
        mime="text/csv",
    )


def _render_market_tab(catalog: dict, tables: dict[str, pd.DataFrame]) -> None:
    st.markdown("#### Vietnamese Used-Car Market Insights (From Frozen Training Statistics)")
    top_df = tables["top_nameplates"]

    f1, f2 = st.columns([1.2, 2.5])
    with f1:
        brand_filter = st.selectbox(
            "Filter Top Nameplates by Brand",
            options=["All Brands"] + list(catalog["brands"]),
            key="market_brand_filter",
        )
    filtered = top_df if brand_filter == "All Brands" else top_df[top_df["brand"] == brand_filter]
    top_slice = filtered.head(15).copy()
    top_slice["median_m"] = top_slice["median_price_vnd"] / 1e6

    c_bar, c_tbl = st.columns([1.3, 1.0], gap="large")
    with c_bar:
        st.plotly_chart(
            charts.horizontal_bar_figure(
                top_slice,
                x_col="train_rows",
                y_col="nameplate",
                title=f"Top {len(top_slice)} Nameplates by Training Volume ({brand_filter})",
                x_title="Training Listings",
                height=440,
            ),
            width="stretch",
        )
    with c_tbl:
        display_tbl = top_slice[["nameplate", "train_rows", "median_price_vnd"]].rename(columns={
            "nameplate": "Nameplate",
            "train_rows": "Train Ads",
            "median_price_vnd": "Median Price (VND)",
        })
        st.dataframe(display_tbl, width="stretch", height=440, hide_index=True)

    st.divider()
    m1, m2 = st.columns(2, gap="large")
    with m1:
        ret_df = tables["brand_retention"].head(15)
        st.plotly_chart(
            charts.horizontal_bar_figure(
                ret_df,
                x_col="retention_rate",
                y_col="brand",
                title="Cross-Sectional Retention Rate (Age 5–6 vs. Age 1–2)",
                x_title="Median Price Ratio (Higher = stronger retention)",
                color="#C2850C",
                height=420,
            ),
            width="stretch",
        )
        st.caption(
            "Cross-sectional ratio across different cars listed in the 2026-10 snapshot "
            "(brands with >= 20 listings in both age bands), not a single-vehicle lifecycle trace."
        )
    with m2:
        prov_view = st.radio(
            "Province Price Index View",
            options=["Top 15 Highest-Priced Markets", "Bottom 10 Lowest-Priced Markets"],
            horizontal=True,
            key="market_prov_view",
        )
        prov_df = (
            tables["province_index"].head(15)
            if prov_view.startswith("Top")
            else tables["province_index"].tail(10)
        )
        st.plotly_chart(
            charts.horizontal_bar_figure(
                prov_df,
                x_col="price_index",
                y_col="province",
                title="Shrunk Province Asking-Price Index (National Median = 1.00)",
                x_title="Relative Price Index",
                ref_line=1.0,
                color="#991B1B",
                height=390,
            ),
            width="stretch",
        )

    with st.expander("Exploratory Data Analysis Figures (100,887 Merged Listings)"):
        eda_figs = [
            ("fig1_price_distribution.png", "Figure 1: Asking-price distribution (log10 VND)."),
            ("fig2_price_by_source.png", "Figure 2: Price spread across the 8 source platforms."),
            ("fig3_price_by_province.png", "Figure 3: Median asking price in the top 12 provinces."),
            ("fig4_price_by_year.png", "Figure 4: Cross-sectional median asking price by model year."),
            ("fig5_price_per_km_by_segment.png", "Figure 5: Price per 1,000 km across body types."),
        ]
        for idx in range(0, len(eda_figs), 2):
            cols = st.columns(2, gap="medium")
            for col, (fname, caption) in zip(cols, eda_figs[idx:idx + 2]):
                path = FIGURES_DIR / fname
                with col:
                    if path.exists():
                        st.image(str(path), caption=caption, width="stretch")


def _render_model_card_tab(catalog: dict) -> None:
    meta = catalog["metadata"]
    val_full = (meta.get("metrics") or {}).get("val_full") or {}
    val_clean = (meta.get("metrics") or {}).get("val_clean") or {}
    quant = meta.get("quantiles") or {}
    rows = meta.get("rows") or {}

    st.markdown("#### Frozen Model Card (`models/v2`)")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card(
            "Validation R² (log)",
            f"{val_full.get('r2_log', 0):.4f}",
            f"Clean R²(log): {val_clean.get('r2_log', 0):.4f}",
        )
    with k2:
        _render_kpi_card(
            "Validation MAPE",
            f"{val_full.get('mape', 0):.2%}",
            f"Clean MAPE: {val_clean.get('mape', 0):.2%} · Med APE: {val_full.get('median_ape', 0):.2%}",
        )
    with k3:
        _render_kpi_card(
            "Conformal P10–P90",
            f"{quant.get('val_coverage', 0):.2%}",
            f"Target 80% · Med width {ui_helpers.format_short_vnd(quant.get('val_band_median_width_vnd'))}",
        )
    with k4:
        _render_kpi_card(
            "Training / Val Split",
            f"{rows.get('train', 0):,} / {rows.get('val', 0):,}",
            f"30 features · 1/k repeat weights · v1 test MAPE 10.9%",
        )

    st.divider()
    st.markdown("#### Validation Diagnostics & Feature Importance")
    model_figs = [
        ("fig6_benchmark_models.png", "Figure 6: Benchmark validation MAPE across 11 models and LightGBM v2."),
        ("fig7_predicted_vs_asking.png", "Figure 7: Predicted vs. asking price on val (deposit-flagged ads highlighted)."),
        ("fig8_error_and_coverage_by_band.png", "Figure 8: Error and P10–P90 coverage across asking-price bands."),
        ("fig9_feature_importance_v2.png", "Figure 9: Top 15 permutation importances of the 30-feature v2 bundle."),
    ]
    for idx in range(0, len(model_figs), 2):
        cols = st.columns(2, gap="medium")
        for col, (fname, caption) in zip(cols, model_figs[idx:idx + 2]):
            path = FIGURES_DIR / fname
            with col:
                if path.exists():
                    st.image(str(path), caption=caption, width="stretch")

    st.divider()
    st.markdown("#### Known Structural Limitations")
    l1, l2, l3, l4 = st.columns(4)
    limits = [
        (
            "1. Advertised vs. Agreed Price",
            "All 100,887 records capture seller asking prices from one snapshot (2026-10-29/30); "
            "final negotiated transaction prices are never published by marketplaces.",
        ),
        (
            "2. Missing Spec & History",
            "Engine capacity (61.2%) and trim (55.7%) are frequently omitted upstream, and listings carry "
            "no accident, flood, salvage, or maintenance history.",
        ),
        (
            "3. Sub-300M Ad Quality",
            "Cars under 300M VND show 21.9% MAPE overall vs. 16.0% after filtering deposit baits and "
            "placeholder odometers — cheap-segment error is largely ad noise.",
        ),
        (
            "4. Sparse & Unseen Nameplates",
            "For nameplates with 0 training ads (2.3% of val), error rises to 29.8% MAPE and P10–P90 "
            "coverage drops to 51%; the UI raises explicit warnings when this occurs.",
        ),
    ]
    for col, (title, body) in zip((l1, l2, l3, l4), limits):
        with col:
            st.markdown(
                f'<div class="limit-card"><h4>{title}</h4><p>{body}</p></div>',
                unsafe_allow_html=True,
            )


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    logo_path = ui_helpers.find_logo_path(ASSETS_DIR)
    logo_uri = ui_helpers.logo_data_uri(logo_path)
    logo_inner = (
        f'<img src="{logo_uri}" alt="HUST Logo" />'
        if logo_uri
        else '<span class="hero-monogram">BK</span>'
    )
    st.markdown(
        f'<div class="hero-banner">'
        f'<div class="hero-logo-box">{logo_inner}</div>'
        f'<div>'
        f'<div class="hero-kicker">Hanoi University of Science and Technology · Group 14</div>'
        f'<h1>Vietnamese Used-Car Valuation &amp; Anomaly Screener</h1>'
        f'<p>Introduction to Data Science · Frozen LightGBM v2 Bundle · '
        f'100,887 Marketplace Listings across 8 Platforms</p>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    bundle_dir = DEFAULT_BUNDLE
    if not (bundle_dir / "model_point.joblib").exists():
        st.error(
            f"Missing frozen model bundle at `{bundle_dir}`. "
            "Download `04_models/2026-11-15_v2/` from Google Drive as documented in "
            "`docs/data_handover.md` and restart the app."
        )
        st.stop()

    predictor = load_predictor(str(bundle_dir))
    catalog = get_catalog(str(bundle_dir))
    tables = get_market_tables(str(bundle_dir))

    _render_sidebar(catalog, logo_path)

    tab1, tab2, tab3, tab4 = st.tabs([
        "Valuation & Listing Check",
        "Batch CSV Screening",
        "Market Insights",
        "Model Card & Limitations",
    ])
    with tab1:
        _render_valuation_tab(predictor, catalog)
    with tab2:
        _render_batch_tab(predictor)
    with tab3:
        _render_market_tab(catalog, tables)
    with tab4:
        _render_model_card_tab(catalog)


if __name__ == "__main__":
    main()
