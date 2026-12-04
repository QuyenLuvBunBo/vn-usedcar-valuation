"""Vietnam Used-Car Valuation & Anomaly Screening Platform (Streamlit UI).

Reads only the frozen serving bundle under `models/v2/` and static figures under
`docs/figures/` — zero access to `data/master/`.

Run:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import html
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
_STARTUP_LOGO = ui_helpers.find_logo_path(ASSETS_DIR, variant="emblem")
_PAGE_ICON = (
    str(_STARTUP_LOGO)
    if (_STARTUP_LOGO and _STARTUP_LOGO.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"})
    else None
)

st.set_page_config(
    page_title="Vietnam Used-Car Valuation & Anomaly Screener",
    page_icon=_PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

DESIGN_SYSTEM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --bg-canvas: #F7F7F5;
    --bg-surface: #FFFFFF;
    --bg-subtle: #FAFAF8;
    --border-hairline: #E4E4DF;
    --border-input: #D4D4CE;
    --ink-primary: #141413;
    --ink-secondary: #52524E;
    --ink-muted: #6E6E68;
    --accent: #8F1D24;
    --accent-hover: #73161C;
    --accent-tint: #FDF4F4;
    --gold-accent: #9A6B16;
    --radius-sm: 6px;
    --radius-md: 8px;
}

html, body, [class*="css"] {
    font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: var(--ink-primary);
}

[data-testid="stAppViewContainer"] {
    background-color: var(--bg-canvas);
    scrollbar-gutter: stable;
}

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
    padding-bottom: 2.25rem;
    max-width: 1340px;
}

/* --- Compact Product Top Bar --- */
.app-topbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem 1.25rem;
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-top: 3px solid var(--accent);
    border-radius: var(--radius-md);
    padding: 0.75rem 1.1rem;
    margin-bottom: 0.85rem;
}
.topbar-brand {
    display: flex;
    align-items: center;
    gap: 0.8rem;
    min-inline-size: 0;
}
.topbar-crest {
    height: 36px;
    width: auto;
    display: block;
    flex-shrink: 0;
}
.topbar-monogram {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    border-radius: var(--radius-sm);
    background: var(--accent);
    color: #FFFFFF;
    font-weight: 700;
    font-size: 0.85rem;
    letter-spacing: 0.04em;
    flex-shrink: 0;
}
.topbar-divider {
    width: 1px;
    height: 26px;
    background: var(--border-hairline);
    flex-shrink: 0;
}
.topbar-titles {
    min-inline-size: 0;
}
.topbar-title {
    font-size: 1.05rem;
    font-weight: 600;
    letter-spacing: -0.015em;
    color: var(--ink-primary);
    line-height: 1.25;
}
.topbar-sub {
    font-size: 0.79rem;
    color: var(--ink-muted);
    margin-top: 0.1rem;
}
.topbar-meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.75rem;
    color: var(--ink-secondary);
    font-variant-numeric: tabular-nums;
}
.meta-chip {
    background: var(--bg-subtle);
    border: 1px solid var(--border-hairline);
    border-radius: var(--radius-sm);
    padding: 0.2rem 0.55rem;
    white-space: nowrap;
}
.meta-chip strong {
    color: var(--ink-primary);
    font-weight: 600;
}

/* --- Restrained Underline Tabs --- */
[data-testid="stTabs"] [role="tablist"] {
    gap: 0.25rem;
    border-bottom: 1px solid var(--border-hairline);
    margin-bottom: 1rem;
}
[data-testid="stTabs"] button[role="tab"] {
    border-radius: 0 !important;
    padding: 0.55rem 0.9rem;
    font-size: 0.88rem;
    font-weight: 500;
    color: var(--ink-muted);
    background: transparent !important;
    border-bottom: 2px solid transparent;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: var(--ink-primary);
    font-weight: 600;
    border-bottom: 2px solid var(--accent);
}

/* --- Bordered Panels & Form Controls (shadcn-inspired) --- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: none !important;
}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div,
.stNumberInput input,
.stTextInput input {
    border-radius: var(--radius-sm) !important;
    border-color: var(--border-input) !important;
    font-size: 0.88rem !important;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: var(--radius-sm) !important;
    font-size: 0.82rem !important;
    font-weight: 500 !important;
    padding: 0.42rem 0.75rem !important;
    transition: background-color 120ms ease, border-color 120ms ease;
}
.stButton > button[kind="secondary"],
.stDownloadButton > button[kind="secondary"] {
    background: var(--bg-surface) !important;
    color: var(--ink-primary) !important;
    border: 1px solid var(--border-input) !important;
}
.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button[kind="secondary"]:hover {
    border-color: var(--accent) !important;
    background: var(--accent-tint) !important;
}
.stButton > button[kind="primary"] {
    background: var(--accent) !important;
    border: 1px solid var(--accent) !important;
    color: #FFFFFF !important;
}
.stButton > button[kind="primary"]:hover {
    background: var(--accent-hover) !important;
    border-color: var(--accent-hover) !important;
}

/* --- Micro-typography & Section Labels --- */
.panel-header {
    font-size: 0.94rem;
    font-weight: 600;
    color: var(--ink-primary);
    margin: 0 0 0.15rem 0;
}
.panel-caption {
    font-size: 0.79rem;
    color: var(--ink-muted);
    margin: 0 0 0.75rem 0;
}
.group-label {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--ink-muted);
    border-bottom: 1px solid var(--border-hairline);
    padding-bottom: 0.25rem;
    margin: 0.65rem 0 0.5rem 0;
}
.group-label-first {
    margin-top: 0.1rem;
}

/* --- Primary Valuation Sheet --- */
.val-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-start;
    gap: 0.75rem;
    padding-bottom: 0.85rem;
}
.val-eyebrow {
    font-size: 0.71rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--ink-muted);
    margin-bottom: 0.2rem;
}
.val-price {
    font-size: 2.05rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    color: var(--ink-primary);
    line-height: 1.1;
    font-variant-numeric: tabular-nums;
}
.val-exact {
    font-size: 0.82rem;
    color: var(--ink-secondary);
    margin-top: 0.22rem;
    font-variant-numeric: tabular-nums;
}
.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    border: 1px solid;
    border-radius: var(--radius-sm);
    padding: 0.28rem 0.65rem;
    font-size: 0.82rem;
    font-weight: 600;
    white-space: nowrap;
}
.status-sub {
    font-size: 0.78rem;
    color: var(--ink-secondary);
    margin-top: 0.3rem;
    text-align: right;
    font-variant-numeric: tabular-nums;
}
.metrics-strip {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    background: var(--bg-subtle);
    border-top: 1px solid var(--border-hairline);
    border-bottom: 1px solid var(--border-hairline);
    margin: 0 -0.1rem 0.5rem -0.1rem;
}
.metrics-strip-5 {
    grid-template-columns: repeat(5, minmax(0, 1fr));
    border: 1px solid var(--border-hairline);
    border-radius: var(--radius-md);
    background: var(--bg-surface);
    margin: 0 0 0.9rem 0;
}
.metric-cell {
    padding: 0.7rem 0.85rem;
    border-right: 1px solid var(--border-hairline);
    min-inline-size: 0;
}
.metric-cell:last-child {
    border-right: none;
}
.metric-cell-label {
    font-size: 0.71rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--ink-muted);
    margin-bottom: 0.2rem;
}
.metric-cell-val {
    font-size: 1.02rem;
    font-weight: 600;
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums;
}
.metric-cell-sub {
    font-size: 0.76rem;
    color: var(--ink-secondary);
    margin-top: 0.12rem;
    font-variant-numeric: tabular-nums;
}

@media (max-width: 780px) {
    .metrics-strip,
    .metrics-strip-5 {
        grid-template-columns: 1fr;
    }
    .metric-cell {
        border-right: none;
        border-bottom: 1px solid var(--border-hairline);
    }
    .metric-cell:last-child {
        border-bottom: none;
    }
}

/* --- Diagnostics & Warning Rows --- */
.diag-summary {
    font-size: 0.86rem;
    color: var(--ink-secondary);
    margin-bottom: 0.55rem;
    line-height: 1.45;
}
.diag-ok {
    font-size: 0.84rem;
    color: #166534;
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
    border-radius: var(--radius-sm);
    padding: 0.5rem 0.75rem;
}
.diag-row {
    border-left: 3px solid;
    background: var(--bg-subtle);
    border-top: 1px solid var(--border-hairline);
    border-right: 1px solid var(--border-hairline);
    border-bottom: 1px solid var(--border-hairline);
    border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
    padding: 0.52rem 0.8rem;
    margin-bottom: 0.45rem;
    font-size: 0.84rem;
    line-height: 1.42;
}
.diag-sev {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 0.08rem 0.35rem;
    border-radius: 4px;
    margin-right: 0.4rem;
}

/* --- Sidebar Key-Value Table --- */
[data-testid="stSidebar"] {
    background: var(--bg-surface);
    border-right: 1px solid var(--border-hairline);
}
[data-testid="stSidebarHeader"] {
    padding: 0.7rem 0.75rem 0.65rem 1rem !important;
    height: auto !important;
    min-height: 0 !important;
    border-bottom: 1px solid var(--border-hairline);
    align-items: center !important;
}
[data-testid="stSidebarHeader"] [data-testid="stLogo"],
[data-testid="stSidebarHeader"] img {
    height: 44px !important;
    max-height: 48px !important;
    max-width: 210px !important;
    width: auto !important;
    object-fit: contain;
}
[data-testid="stHeader"] [data-testid="stLogo"] {
    display: none !important;
}
[data-testid="stSidebarUserContent"] {
    padding-top: 0.65rem !important;
}
.sb-section-title {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--ink-muted);
    margin: 0.8rem 0 0.35rem 0;
}
.sb-section-title-first {
    margin-top: 0.1rem;
}
.kv-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.82rem;
}
.kv-table tr {
    border-bottom: 1px solid var(--border-hairline);
}
.kv-table tr:last-child {
    border-bottom: none;
}
.kv-table td {
    padding: 0.34rem 0;
    vertical-align: top;
}
.kv-key {
    color: var(--ink-muted);
    padding-right: 0.6rem;
}
.kv-val {
    color: var(--ink-primary);
    font-weight: 500;
    text-align: right;
    font-variant-numeric: tabular-nums;
}
.scope-note {
    background: var(--bg-subtle);
    border: 1px solid var(--border-hairline);
    border-left: 3px solid var(--gold-accent);
    border-radius: var(--radius-sm);
    padding: 0.6rem 0.75rem;
    font-size: 0.79rem;
    color: var(--ink-secondary);
    line-height: 1.45;
    margin-top: 0.75rem;
}

/* --- Model Card Limitations Grid --- */
.limit-box {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-radius: var(--radius-md);
    padding: 0.9rem 1rem;
    height: 100%;
}
.limit-num {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.75rem;
    font-weight: 700;
    color: var(--gold-accent);
    letter-spacing: 0.04em;
}
.limit-title {
    font-size: 0.92rem;
    font-weight: 600;
    color: var(--ink-primary);
    margin: 0.2rem 0 0.35rem 0;
}
.limit-body {
    font-size: 0.83rem;
    color: var(--ink-secondary);
    line-height: 1.45;
    margin: 0;
}

@media (forced-colors: active) {
    .app-topbar,
    .status-pill,
    .diag-row,
    .limit-box,
    .metrics-strip,
    .metrics-strip-5 {
        border: 1px solid CanvasText !important;
    }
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


def _render_header(catalog: dict, emblem_path: Path | None) -> None:
    meta = catalog["metadata"]
    n_features = len(meta.get("features", []))
    emblem_uri = ui_helpers.logo_data_uri(emblem_path)
    crest_html = (
        f'<img class="topbar-crest" src="{emblem_uri}" alt="HUST Crest" />'
        if emblem_uri
        else '<span class="topbar-monogram">BK</span>'
    )
    st.markdown(
        f'<div class="app-topbar">'
        f'  <div class="topbar-brand">'
        f'    {crest_html}'
        f'    <span class="topbar-divider"></span>'
        f'    <div class="topbar-titles">'
        f'      <div class="topbar-title">Vietnam Used-Car Valuation &amp; Anomaly Screener</div>'
        f'      <div class="topbar-sub">Hanoi University of Science and Technology · Introduction to Data Science · Group 14</div>'
        f'    </div>'
        f'  </div>'
        f'  <div class="topbar-meta">'
        f'    <span class="meta-chip">Bundle <strong>LightGBM v2</strong> ({n_features} features)</span>'
        f'    <span class="meta-chip">Corpus <strong>100,887</strong> listings · 8 markets</span>'
        f'    <span class="meta-chip">Scope <strong>Advertised prices</strong> (2026-10)</span>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _render_sidebar(catalog: dict, horizontal_logo: Path | None) -> None:
    meta = catalog["metadata"]
    val_full = (meta.get("metrics") or {}).get("val_full") or {}
    val_clean = (meta.get("metrics") or {}).get("val_clean") or {}
    quant = meta.get("quantiles") or {}
    rows = meta.get("rows") or {}

    if horizontal_logo is not None and horizontal_logo.exists():
        st.logo(str(horizontal_logo), size="large")

    with st.sidebar:
        st.markdown('<div class="sb-section-title sb-section-title-first">Frozen Model Snapshot</div>', unsafe_allow_html=True)
        st.markdown(
            f'<table class="kv-table">'
            f'<tr><td class="kv-key">Estimator</td><td class="kv-val">LightGBM v2</td></tr>'
            f'<tr><td class="kv-key">Feature Count</td><td class="kv-val">{len(meta.get("features", []))}</td></tr>'
            f'<tr><td class="kv-key">Train / Val Split</td><td class="kv-val">{rows.get("train", 0):,} / {rows.get("val", 0):,}</td></tr>'
            f'<tr><td class="kv-key">Val R² (log)</td><td class="kv-val">{val_full.get("r2_log", 0):.4f}</td></tr>'
            f'<tr><td class="kv-key">Val MAPE (all)</td><td class="kv-val">{val_full.get("mape", 0):.2%}</td></tr>'
            f'<tr><td class="kv-key">Val MAPE (clean)</td><td class="kv-val">{val_clean.get("mape", 0):.2%}</td></tr>'
            f'<tr><td class="kv-key">P10–P90 Coverage</td><td class="kv-val">{quant.get("val_coverage", 0):.2%}</td></tr>'
            f'<tr><td class="kv-key">Bundle Commit</td><td class="kv-val"><code>{html.escape(str(meta.get("git_commit", ""))[:7])}</code></td></tr>'
            f'</table>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="scope-note">'
            '<strong>Valuation Scope:</strong> Estimates represent marketplace <em>asking prices</em> '
            'from the 2026-10-29/30 snapshot, not negotiated closing transaction prices. '
            'Serving reads only <code>models/v2/</code> with zero training-data access.'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sb-section-title">Workspace Modules</div>', unsafe_allow_html=True)
        st.markdown(
            '<table class="kv-table">'
            '<tr><td class="kv-key">01</td><td class="kv-val" style="text-align:left;">Single-vehicle valuation &amp; risk</td></tr>'
            '<tr><td class="kv-key">02</td><td class="kv-val" style="text-align:left;">Batch CSV listing screening</td></tr>'
            '<tr><td class="kv-key">03</td><td class="kv-val" style="text-align:left;">Marketplace &amp; regional indexes</td></tr>'
            '<tr><td class="kv-key">04</td><td class="kv-val" style="text-align:left;">Model card &amp; structural limits</td></tr>'
            '</table>',
            unsafe_allow_html=True,
        )


def _render_valuation_tab(predictor: Predictor, catalog: dict) -> None:
    _ensure_state(catalog)

    # Compact Preset Bar
    bar_cols = st.columns([0.85, 1.0, 1.0, 1.0, 1.0], gap="small")
    with bar_cols[0]:
        st.markdown(
            '<div style="padding-top:0.45rem;font-size:0.74rem;font-weight:600;'
            'text-transform:uppercase;letter-spacing:0.05em;color:#6E6E68;">Demo Scenarios</div>',
            unsafe_allow_html=True,
        )
    active_preset = None
    for col, preset in zip(bar_cols[1:], ui_helpers.PRESETS):
        is_active = st.session_state.get("ui_active_preset") == preset["id"]
        if is_active:
            active_preset = preset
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
    if active_preset:
        st.caption(f"Loaded scenario: **{active_preset['label']}** — {active_preset['caption']}")

    left_col, right_col = st.columns([0.94, 1.36], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown(
                '<div class="panel-header">Vehicle Specifications</div>'
                '<div class="panel-caption">Required fields: Brand, Model, and Manufacture Year. Blank optional fields are imputed from training statistics.</div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="group-label group-label-first">Identity</div>', unsafe_allow_html=True)

            brand_options = list(catalog["brands"]) + [ui_helpers.CUSTOM_BRAND_OPTION]
            if st.session_state["ui_brand"] not in brand_options:
                st.session_state["ui_brand"] = brand_options[0]

            selected_brand = st.selectbox(
                "Brand",
                options=brand_options,
                key="ui_brand",
                format_func=lambda b: (
                    b if b == ui_helpers.CUSTOM_BRAND_OPTION
                    else f"{b} ({catalog['brand_totals'].get(b, 0):,})"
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
                        else f"{m} ({model_counts.get(m, 0):,})"
                    ),
                )
                if selected_model == ui_helpers.CUSTOM_MODEL_OPTION:
                    model_value = st.text_input("Custom model name", key="ui_custom_model", placeholder="e.g. Yaris Cross")
                else:
                    model_value = selected_model

            trim_val = st.text_input(
                "Sub-model / Trim (optional)",
                key="ui_trim",
                placeholder="e.g. 2.0L Luxury, 1.4 AT Đặc biệt, 1.8HV",
            )

            st.markdown('<div class="group-label">Usage &amp; Market Location</div>', unsafe_allow_html=True)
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
                    "Odometer (km)",
                    min_value=0.0,
                    step=5000.0,
                    key="ui_mileage",
                    placeholder="Auto-impute if blank",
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

            st.markdown('<div class="group-label">Listing Price Check</div>', unsafe_allow_html=True)
            asking_val = st.number_input(
                "Seller Asking Price (VND — optional)",
                min_value=0.0,
                step=10_000_000.0,
                key="ui_asking",
                placeholder="Leave blank for valuation only",
                help="Supply an asking price to classify Fair / Bargain / Overpriced / Suspicious.",
            )

            with st.expander("Technical & seller attributes (optional)"):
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
        if not brand_value.strip() or not model_value.strip():
            with st.container(border=True):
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
        p10, p50, p90 = result.get("p10_vnd"), result.get("p50_vnd"), result.get("p90_vnd")
        width_ratio = ((p90 - p10) / result["price_vnd"]) if (p10 and p90 and result["price_vnd"]) else None
        assessment = result.get("assessment")

        # --- 1. Primary Valuation Sheet ---
        with st.container(border=True):
            if assessment is not None:
                meta = ui_helpers.ASSESSMENT_META[assessment["label"]]
                status_html = (
                    f'<div style="text-align:right;">'
                    f'<span class="status-pill" style="background:{meta["bg"]};border-color:{meta["border"]};color:{meta["fg"]};">'
                    f'{meta["glyph"]} {html.escape(assessment["label"])} · {html.escape(meta["title"])}'
                    f'</span>'
                    f'<div class="status-sub">Asking {ui_helpers.format_short_vnd(assessment["asking_vnd"])} '
                    f'(Δ = {assessment["delta"]:+.1%})</div></div>'
                )
                pos_label = {
                    "below_p10": "Below P10",
                    "above_p90": "Above P90",
                    "inside": "Inside P10–P90",
                    "below_band": "Below -15%",
                    "above_band": "Above +15%",
                }.get(assessment["band"], assessment["band"])
                pos_sub = f"Delta vs est.: {assessment['delta']:+.1%}"
            else:
                status_html = (
                    '<div style="text-align:right;">'
                    '<span class="status-pill" style="background:#FAFAF8;border-color:#D4D4CE;color:#52524E;">'
                    '○ Valuation Only</span>'
                    '<div class="status-sub">Enter asking price to screen</div></div>'
                )
                pos_label = ui_helpers.format_short_vnd(p50) if p50 else "N/A"
                pos_sub = "Median quantile (P50)"

            band_val = (
                f"{ui_helpers.format_short_vnd(p10).replace(' VND', '')} – {ui_helpers.format_short_vnd(p90)}"
                if p10 is not None and p90 is not None
                else "Unavailable"
            )
            band_sub = f"Width {width_ratio:.1%} · 80% conformal" if width_ratio is not None else "Fast bundle"
            support_sub = (
                f"Segment median {ui_helpers.format_short_vnd(seg_median)}"
                if seg_median
                else "Unseen nameplate (segment guess)"
            )

            st.markdown(
                f'<div class="val-header">'
                f'  <div>'
                f'    <div class="val-eyebrow">Estimated Advertised Price · {html.escape(brand_value.strip())} {html.escape(model_value.strip())} ({int(year_val)})</div>'
                f'    <div class="val-price">{ui_helpers.format_short_vnd(result["price_vnd"])}</div>'
                f'    <div class="val-exact">{ui_helpers.format_vnd(result["price_vnd"])}</div>'
                f'  </div>'
                f'  {status_html}'
                f'</div>'
                f'<div class="metrics-strip">'
                f'  <div class="metric-cell">'
                f'    <div class="metric-cell-label">Fair-Market Interval (P10–P90)</div>'
                f'    <div class="metric-cell-val">{band_val}</div>'
                f'    <div class="metric-cell-sub">{band_sub}</div>'
                f'  </div>'
                f'  <div class="metric-cell">'
                f'    <div class="metric-cell-label">Comparable Support</div>'
                f'    <div class="metric-cell-val">{train_count:,} training ads</div>'
                f'    <div class="metric-cell-sub">{support_sub}</div>'
                f'  </div>'
                f'  <div class="metric-cell">'
                f'    <div class="metric-cell-label">{"Band Position" if assessment else "Quantile Median (P50)"}</div>'
                f'    <div class="metric-cell-val">{pos_label}</div>'
                f'    <div class="metric-cell-sub">{pos_sub}</div>'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(charts.price_band_figure(result, seg_median), width="stretch")

        # --- 2. Anomaly & Screening Diagnostics ---
        with st.container(border=True):
            st.markdown('<div class="panel-header">Anomaly &amp; Reliability Diagnostics</div>', unsafe_allow_html=True)
            if assessment is not None:
                meta = ui_helpers.ASSESSMENT_META[assessment["label"]]
                flags_html = (
                    f' · Triggered flags: <code>{", ".join(assessment["flags"])}</code>'
                    if assessment["flags"]
                    else ""
                )
                st.markdown(
                    f'<div class="diag-summary"><strong>{meta["glyph"]} {assessment["label"]} ({meta["title"]}):</strong> '
                    f'{html.escape(meta["guidance"])}{flags_html}</div>',
                    unsafe_allow_html=True,
                )

            warnings = result.get("warnings", [])
            if not warnings:
                st.markdown(
                    '<div class="diag-ok">✓ No anomaly, data-quality, or sparse-support warnings raised for this listing.</div>',
                    unsafe_allow_html=True,
                )
            else:
                sev_styles = {
                    "high": ("#991B1B", "#FEF2F2", "#8F1D24"),
                    "medium": ("#92400E", "#FFFBEB", "#B45309"),
                    "low": ("#1E40AF", "#EFF6FF", "#1D4ED8"),
                }
                for w in warnings:
                    fg, badge_bg, border = sev_styles.get(w["severity"], sev_styles["low"])
                    info = ui_helpers.WARNING_CATALOG.get(w["code"], {})
                    title = info.get("title", w["code"])
                    st.markdown(
                        f'<div class="diag-row" style="border-left-color:{border};">'
                        f'<span class="diag-sev" style="background:{badge_bg};color:{fg};">{w["severity"].upper()}</span>'
                        f'<strong>{html.escape(title)}</strong> (<code>{html.escape(w["code"])}</code>) — '
                        f'{html.escape(w["message"])}</div>',
                        unsafe_allow_html=True,
                    )

        # --- 3. Analytical Drill-Down (Inline Tabs) ---
        with st.container(border=True):
            st.markdown('<div class="panel-header">Analytical Sensitivity &amp; Inference Trace</div>', unsafe_allow_html=True)
            trace = result.get("trace", {})
            sub_yr, sub_km, sub_trace = st.tabs([
                "Depreciation (Year)",
                "Usage (Odometer)",
                "Inference Trace",
            ])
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
            with sub_trace:
                imputed = trace.get("imputed") or []
                imputed_str = ", ".join(imputed) if imputed else "None (all provided)"
                st.markdown(
                    f'<table class="kv-table">'
                    f'<tr><td class="kv-key">Parsed Trim Rank</td><td class="kv-val"><code>{html.escape(str(trace.get("trim_rank", "unknown")))}</code></td></tr>'
                    f'<tr><td class="kv-key">Engine Parsed from Badge</td><td class="kv-val">{"Yes" if trace.get("engine_parsed") else "No"}</td></tr>'
                    f'<tr><td class="kv-key">Canonical Model</td><td class="kv-val"><code>{html.escape(str(trace.get("model_canonical") or "-"))}</code></td></tr>'
                    f'<tr><td class="kv-key">Extracted Variant Tokens</td><td class="kv-val"><code>{html.escape(str(trace.get("variant_tokens") or "none"))}</code></td></tr>'
                    f'<tr><td class="kv-key">Auto-Imputed Fields</td><td class="kv-val"><code>{html.escape(imputed_str)}</code></td></tr>'
                    f'</table>',
                    unsafe_allow_html=True,
                )


def _render_batch_tab(predictor: Predictor) -> None:
    with st.container(border=True):
        st.markdown(
            '<div class="panel-header">Batch CSV Listing Screener</div>'
            '<div class="panel-caption">Upload raw listings (required: <code>brand</code>, <code>model</code>, '
            '<code>manufacture_year</code>; optional <code>price_vnd</code> enables anomaly classification), '
            'or run the built-in 6-listing sample.</div>',
            unsafe_allow_html=True,
        )
        u_col, s_col, d_col = st.columns([2.2, 1.0, 1.0], gap="medium")
        sample_csv = ui_helpers.sample_batch_csv()
        with u_col:
            uploaded = st.file_uploader("Upload listings CSV", type=["csv"], key="batch_uploader", label_visibility="collapsed")
        with s_col:
            use_sample = st.button("Load 6-Listing Sample", type="primary", width="stretch")
        with d_col:
            st.download_button(
                "Download Template CSV",
                data=sample_csv.encode("utf-8-sig"),
                file_name="sample_used_cars.csv",
                mime="text/csv",
                width="stretch",
            )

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

    st.markdown(
        f'<div class="metrics-strip metrics-strip-5">'
        f'  <div class="metric-cell"><div class="metric-cell-label">Total Listings</div>'
        f'    <div class="metric-cell-val">{summary["total"]:,}</div>'
        f'    <div class="metric-cell-sub">Invalid: {summary["invalid"]:,}</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">● Fair Market</div>'
        f'    <div class="metric-cell-val">{summary["fair"]:,}</div>'
        f'    <div class="metric-cell-sub">Inside P10–P90</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">▼ Below / ▲ Above</div>'
        f'    <div class="metric-cell-val">{summary["bargain"]:,} / {summary["overpriced"]:,}</div>'
        f'    <div class="metric-cell-sub">Bargain / Overpriced</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">◆ Suspicious</div>'
        f'    <div class="metric-cell-val">{summary["suspicious"]:,}</div>'
        f'    <div class="metric-cell-sub">Deposit or structural flag</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">Any Warning</div>'
        f'    <div class="metric-cell-val">{summary["with_warnings"]:,}</div>'
        f'    <div class="metric-cell-sub">Quality or coverage flag</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    left_b, right_b = st.columns([0.92, 2.08], gap="large")
    with left_b:
        with st.container(border=True):
            st.markdown('<div class="panel-header">Classification Mix</div>', unsafe_allow_html=True)
            st.plotly_chart(charts.batch_assessment_figure(summary), width="stretch")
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

    col_cfg = {
        "manufacture_year": st.column_config.NumberColumn("Year", format="plain", alignment="right"),
        "mileage_km": st.column_config.NumberColumn("Odometer (km)", format="localized", alignment="right"),
        "asking_vnd": st.column_config.NumberColumn("Asking (VND)", format="localized", alignment="right"),
        "price_vnd": st.column_config.NumberColumn("Estimated (VND)", format="localized", alignment="right"),
        "p10_vnd": st.column_config.NumberColumn("P10 (VND)", format="localized", alignment="right"),
        "p90_vnd": st.column_config.NumberColumn("P90 (VND)", format="localized", alignment="right"),
    }

    with right_b:
        with st.container(border=True):
            h_col, btn_col = st.columns([2.2, 1.0])
            with h_col:
                st.markdown(
                    f'<div class="panel-header">Screened Listings ({len(view):,} shown)</div>',
                    unsafe_allow_html=True,
                )
            with btn_col:
                st.download_button(
                    "Export Scored CSV",
                    data=scored.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"scored_{source_name or 'listings.csv'}",
                    mime="text/csv",
                    width="stretch",
                )
            st.dataframe(view, width="stretch", hide_index=True, column_config=col_cfg)


def _render_market_tab(catalog: dict, tables: dict[str, pd.DataFrame]) -> None:
    top_df = tables["top_nameplates"]

    f1, f2 = st.columns([1.1, 2.4], gap="large")
    with f1:
        brand_filter = st.selectbox(
            "Filter Nameplates by Brand",
            options=["All Brands"] + list(catalog["brands"]),
            key="market_brand_filter",
        )
    filtered = top_df if brand_filter == "All Brands" else top_df[top_df["brand"] == brand_filter]
    top_slice = filtered.head(15).copy()

    c_bar, c_tbl = st.columns([1.28, 1.02], gap="large")
    with c_bar:
        with st.container(border=True):
            st.plotly_chart(
                charts.horizontal_bar_figure(
                    top_slice,
                    x_col="train_rows",
                    y_col="nameplate",
                    title=f"Top {len(top_slice)} Nameplates by Training Volume ({brand_filter})",
                    x_title="Training Listings",
                    color="#8F1D24",
                    height=410,
                ),
                width="stretch",
            )
    with c_tbl:
        with st.container(border=True):
            st.markdown('<div class="panel-header">Nameplate Volume &amp; Median Price</div>', unsafe_allow_html=True)
            display_tbl = top_slice[["nameplate", "train_rows", "median_price_vnd"]].rename(columns={
                "nameplate": "Nameplate",
                "train_rows": "Train Ads",
                "median_price_vnd": "Median Asking (VND)",
            })
            st.dataframe(
                display_tbl,
                width="stretch",
                height=372,
                hide_index=True,
                column_config={
                    "Train Ads": st.column_config.NumberColumn(format="localized", alignment="right"),
                    "Median Asking (VND)": st.column_config.NumberColumn(format="localized", alignment="right"),
                },
            )

    m1, m2 = st.columns(2, gap="large")
    with m1:
        with st.container(border=True):
            ret_df = tables["brand_retention"].head(15)
            st.plotly_chart(
                charts.horizontal_bar_figure(
                    ret_df,
                    x_col="retention_rate",
                    y_col="brand",
                    title="Cross-Sectional Brand Retention Rate (Age 5–6 vs. Age 1–2)",
                    x_title="Median Price Ratio (higher = stronger retention)",
                    color="#3F3F46",
                    height=390,
                ),
                width="stretch",
            )
            st.caption(
                "Cross-sectional ratio across distinct vehicles listed in 2026-10 "
                "(brands with >= 20 listings in both age bands), not a single-car lifecycle trace."
            )
    with m2:
        with st.container(border=True):
            prov_view = st.radio(
                "Province Index View",
                options=["Top 15 Highest-Priced", "Bottom 10 Lowest-Priced"],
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
                    color="#8F1D24",
                    height=355,
                ),
                width="stretch",
            )

    with st.expander("Exploratory Data Analysis Archive (100,887 Merged Listings)"):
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
    params = meta.get("params") or {}

    st.markdown(
        f'<div class="metrics-strip metrics-strip-5">'
        f'  <div class="metric-cell"><div class="metric-cell-label">Val R² (log)</div>'
        f'    <div class="metric-cell-val">{val_full.get("r2_log", 0):.4f}</div>'
        f'    <div class="metric-cell-sub">Clean: {val_clean.get("r2_log", 0):.4f}</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">Val MAPE (all / clean)</div>'
        f'    <div class="metric-cell-val">{val_full.get("mape", 0):.2%} / {val_clean.get("mape", 0):.2%}</div>'
        f'    <div class="metric-cell-sub">Median APE: {val_full.get("median_ape", 0):.2%}</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">Conformal P10–P90</div>'
        f'    <div class="metric-cell-val">{quant.get("val_coverage", 0):.2%}</div>'
        f'    <div class="metric-cell-sub">Target 80% · Width {ui_helpers.format_short_vnd(quant.get("val_band_median_width_vnd"))}</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">Grouped Split</div>'
        f'    <div class="metric-cell-val">{rows.get("train", 0):,} / {rows.get("val", 0):,}</div>'
        f'    <div class="metric-cell-sub">75,496 duplicate groups</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">v1 Test Freeze</div>'
        f'    <div class="metric-cell-val">0.9487 / 10.9%</div>'
        f'    <div class="metric-cell-sub">14,980 rows (spent once)</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown('<div class="panel-header">Validation Diagnostics &amp; Feature Importance</div>', unsafe_allow_html=True)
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

    st.markdown('<div class="group-label" style="margin-top:1rem;">Technical Configuration &amp; Structural Limitations</div>', unsafe_allow_html=True)
    spec_col, lim_col = st.columns([0.9, 1.6], gap="large")
    with spec_col:
        with st.container(border=True):
            st.markdown('<div class="panel-header">Bundle Specification</div>', unsafe_allow_html=True)
            st.markdown(
                f'<table class="kv-table">'
                f'<tr><td class="kv-key">Architecture</td><td class="kv-val">LightGBM Regressor</td></tr>'
                f'<tr><td class="kv-key">Target</td><td class="kv-val"><code>{html.escape(str(meta.get("target", "log1p(price_vnd)")))}</code></td></tr>'
                f'<tr><td class="kv-key">Sample Weighting</td><td class="kv-val">1/k repeat ads ({meta.get("metrics", {}).get("weighted_rows", 0):,} rows)</td></tr>'
                f'<tr><td class="kv-key">Trees / LR / Leaves</td><td class="kv-val">{params.get("n_estimators", 300)} / {params.get("learning_rate", 0.06)} / {params.get("num_leaves", 63)}</td></tr>'
                f'<tr><td class="kv-key">OOF Calibration Shifts</td><td class="kv-val">{quant.get("calibration", {}).get("shift_low_log", 0):+.4f} / {quant.get("calibration", {}).get("shift_high_log", 0):+.4f}</td></tr>'
                f'<tr><td class="kv-key">Serving Parity</td><td class="kv-val">9.54e-09 max rel. error</td></tr>'
                f'</table>',
                unsafe_allow_html=True,
            )

    with lim_col:
        limits = [
            ("01", "Advertised vs. Transaction Price",
             "All 100,887 records capture seller asking prices from one snapshot (2026-10-29/30); agreed transaction prices are never published."),
            ("02", "Missing Specs & Vehicle History",
             "Engine capacity (61.2%) and trim (55.7%) are frequently absent upstream, and listings carry no accident, flood, or service history."),
            ("03", "Sub-300M Ad Noise",
             "Listings under 300M VND show 21.9% MAPE overall vs. 16.0% after removing deposit baits and placeholder odometers."),
            ("04", "Sparse & Unseen Nameplates",
             "Zero-shot nameplates (2.3% of val) reach 29.8% MAPE and 51% band coverage; the screener flags these explicitly."),
        ]
        for idx in range(0, len(limits), 2):
            c_a, c_b = st.columns(2, gap="medium")
            for col, (num, title, body) in zip((c_a, c_b), limits[idx:idx + 2]):
                with col:
                    st.markdown(
                        f'<div class="limit-box"><div class="limit-num">LIMITATION {num}</div>'
                        f'<div class="limit-title">{title}</div>'
                        f'<p class="limit-body">{body}</p></div>',
                        unsafe_allow_html=True,
                    )


def main() -> None:
    st.markdown(DESIGN_SYSTEM_CSS, unsafe_allow_html=True)

    bundle_dir = DEFAULT_BUNDLE
    if not (bundle_dir / "model_point.joblib").exists():
        st.error(
            f"Missing frozen model bundle at `{bundle_dir}`. "
            "Download `04_models/2026-11-15_v2/` from Google Drive as documented in "
            "`docs/data_handover.md` and restart the app."
        )
        st.stop()

    emblem_logo = ui_helpers.find_logo_path(ASSETS_DIR, variant="emblem")
    horizontal_logo = ui_helpers.find_logo_path(ASSETS_DIR, variant="horizontal")

    predictor = load_predictor(str(bundle_dir))
    catalog = get_catalog(str(bundle_dir))
    tables = get_market_tables(str(bundle_dir))

    _render_header(catalog, emblem_logo)
    _render_sidebar(catalog, horizontal_logo)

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
