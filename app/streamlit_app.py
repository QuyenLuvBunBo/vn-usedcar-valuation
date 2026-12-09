"""Vietnam Used-Car Valuation & Anomaly Screening Platform (Streamlit UI v2).

Reads only the frozen serving bundle under `models/v2/` and static figures under
`docs/figures/` — zero access to `data/master/`.

Run:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import html
import json
import sys
import time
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
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=Inter:wght@400;500;600;700&display=swap');

:root {
    --bg-canvas: #F5F2EC;
    --bg-surface: #FFFFFF;
    --bg-ivory: #FAF8F4;
    --bg-charcoal: #18191C;
    --bg-charcoal-soft: #222429;
    --border-hairline: #E6E1D7;
    --border-strong: #D2CBBF;
    --ink-primary: #171717;
    --ink-secondary: #4C4B47;
    --ink-muted: #76736D;
    --ink-ivory: #FAF8F4;
    --ink-ivory-muted: #C8C2B6;
    --accent: #7D1722;
    --accent-hover: #62111A;
    --accent-tint: #FAF1F2;
    --gold: #A98647;
    --radius-sm: 6px;
    --radius-md: 8px;
    --radius-lg: 10px;
    --font-display: "Cormorant Garamond", Georgia, "Times New Roman", serif;
    --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

html {
    scroll-behavior: smooth;
}

html, body, [class*="css"] {
    font-family: var(--font-sans);
    color: var(--ink-primary);
    line-height: 1.5;
}

.scroll-anchor {
    scroll-margin-top: 1.5rem;
    height: 0;
}

[data-testid="stAppViewContainer"] {
    background-color: var(--bg-canvas);
    scrollbar-gutter: stable;
}

/* Remove Streamlit's default stale-element fade when switching tabs or rerunning */
[data-stale="true"],
[data-testid="stElementContainer"][data-stale="true"] {
    opacity: 1 !important;
    transition: none !important;
}

/* Hide Streamlit deployment chrome & collapsed-sidebar duplicate logo */
[data-testid="stDecoration"],
[data-testid="stAppDeployButton"],
.stAppDeployButton,
[data-testid="stMainMenu"],
#MainMenu,
[data-testid="stToolbarActions"],
[data-testid="stHeaderLogoContainer"],
[data-testid="stHeaderLogo"],
[data-testid="stHeader"] [data-testid="stLogo"],
footer {
    display: none !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
}

.block-container {
    padding-top: 1.25rem;
    padding-bottom: 2.75rem;
    max-width: 1360px;
}

/* --- Editorial Brand Header --- */
.app-topbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.9rem 1.5rem;
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-top: 2px solid var(--accent);
    border-radius: var(--radius-md);
    padding: 0.95rem 1.4rem;
    margin-bottom: 0.9rem;
}
.topbar-brand {
    display: flex;
    align-items: center;
    gap: 0.85rem;
    min-inline-size: 0;
}
.topbar-crest {
    height: 50px;
    width: auto;
    display: block;
    flex-shrink: 0;
}
.topbar-monogram {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 46px;
    height: 46px;
    border-radius: var(--radius-sm);
    background: var(--accent);
    color: #FFFFFF;
    font-family: var(--font-display);
    font-weight: 700;
    font-size: 1.15rem;
    letter-spacing: 0.04em;
    flex-shrink: 0;
}
.topbar-divider {
    width: 1px;
    height: 40px;
    background: var(--border-hairline);
    flex-shrink: 0;
}
.topbar-titles {
    min-inline-size: 0;
}
.topbar-title {
    font-family: var(--font-display);
    font-size: clamp(1.28rem, 1.02rem + 0.45vw, 1.54rem);
    font-weight: 700;
    letter-spacing: -0.01em;
    color: var(--ink-primary);
    line-height: 1.12;
    text-wrap: balance;
}
.topbar-sub {
    font-size: 0.74rem;
    font-weight: 500;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--ink-muted);
    margin-top: 0.2rem;
}
.topbar-colophon {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45rem 0.85rem;
    font-variant-numeric: tabular-nums;
}
.colophon-item {
    display: flex;
    flex-direction: column;
    padding-left: 0.75rem;
    border-left: 1px solid var(--border-hairline);
}
.colophon-k {
    font-size: 0.62rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--ink-muted);
    line-height: 1.2;
}
.colophon-v {
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--ink-primary);
    margin-top: 0.08rem;
    white-space: nowrap;
}

/* --- Editorial Navigation Tabs --- */
[data-testid="stTabs"] [data-baseweb="tab-list"],
[data-testid="stTabs"] [role="tablist"] {
    gap: 2.25rem !important;
    border-bottom: 1px solid var(--border-hairline);
    margin-bottom: 1.15rem;
}
[data-testid="stTabs"] button[data-baseweb="tab"],
[data-testid="stTabs"] button[role="tab"] {
    border-radius: 0 !important;
    padding: 0.65rem 0.35rem !important;
    font-size: 0.92rem !important;
    font-weight: 500;
    color: var(--ink-muted);
    background: transparent !important;
    border-bottom: 2px solid transparent;
    letter-spacing: 0.01em;
}
[data-testid="stTabs"] button[data-baseweb="tab"] p,
[data-testid="stTabs"] button[role="tab"] p {
    font-size: 0.92rem !important;
    margin: 0 !important;
}
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"],
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: var(--ink-primary);
    font-weight: 600;
    border-bottom: 2px solid var(--accent);
}

/* --- Editorial Hero Stage --- */
.st-key-hero_stage {
    position: relative;
    overflow: hidden;
    border-radius: var(--radius-lg);
    border: 1px solid #2A2C32;
    background-color: var(--bg-charcoal);
    background-size: cover;
    background-position: 78% 58%;
    padding: 2.1rem 2.35rem 2.05rem 2.35rem !important;
    margin-bottom: 1.35rem;
    gap: 0.95rem !important;
}
.st-key-hero_stage [data-testid="stElementContainer"] {
    margin: 0 !important;
}
.hero-copy {
    max-width: 52ch;
}
.hero-kicker {
    font-size: 0.71rem;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #C4A15E;
    margin-bottom: 0.55rem;
}
[data-testid="stMarkdownContainer"] h1.hero-title {
    font-family: var(--font-display) !important;
    font-size: clamp(2.05rem, 1.5rem + 1.25vw, 2.6rem) !important;
    font-weight: 600 !important;
    line-height: 1.07 !important;
    letter-spacing: -0.015em !important;
    color: #FAF8F4 !important;
    margin: 0 !important;
    padding: 0 !important;
    text-wrap: balance;
}
.hero-deck {
    font-size: 0.94rem;
    color: #D9D3C7;
    line-height: 1.55;
    margin: 0.7rem 0 0 0;
    max-width: 44ch;
    text-wrap: pretty;
}
.st-key-hero_actions {
    gap: 0.75rem !important;
    align-items: center !important;
    margin-top: 0.2rem;
}
.st-key-hero_actions > div {
    flex: 0 0 auto !important;
    width: auto !important;
}
.hero-cta-primary {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: 38px;
    padding: 0.54rem 1.2rem;
    border-radius: 5px;
    background: var(--accent);
    border: 1px solid #96222E;
    color: #FAF8F4 !important;
    font-size: 0.84rem;
    font-weight: 500;
    line-height: 1.25;
    text-decoration: none !important;
    white-space: nowrap;
    transition: background-color 140ms ease, border-color 140ms ease;
}
.hero-cta-primary:hover {
    background: #921C29;
    border-color: #AD2A38;
    color: #FFFFFF !important;
}
.st-key-hero_actions button {
    min-height: 38px !important;
    padding: 0.5rem 1.2rem !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    border-radius: 5px !important;
    background: rgba(250, 248, 244, 0.06) !important;
    border: 1px solid rgba(250, 248, 244, 0.36) !important;
    color: #FAF8F4 !important;
    white-space: nowrap !important;
}
.st-key-hero_actions button:hover {
    background: rgba(250, 248, 244, 0.14) !important;
    border-color: rgba(250, 248, 244, 0.65) !important;
    color: #FFFFFF !important;
}
@media (max-width: 780px) {
    .st-key-hero_stage {
        padding: 1.5rem 1.35rem !important;
        background-position: 68% center;
    }
}

/* --- Editorial Section Headers --- */
.section-opener {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 0.5rem 1.25rem;
    border-bottom: 1px solid var(--border-hairline);
    padding-bottom: 0.55rem;
    margin: 0.2rem 0 0.95rem 0;
}
.section-kicker {
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--accent);
}
[data-testid="stMarkdownContainer"] h2.section-heading {
    font-family: var(--font-display) !important;
    font-size: clamp(1.42rem, 1.18rem + 0.55vw, 1.78rem) !important;
    font-weight: 700 !important;
    color: var(--ink-primary) !important;
    line-height: 1.14 !important;
    margin: 0.12rem 0 0 0 !important;
    padding: 0 !important;
    text-wrap: balance;
}
.section-note {
    font-size: 0.83rem;
    color: var(--ink-secondary);
    max-width: 65ch;
    margin: 0.25rem 0 0 0;
    text-wrap: pretty;
}
.section-aside {
    font-size: 0.78rem;
    color: var(--ink-muted);
    font-variant-numeric: tabular-nums;
}

/* --- Quick Demo Vehicle Cards --- */
.scenario-card {
    background: var(--bg-surface);
    border: 2px solid var(--border-hairline);
    border-radius: var(--radius-md);
    overflow: hidden;
    margin-bottom: 0.45rem;
    transition: border-color 150ms ease, background-color 150ms ease;
}
.scenario-card.is-active {
    border-color: var(--accent);
    background: var(--bg-ivory);
}
.sc-media-wrap {
    position: relative;
    background: #EAE5DC;
    border-bottom: 1px solid var(--border-hairline);
}
.sc-img {
    display: block;
    width: 100%;
    aspect-ratio: 16 / 10;
    object-fit: cover;
}
.sc-placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
    aspect-ratio: 16 / 10;
    background: linear-gradient(135deg, #EAE5DC 0%, #DFD8CC 100%);
    font-family: var(--font-display);
    font-size: 1.15rem;
    font-weight: 600;
    color: var(--ink-secondary);
}
.sc-year {
    position: absolute;
    top: 0.5rem;
    left: 0.5rem;
    background: rgba(24, 25, 28, 0.86);
    color: var(--ink-ivory);
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    padding: 0.15rem 0.45rem;
    border-radius: 4px;
    font-variant-numeric: tabular-nums;
}
.sc-badge {
    position: absolute;
    top: 0.5rem;
    right: 0.5rem;
    font-size: 0.68rem;
    font-weight: 600;
    padding: 0.15rem 0.48rem;
    border-radius: 4px;
    border: 1px solid;
    letter-spacing: 0.01em;
}
.sc-badge-fair {
    background: #F0FDF4;
    color: #166534;
    border-color: #BBF7D0;
}
.sc-badge-info {
    background: #EFF6FF;
    color: #1D4ED8;
    border-color: #BFDBFE;
}
.sc-badge-danger {
    background: #FFF1F2;
    color: #881337;
    border-color: #FECDD3;
}
.sc-badge-warn {
    background: #FFF7ED;
    color: #9A3412;
    border-color: #FED7AA;
}
.sc-body {
    padding: 0.7rem 0.85rem 0.75rem 0.85rem;
    min-block-size: 5.65rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.sc-title-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.4rem;
}
[data-testid="stMarkdownContainer"] h3.sc-title {
    font-family: var(--font-display) !important;
    font-size: 1.22rem !important;
    font-weight: 700 !important;
    color: var(--ink-primary) !important;
    line-height: 1.15 !important;
    margin: 0 !important;
    padding: 0 !important;
}
.sc-active-dot {
    font-size: 0.68rem;
    font-weight: 600;
    color: var(--accent);
    white-space: nowrap;
}
.sc-sub {
    font-size: 0.77rem;
    color: var(--ink-secondary);
    line-height: 1.4;
    margin: 0.28rem 0 0 0;
}

/* --- Bordered Panels & Form Controls (shadcn-inspired, restrained) --- */
[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: none !important;
}
[class*="st-key-balanced_"] > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-hairline) !important;
    border-radius: var(--radius-md) !important;
    padding: 1.05rem 1.15rem !important;
    box-shadow: none !important;
}
[class*="st-key-model_spec_row"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {
    height: 100% !important;
    display: flex !important;
    flex-direction: column !important;
}
[class*="st-key-model_spec_row"] [data-testid="stElementContainer"]:has(.limits-grid),
[data-testid="stMarkdownContainer"]:has(.limits-grid) {
    flex: 1 1 auto !important;
    height: 100% !important;
    margin-bottom: 0 !important;
}
[class*="st-key-model_spec_row"] .kv-table td {
    padding: 0.28rem 0;
}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div,
.stNumberInput input,
.stTextInput input {
    border-radius: var(--radius-sm) !important;
    border-color: var(--border-strong) !important;
    font-size: 0.88rem !important;
    background-color: var(--bg-surface) !important;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: var(--radius-sm) !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    padding: 0.42rem 0.75rem !important;
    transition: background-color 140ms ease, border-color 140ms ease, color 140ms ease;
}

.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
    background-color: var(--accent) !important;
    border-color: var(--accent) !important;
    color: #FFFFFF !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
    background-color: var(--accent-hover) !important;
    border-color: var(--accent-hover) !important;
}

.stButton > button[kind="secondary"],
.stButton > button[data-testid="stBaseButton-secondary"] {
    background-color: var(--bg-surface) !important;
    border-color: var(--border-strong) !important;
    color: var(--ink-primary) !important;
}
.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="stBaseButton-secondary"]:hover {
    border-color: var(--accent) !important;
    color: var(--accent) !important;
    background-color: var(--accent-tint) !important;
}

/* Override secondary button rule inside Hero CTA row */
.st-key-hero_actions .stButton > button,
.st-key-hero_actions .stButton > button[kind="secondary"],
.st-key-hero_actions .stButton > button[data-testid="stBaseButton-secondary"] {
    min-height: 38px !important;
    padding: 0.5rem 1.2rem !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    border-radius: 5px !important;
    background-color: rgba(250, 248, 244, 0.08) !important;
    border: 1px solid rgba(250, 248, 244, 0.42) !important;
    color: #FAF8F4 !important;
    white-space: nowrap !important;
}
.st-key-hero_actions .stButton > button:hover,
.st-key-hero_actions .stButton > button[kind="secondary"]:hover,
.st-key-hero_actions .stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background-color: rgba(250, 248, 244, 0.16) !important;
    border-color: rgba(250, 248, 244, 0.72) !important;
    color: #FFFFFF !important;
}

.panel-header {
    font-family: var(--font-display);
    font-size: 1.24rem;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.15;
    margin-bottom: 0.2rem;
}
.panel-caption {
    font-size: 0.81rem;
    color: var(--ink-muted);
    margin-bottom: 0.8rem;
    line-height: 1.42;
}
.group-label {
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--ink-muted);
    border-bottom: 1px solid var(--border-hairline);
    padding-bottom: 0.25rem;
    margin: 0.9rem 0 0.55rem 0;
}
.group-label-first {
    margin-top: 0.1rem;
}

/* --- Valuation Result Dossier Showcase --- */
.val-dossier-top {
    background: var(--bg-charcoal);
    color: var(--ink-ivory);
    border-top: 2px solid var(--gold);
    border-radius: var(--radius-sm) var(--radius-sm) 0 0;
    padding: 1.1rem 1.2rem 1rem 1.2rem;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-start;
    gap: 0.85rem 1.25rem;
}
.val-eyebrow {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 0.25rem;
}
.val-price {
    font-family: var(--font-display);
    font-size: clamp(2.15rem, 1.7rem + 1.15vw, 2.75rem);
    font-weight: 700;
    letter-spacing: -0.015em;
    color: var(--ink-ivory);
    line-height: 1.04;
    font-variant-numeric: tabular-nums;
}
.val-exact {
    font-size: 0.82rem;
    color: var(--ink-ivory-muted);
    margin-top: 0.28rem;
    font-variant-numeric: tabular-nums;
}
.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    border: 1px solid;
    border-radius: var(--radius-sm);
    padding: 0.3rem 0.68rem;
    font-size: 0.81rem;
    font-weight: 600;
    white-space: nowrap;
}
.status-sub {
    font-size: 0.77rem;
    color: var(--ink-ivory-muted);
    margin-top: 0.34rem;
    text-align: right;
    font-variant-numeric: tabular-nums;
}
.metrics-strip {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    background: var(--bg-ivory);
    border-top: 1px solid var(--border-hairline);
    border-bottom: 1px solid var(--border-hairline);
    margin: 0 0 0.55rem 0;
}
.metrics-strip-4 {
    grid-template-columns: repeat(4, minmax(0, 1fr));
    border: 1px solid var(--border-hairline);
    border-top: 2px solid var(--bg-charcoal);
    border-radius: var(--radius-md);
    background: var(--bg-surface);
    margin: 0 0 1rem 0;
}
.metrics-strip-5 {
    grid-template-columns: repeat(5, minmax(0, 1fr));
    border: 1px solid var(--border-hairline);
    border-top: 2px solid var(--bg-charcoal);
    border-radius: var(--radius-md);
    background: var(--bg-surface);
    margin: 0 0 1rem 0;
}
.metric-cell {
    padding: 0.75rem 0.9rem;
    border-right: 1px solid var(--border-hairline);
    min-inline-size: 0;
}
.metric-cell:last-child {
    border-right: none;
}
.metric-cell-label {
    font-size: 0.69rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--ink-muted);
    margin-bottom: 0.2rem;
}
.metric-cell-val {
    font-size: 1.04rem;
    font-weight: 600;
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums;
}
.metric-cell-sub {
    font-size: 0.76rem;
    color: var(--ink-secondary);
    margin-top: 0.14rem;
    font-variant-numeric: tabular-nums;
}

@media (max-width: 820px) {
    .metrics-strip,
    .metrics-strip-4,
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
    .colophon-item {
        border-left: none;
        padding-left: 0;
    }
}

/* --- Diagnostics & Warning Rows --- */
.diag-summary {
    font-size: 0.86rem;
    color: var(--ink-secondary);
    margin-bottom: 0.6rem;
    line-height: 1.48;
}
.diag-ok {
    font-size: 0.84rem;
    color: #166534;
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
    border-radius: var(--radius-sm);
    padding: 0.6rem 0.85rem;
    margin: 0.2rem 0 0.25rem 0;
}
[data-testid="stMarkdownContainer"]:has(.diag-ok),
[data-testid="stMarkdownContainer"]:has(.diag-row),
[data-testid="stMarkdownContainer"]:has(.kv-table) {
    margin-bottom: 0 !important;
}
.diag-row {
    border-left: 3px solid;
    background: var(--bg-ivory);
    border-top: 1px solid var(--border-hairline);
    border-right: 1px solid var(--border-hairline);
    border-bottom: 1px solid var(--border-hairline);
    border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
    padding: 0.55rem 0.85rem;
    margin-bottom: 0.45rem;
    font-size: 0.84rem;
    line-height: 1.45;
}
.diag-sev {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.71rem;
    font-weight: 700;
    padding: 0.08rem 0.36rem;
    border-radius: 4px;
    margin-right: 0.42rem;
}

/* --- Editorial Ivory Sidebar --- */
[data-testid="stSidebar"] {
    background: var(--bg-ivory);
    border-right: 1px solid var(--border-hairline);
}
[data-testid="stSidebarHeader"] {
    padding: 0.7rem 0.75rem 0.65rem 1rem !important;
    height: auto !important;
    min-height: 0 !important;
    border-bottom: 1px solid var(--border-hairline);
    align-items: center !important;
}
[data-testid="stSidebarHeader"] [data-testid="stSidebarLogo"],
[data-testid="stSidebarHeader"] img {
    height: 44px !important;
    max-height: 48px !important;
    max-width: 210px !important;
    width: auto !important;
    object-fit: contain;
}
[data-testid="stSidebarUserContent"] {
    padding-top: 0.65rem !important;
}
.sb-section-title {
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--ink-muted);
    margin: 0.85rem 0 0.35rem 0;
}
.sb-section-title-first {
    margin-top: 0.1rem;
}
.kv-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.81rem;
}
.kv-table tr {
    border-bottom: 1px solid var(--border-hairline);
}
.kv-table tr:last-child {
    border-bottom: none;
}
.kv-table td {
    padding: 0.35rem 0;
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
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-left: 3px solid var(--gold);
    border-radius: var(--radius-sm);
    padding: 0.65rem 0.8rem;
    font-size: 0.79rem;
    color: var(--ink-secondary);
    line-height: 1.48;
    margin-top: 0.8rem;
}

/* --- Model Card Limitations Grid --- */
.limits-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.85rem;
    height: 100%;
    align-items: stretch;
}
.limit-box {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-top: 2px solid var(--gold);
    border-radius: var(--radius-md);
    padding: 0.95rem 1.05rem;
    margin-bottom: 0;
    height: 100%;
    display: flex;
    flex-direction: column;
}
@media (max-width: 780px) {
    .limits-grid {
        grid-template-columns: 1fr;
    }
}
.limit-num {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.73rem;
    font-weight: 700;
    color: var(--gold);
    letter-spacing: 0.06em;
}
.limit-title {
    font-family: var(--font-display);
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--ink-primary);
    margin: 0.18rem 0 0.32rem 0;
}
.limit-body {
    font-size: 0.83rem;
    color: var(--ink-secondary);
    line-height: 1.48;
    margin: 0;
    text-wrap: pretty;
}

@media (forced-colors: active) {
    .app-topbar,
    .scenario-card,
    .status-pill,
    .diag-row,
    .limit-box,
    .metrics-strip,
    .metrics-strip-4,
    .metrics-strip-5,
    .bs-standby-card,
    .rec-card {
        border: 1px solid CanvasText !important;
    }
}

/* --- Tab 1 Sub-Mode Switcher & Budget Search Reveal --- */
.st-key-workspace_mode_bar {
    max-width: 540px;
    background: var(--bg-ivory);
    border: 1px solid var(--border-hairline);
    border-radius: var(--radius-md);
    padding: 0.24rem;
    margin: 0.15rem 0 1.05rem 0;
}
.st-key-workspace_mode_bar .stButton > button {
    border-radius: var(--radius-sm) !important;
    padding: 0.44rem 0.85rem !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}
.st-key-workspace_mode_bar .stButton > button[kind="secondary"],
.st-key-workspace_mode_bar .stButton > button[data-testid="stBaseButton-secondary"] {
    background: transparent !important;
    border-color: transparent !important;
    color: var(--ink-secondary) !important;
}
.st-key-workspace_mode_bar .stButton > button[kind="secondary"]:hover,
.st-key-workspace_mode_bar .stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background: rgba(125, 23, 34, 0.07) !important;
    color: var(--accent) !important;
}

.bs-standby-card {
    background: linear-gradient(180deg, #FFFFFF 0%, var(--bg-ivory) 100%);
    border-top: 2px solid var(--gold);
    border-radius: var(--radius-sm);
    padding: 2.1rem 1.65rem;
    min-height: 360px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: flex-start;
    gap: 0.75rem;
}
.bs-standby-kicker {
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--gold);
}
.bs-standby-title {
    font-family: var(--font-display);
    font-size: 1.6rem;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.15;
    margin: 0;
}
.bs-standby-desc {
    font-size: 0.86rem;
    color: var(--ink-secondary);
    line-height: 1.5;
    max-width: 54ch;
    margin: 0;
}
.bs-query-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 0.42rem;
    margin-top: 0.25rem;
}
.bs-chip {
    background: var(--bg-surface);
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-sm);
    padding: 0.24rem 0.56rem;
    font-size: 0.77rem;
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums;
}
.bs-chip strong {
    color: var(--accent);
    font-weight: 600;
}

.bs-scan-banner {
    background: var(--bg-charcoal);
    color: var(--ink-ivory);
    border-top: 2px solid var(--gold);
    border-radius: var(--radius-md);
    padding: 1.15rem 1.25rem;
}
.bs-scan-label {
    font-size: 0.78rem;
    color: var(--ink-ivory);
    margin-bottom: 0.55rem;
    letter-spacing: 0.02em;
}
.bs-scan-track {
    width: 100%;
    height: 4px;
    background: rgba(250, 248, 244, 0.14);
    border-radius: 2px;
    overflow: hidden;
}
.bs-scan-bar {
    height: 100%;
    width: 55%;
    background: linear-gradient(90deg, var(--accent), var(--gold));
    animation: bsScanSlide 0.55s ease-in-out infinite alternate;
}
@keyframes bsScanSlide {
    from { transform: translateX(-25%); }
    to { transform: translateX(95%); }
}

.rec-cards-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
    align-items: stretch;
    margin: 0.25rem 0 0.85rem 0;
}
@media (max-width: 860px) {
    .rec-cards-grid {
        grid-template-columns: 1fr;
    }
}
.rec-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-top: 2px solid var(--gold);
    border-radius: var(--radius-md);
    padding: 0.88rem 0.95rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
}
.rec-card.rec-rank-1 {
    border-top: 3px solid var(--accent);
    background: #FFFFFF;
}
.rec-top-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.4rem;
    margin-bottom: 0.3rem;
}
.rec-rank-tag {
    font-size: 0.67rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--gold);
}
.rec-rank-1 .rec-rank-tag {
    color: var(--accent);
}
.rec-fit-pill {
    font-size: 0.71rem;
    font-weight: 600;
    color: var(--accent);
    background: var(--accent-tint);
    border: 1px solid rgba(125, 23, 34, 0.22);
    border-radius: var(--radius-sm);
    padding: 0.08rem 0.42rem;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}
.rec-title {
    font-family: var(--font-display);
    font-size: 1.18rem;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.16;
    margin: 0 0 0.38rem 0;
}
.rec-price {
    font-family: var(--font-display);
    font-size: 1.56rem;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.05;
    font-variant-numeric: tabular-nums;
}
.rec-band {
    font-size: 0.75rem;
    color: var(--ink-secondary);
    margin-top: 0.16rem;
    font-variant-numeric: tabular-nums;
}
.rec-specs {
    font-size: 0.74rem;
    color: var(--ink-muted);
    border-top: 1px solid var(--border-hairline);
    padding-top: 0.42rem;
    margin-top: 0.55rem;
    line-height: 1.4;
}

@keyframes editorialStageReveal {
    from { opacity: 0; transform: translate3d(0, 14px, 0); }
    to { opacity: 1; transform: translate3d(0, 0, 0); }
}
[class*="st-key-bs_reveal_s1_"],
[class*="st-key-bs_reveal_s2_"],
[class*="st-key-bs_reveal_s3_"],
[class*="st-key-sv_reveal_s1_"],
[class*="st-key-sv_reveal_s2_"],
[class*="st-key-sv_reveal_s3_"] {
    animation: editorialStageReveal 460ms cubic-bezier(0.22, 1, 0.36, 1) both;
    will-change: opacity, transform;
}
[class*="st-key-bs_reveal_s1_"],
[class*="st-key-sv_reveal_s1_"] { animation-delay: 20ms; }
[class*="st-key-bs_reveal_s2_"],
[class*="st-key-sv_reveal_s2_"] { animation-delay: 180ms; }
[class*="st-key-bs_reveal_s3_"],
[class*="st-key-sv_reveal_s3_"] { animation-delay: 340ms; }
@media (prefers-reduced-motion: reduce) {
    [class*="st-key-bs_reveal_s1_"],
    [class*="st-key-bs_reveal_s2_"],
    [class*="st-key-bs_reveal_s3_"],
    [class*="st-key-sv_reveal_s1_"],
    [class*="st-key-sv_reveal_s2_"],
    [class*="st-key-sv_reveal_s3_"] {
        animation: none !important;
        opacity: 1 !important;
        transform: none !important;
    }
}
[data-testid="stMarkdownContainer"]:has(.bs-standby-card),
[data-testid="stMarkdownContainer"]:has(.bs-scan-banner),
[data-testid="stMarkdownContainer"]:has(.rec-cards-grid) {
    margin-bottom: 0 !important;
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


@st.cache_data(show_spinner=False)
def load_image_uri(path_str: str | None) -> str | None:
    if not path_str:
        return None
    return ui_helpers.logo_data_uri(Path(path_str))


@st.cache_data(show_spinner=False)
def cached_what_if_year(
    bundle_path: str,
    record_json: str,
    year_min: int,
    year_max: int,
    span: int = 3,
) -> pd.DataFrame:
    predictor = load_predictor(bundle_path)
    record = json.loads(record_json)
    return ui_helpers.what_if_year_curve(
        predictor,
        record,
        year_min=year_min,
        year_max=year_max,
        span=span,
    )


@st.cache_data(show_spinner=False)
def cached_what_if_mileage(bundle_path: str, record_json: str) -> pd.DataFrame:
    predictor = load_predictor(bundle_path)
    record = json.loads(record_json)
    return ui_helpers.what_if_mileage_curve(predictor, record)


@st.cache_data(show_spinner=False)
def cached_brand_lineup(
    bundle_path: str,
    brand: str,
    year_min: int,
    year_max: int,
    model: str,
) -> pd.DataFrame:
    predictor = load_predictor(bundle_path)
    catalog = get_catalog(bundle_path)
    return ui_helpers.score_brand_lineup(
        predictor,
        catalog,
        brand,
        year_min,
        year_max,
        model=model,
    )


@st.cache_data(show_spinner=False)
def cached_brand_year_snapshot(bundle_path: str, spec_json: str) -> pd.DataFrame:
    predictor = load_predictor(bundle_path)
    catalog = get_catalog(bundle_path)
    spec = json.loads(spec_json)
    return ui_helpers.score_brand_year_snapshot(
        predictor,
        catalog,
        spec["brand"],
        int(spec["year"]),
        mileage_km=spec.get("mileage_km"),
        location_province=spec.get("location_province") or "",
        origin=spec.get("origin") or "",
        seller_type=spec.get("seller_type") or "",
        body_type=spec.get("body_type") or "",
        transmission=spec.get("transmission") or "",
        fuel_type=spec.get("fuel_type") or "",
        seats=spec.get("seats"),
        engine_capacity=spec.get("engine_capacity"),
        price_vnd=spec.get("price_vnd"),
    )


_FORM_STATE_KEYS = (
    "ui_brand",
    "ui_custom_brand",
    "ui_model",
    "ui_custom_model",
    "ui_trim",
    "ui_year",
    "ui_mileage",
    "ui_transmission",
    "ui_province",
    "ui_asking",
    "ui_engine",
    "ui_body",
    "ui_fuel",
    "ui_seats",
    "ui_origin",
    "ui_seller",
    "ui_active_preset",
    "ui_committed_spec",
    "ui_eval_seq",
    "ui_workspace_mode",
    "bs_brand",
    "bs_model",
    "bs_budget_m",
    "bs_years",
    "bs_body",
    "bs_trans",
    "bs_fuel",
    "bs_sort",
    "bs_committed_query",
    "bs_search_seq",
)
_MARKET_STATE_KEYS = ("market_brand_filter", "market_prov_view")


def _save_form_snapshot() -> None:
    saved = dict(st.session_state.get("_saved_form") or {})
    for key in _FORM_STATE_KEYS:
        if key in st.session_state:
            saved[key] = st.session_state[key]
    st.session_state["_saved_form"] = saved


def _save_market_snapshot() -> None:
    saved = dict(st.session_state.get("_saved_market") or {})
    for key in _MARKET_STATE_KEYS:
        if key in st.session_state:
            saved[key] = st.session_state[key]
    st.session_state["_saved_market"] = saved


def _norm_opt_num(val: object, *, as_int: bool = False) -> int | float | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    if num <= 0:
        return None
    return int(round(num)) if as_int else round(num, 4)


def _norm_opt_nonneg(val: object) -> float | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return round(num, 2) if num >= 0 else None


def _current_single_spec(catalog: dict) -> dict:
    budget_brands = ui_helpers.budget_brand_options(catalog)
    default_brand = budget_brands[0] if budget_brands else catalog["brands"][0]
    sel_brand = str(st.session_state.get("ui_brand") or default_brand)
    if sel_brand == ui_helpers.CUSTOM_BRAND_OPTION:
        brand_val = str(st.session_state.get("ui_custom_brand") or "").strip()
        model_val = str(st.session_state.get("ui_custom_model") or "").strip()
        is_all_models = False
    else:
        brand_val = sel_brand.strip()
        sel_model = str(st.session_state.get("ui_model") or ui_helpers.ALL_MODELS_OPTION)
        if sel_model == ui_helpers.CUSTOM_MODEL_OPTION:
            model_val = str(st.session_state.get("ui_custom_model") or "").strip()
            is_all_models = False
        else:
            model_val = sel_model.strip()
            is_all_models = model_val == ui_helpers.ALL_MODELS_OPTION

    return {
        "brand": brand_val,
        "model": model_val,
        "is_all_models": is_all_models,
        "year": int(st.session_state.get("ui_year") or 2022),
        "sub_model_trim": str(st.session_state.get("ui_trim") or "").strip(),
        "mileage_km": _norm_opt_nonneg(st.session_state.get("ui_mileage")),
        "transmission": str(st.session_state.get("ui_transmission") or ui_helpers.AUTO_IMPUTE_LABEL),
        "location_province": str(st.session_state.get("ui_province") or ui_helpers.AUTO_IMPUTE_LABEL),
        "price_vnd": _norm_opt_num(st.session_state.get("ui_asking")),
        "engine_capacity": _norm_opt_num(st.session_state.get("ui_engine")),
        "body_type": str(st.session_state.get("ui_body") or ui_helpers.AUTO_IMPUTE_LABEL),
        "fuel_type": str(st.session_state.get("ui_fuel") or ui_helpers.AUTO_IMPUTE_LABEL),
        "seats": _norm_opt_num(st.session_state.get("ui_seats"), as_int=True),
        "origin": str(st.session_state.get("ui_origin") or ui_helpers.AUTO_IMPUTE_LABEL),
        "seller_type": str(st.session_state.get("ui_seller") or ui_helpers.AUTO_IMPUTE_LABEL),
    }


def _commit_single_valuation(catalog: dict) -> None:
    st.session_state["ui_committed_spec"] = _current_single_spec(catalog)
    st.session_state["ui_eval_seq"] = int(st.session_state.get("ui_eval_seq") or 0) + 1
    st.session_state["_ui_just_evaluated"] = True
    _save_form_snapshot()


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
    st.session_state["ui_workspace_mode"] = "single"
    _commit_single_valuation(catalog)


def _clear_active_preset() -> None:
    st.session_state["ui_active_preset"] = None
    _save_form_snapshot()


def _on_ui_brand_change() -> None:
    st.session_state["ui_active_preset"] = None
    if st.session_state.get("ui_brand") != ui_helpers.CUSTOM_BRAND_OPTION:
        st.session_state["ui_model"] = ui_helpers.ALL_MODELS_OPTION
        st.session_state["ui_custom_model"] = ""
    _save_form_snapshot()


def _inspect_single_model_from_lineup(model_name: str, catalog: dict) -> None:
    st.session_state["ui_model"] = str(model_name)
    st.session_state["ui_custom_model"] = ""
    # Keep usage/market fields while leaving modal-filtered specs auto-imputed for 0-VND parity
    st.session_state["ui_body"] = ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_fuel"] = ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_transmission"] = ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_seats"] = None
    st.session_state["ui_engine"] = None
    st.session_state["ui_active_preset"] = None
    st.session_state["ui_workspace_mode"] = "single"
    _commit_single_valuation(catalog)


def _set_workspace_mode(mode: str) -> None:
    st.session_state["ui_workspace_mode"] = mode
    _save_form_snapshot()


def _on_bs_brand_change() -> None:
    st.session_state["bs_model"] = ui_helpers.ALL_MODELS_OPTION
    _save_form_snapshot()


def _current_bs_query(catalog: dict) -> dict:
    budget_lo_m, budget_hi_m = st.session_state.get("bs_budget_m", (450, 750))
    yr_lo, yr_hi = st.session_state.get(
        "bs_years",
        (max(1995, int(catalog["year_min"])), min(2025, int(catalog["capture_year"]))),
    )
    return {
        "brand": str(st.session_state.get("bs_brand") or catalog["brands"][0]),
        "model": str(st.session_state.get("bs_model") or ui_helpers.ALL_MODELS_OPTION),
        "budget_min_m": int(min(budget_lo_m, budget_hi_m)),
        "budget_max_m": int(max(budget_lo_m, budget_hi_m)),
        "budget_min_vnd": int(min(budget_lo_m, budget_hi_m)) * 1_000_000,
        "budget_max_vnd": int(max(budget_lo_m, budget_hi_m)) * 1_000_000,
        "year_min": int(min(yr_lo, yr_hi)),
        "year_max": int(max(yr_lo, yr_hi)),
        "body_type": str(st.session_state.get("bs_body") or ui_helpers.ALL_BODY_OPTION),
        "transmission": str(st.session_state.get("bs_trans") or ui_helpers.ALL_TRANS_OPTION),
        "fuel_type": str(st.session_state.get("bs_fuel") or ui_helpers.ALL_FUEL_OPTION),
        "sort_by": str(st.session_state.get("bs_sort") or ui_helpers.BUDGET_SORT_OPTIONS[0]),
    }


def _trigger_budget_search(catalog: dict) -> None:
    st.session_state["bs_committed_query"] = _current_bs_query(catalog)
    st.session_state["bs_search_seq"] = int(st.session_state.get("bs_search_seq") or 0) + 1
    st.session_state["_bs_just_searched"] = True
    _save_form_snapshot()


def _inspect_recommended_vehicle(row: dict, catalog: dict) -> None:
    brand = str(row["brand"])
    model = str(row["model"])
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

    st.session_state["ui_year"] = int(row["manufacture_year"])
    st.session_state["ui_trim"] = ""
    st.session_state["ui_mileage"] = None
    st.session_state["ui_asking"] = None
    st.session_state["ui_province"] = ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_origin"] = ui_helpers.AUTO_IMPUTE_LABEL
    st.session_state["ui_seller"] = ui_helpers.AUTO_IMPUTE_LABEL
    # Preserve the imputed baseline (0-VND parity with Budget Search) unless user filtered specs
    bs_body = str(st.session_state.get("bs_body") or ui_helpers.ALL_BODY_OPTION)
    bs_fuel = str(st.session_state.get("bs_fuel") or ui_helpers.ALL_FUEL_OPTION)
    bs_trans = str(st.session_state.get("bs_trans") or ui_helpers.ALL_TRANS_OPTION)
    st.session_state["ui_body"] = (
        bs_body if bs_body != ui_helpers.ALL_BODY_OPTION else ui_helpers.AUTO_IMPUTE_LABEL
    )
    st.session_state["ui_fuel"] = (
        bs_fuel if bs_fuel != ui_helpers.ALL_FUEL_OPTION else ui_helpers.AUTO_IMPUTE_LABEL
    )
    st.session_state["ui_transmission"] = (
        bs_trans if bs_trans != ui_helpers.ALL_TRANS_OPTION else ui_helpers.AUTO_IMPUTE_LABEL
    )
    st.session_state["ui_seats"] = None
    st.session_state["ui_engine"] = None
    st.session_state["ui_active_preset"] = None
    st.session_state["ui_workspace_mode"] = "single"
    _commit_single_valuation(catalog)


def _ensure_state(catalog: dict) -> None:
    saved = st.session_state.get("_saved_form")
    if isinstance(saved, dict) and "ui_brand" in saved:
        for key in _FORM_STATE_KEYS:
            if key not in st.session_state and key in saved:
                st.session_state[key] = saved[key]

    budget_brands = ui_helpers.budget_brand_options(catalog)
    preferred_brand = "Mazda" if "Mazda" in budget_brands else (budget_brands[0] if budget_brands else catalog["brands"][0])
    default_single_defaults = {
        "ui_brand": preferred_brand,
        "ui_custom_brand": "",
        "ui_model": ui_helpers.ALL_MODELS_OPTION,
        "ui_custom_model": "",
        "ui_trim": "",
        "ui_year": min(2022, int(catalog["capture_year"])),
        "ui_mileage": None,
        "ui_transmission": ui_helpers.AUTO_IMPUTE_LABEL,
        "ui_province": ui_helpers.AUTO_IMPUTE_LABEL,
        "ui_asking": None,
        "ui_engine": None,
        "ui_body": ui_helpers.AUTO_IMPUTE_LABEL,
        "ui_fuel": ui_helpers.AUTO_IMPUTE_LABEL,
        "ui_seats": None,
        "ui_origin": ui_helpers.AUTO_IMPUTE_LABEL,
        "ui_seller": ui_helpers.AUTO_IMPUTE_LABEL,
        "ui_active_preset": None,
        "ui_committed_spec": None,
        "ui_eval_seq": 0,
    }
    for key, val in default_single_defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    default_bs_brand = (
        st.session_state.get("ui_brand")
        if st.session_state.get("ui_brand") in budget_brands
        else preferred_brand
    )
    yr_lo = min(max(1995, int(catalog["year_min"])), int(catalog["capture_year"]))
    yr_hi = max(yr_lo, min(2025, int(catalog["capture_year"])))
    bs_defaults = {
        "ui_workspace_mode": "single",
        "bs_brand": default_bs_brand,
        "bs_model": ui_helpers.ALL_MODELS_OPTION,
        "bs_budget_m": (450, 750),
        "bs_years": (yr_lo, yr_hi),
        "bs_body": ui_helpers.ALL_BODY_OPTION,
        "bs_trans": ui_helpers.ALL_TRANS_OPTION,
        "bs_fuel": ui_helpers.ALL_FUEL_OPTION,
        "bs_sort": ui_helpers.BUDGET_SORT_OPTIONS[0],
        "bs_committed_query": None,
        "bs_search_seq": 0,
    }
    for key, val in bs_defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _render_section_opener(
    kicker: str,
    title: str,
    note: str | None = None,
    aside: str | None = None,
) -> None:
    note_html = f'<p class="section-note">{html.escape(note)}</p>' if note else ""
    aside_html = f'<div class="section-aside">{html.escape(aside)}</div>' if aside else ""
    st.markdown(
        f'<div class="section-opener">'
        f'  <div>'
        f'    <div class="section-kicker">{html.escape(kicker)}</div>'
        f'    <h2 class="section-heading">{html.escape(title)}</h2>'
        f'    {note_html}'
        f'  </div>'
        f'  {aside_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def _render_header(catalog: dict, emblem_path: Path | None) -> None:
    meta = catalog["metadata"]
    n_features = len(meta.get("features", []))
    emblem_uri = load_image_uri(str(emblem_path)) if emblem_path else None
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
        f'      <div class="topbar-sub">Hanoi University of Science and Technology</div>'
        f'    </div>'
        f'  </div>'
        f'  <div class="topbar-colophon">'
        f'    <div class="colophon-item"><span class="colophon-k">Model Bundle</span><span class="colophon-v">LightGBM v2 · {n_features}f</span></div>'
        f'    <div class="colophon-item"><span class="colophon-k">Training Corpus</span><span class="colophon-v">100,887 · 8 markets</span></div>'
        f'    <div class="colophon-item"><span class="colophon-k">Price Snapshot</span><span class="colophon-v">2026-10 Snapshot</span></div>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _render_sidebar(catalog: dict, horizontal_logo: Path | None) -> None:
    meta = catalog["metadata"]
    n_features = len(meta.get("features", []))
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
            f'<tr><td class="kv-key">Bundle</td><td class="kv-val">LightGBM v2 ({n_features} features)</td></tr>'
            f'<tr><td class="kv-key">Corpus</td><td class="kv-val">100,887 listings · 8 markets</td></tr>'
            f'<tr><td class="kv-key">Price Scope</td><td class="kv-val">Advertised (2026-10)</td></tr>'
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


def _go_to_market_tab() -> None:
    st.session_state["nav_tab"] = "Market Insights"


def _render_hero() -> None:
    hero_path = ui_helpers.find_asset_image(ASSETS_DIR, "vehicles/hero_editorial.jpg")
    hero_uri = load_image_uri(str(hero_path)) if hero_path else None
    if hero_uri:
        bg_layer = (
            "linear-gradient("
            "95deg, "
            "rgba(18, 19, 22, 0.90) 0%, "
            "rgba(18, 19, 22, 0.80) 40%, "
            "rgba(18, 19, 22, 0.32) 64%, "
            "rgba(18, 19, 22, 0.06) 100%"
            f"), url('{hero_uri}')"
        )
        mobile_bg = (
            "linear-gradient("
            "180deg, "
            "rgba(18, 19, 22, 0.92) 0%, "
            "rgba(18, 19, 22, 0.78) 65%, "
            "rgba(18, 19, 22, 0.58) 100%"
            f"), url('{hero_uri}')"
        )
    else:
        bg_layer = "radial-gradient(circle at 82% 45%, rgba(125,23,34,0.42), #18191C 70%)"
        mobile_bg = bg_layer

    st.markdown(
        f"<style>"
        f".st-key-hero_stage {{ background-image: {bg_layer}; }}"
        f"@media (max-width: 780px) {{ .st-key-hero_stage {{ background-image: {mobile_bg}; }} }}"
        f"</style>",
        unsafe_allow_html=True,
    )

    with st.container(key="hero_stage"):
        st.markdown(
            '<div class="hero-copy">'
            '  <div class="hero-kicker">AUTOMOTIVE VALUATION INTELLIGENCE · VIETNAM MARKET</div>'
            '  <h1 class="hero-title">Know What a Used Car<br>Is Really Worth.</h1>'
            '  <p class="hero-deck">AI-powered vehicle valuation and anomaly screening across Vietnamese secondary car markets.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        with st.container(key="hero_actions", horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(
                '<a class="hero-cta-primary" href="#valuation-workspace">Explore Valuation</a>',
                unsafe_allow_html=True,
            )
            st.button(
                "Discover Market Insights",
                key="hero_cta_market",
                on_click=_go_to_market_tab,
            )


def _render_scenarios_strip(catalog: dict) -> None:
    active_id = st.session_state.get("ui_active_preset")
    active_preset = next((p for p in ui_helpers.PRESETS if p["id"] == active_id), None)
    aside_txt = (
        f"Active: {active_preset['title']} ({active_preset['year']})"
        if active_preset
        else "Custom manual configuration"
    )
    _render_section_opener(
        "Curated Scenarios",
        "Quick Inspection Presets",
        aside=aside_txt,
    )

    cols = st.columns(len(ui_helpers.PRESETS), gap="medium")
    for col, preset in zip(cols, ui_helpers.PRESETS):
        is_active = active_id == preset["id"]
        img_path = ui_helpers.find_asset_image(ASSETS_DIR, f"vehicles/{preset['image']}")
        img_uri = load_image_uri(str(img_path)) if img_path else None
        media_html = (
            f'<img class="sc-img" src="{img_uri}" alt="{html.escape(preset["title"])}" />'
            if img_uri
            else f'<div class="sc-placeholder">{html.escape(preset["title"])}</div>'
        )
        tone = html.escape(preset.get("badge_tone", "fair"))
        active_cls = " is-active" if is_active else ""
        active_dot = '<span class="sc-active-dot">● Active</span>' if is_active else ""
        with col:
            st.markdown(
                f'<article class="scenario-card{active_cls}">'
                f'  <div class="sc-media-wrap">'
                f'    {media_html}'
                f'    <span class="sc-year">{int(preset["year"])}</span>'
                f'    <span class="sc-badge sc-badge-{tone}">{html.escape(preset["badge"])}</span>'
                f'  </div>'
                f'  <div class="sc-body">'
                f'    <div class="sc-title-row"><h3 class="sc-title">{html.escape(preset["title"])}</h3>{active_dot}</div>'
                f'    <p class="sc-sub">{html.escape(preset["subtitle"])}</p>'
                f'  </div>'
                f'</article>',
                unsafe_allow_html=True,
            )
            st.button(
                "Selected Scenario" if is_active else "Load Scenario",
                key=f"preset_btn_{preset['id']}",
                help=preset["caption"],
                type="primary" if is_active else "secondary",
                width="stretch",
                on_click=_apply_preset,
                args=(preset, catalog),
            )


def _render_budget_search_workspace(catalog: dict) -> None:
    left_col, right_col = st.columns([0.95, 1.45], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown(
                '<div class="panel-header">Lineup &amp; Budget Criteria</div>'
                '<div class="panel-caption">Select a brand, keep Model on All Models (or narrow to one), set your target budget, then run Search.</div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="group-label group-label-first">Brand &amp; Lineup</div>', unsafe_allow_html=True)

            brand_options = ui_helpers.budget_brand_options(catalog)
            if st.session_state["bs_brand"] not in brand_options:
                st.session_state["bs_brand"] = brand_options[0]

            selected_brand = st.selectbox(
                "Brand",
                options=brand_options,
                key="bs_brand",
                on_change=_on_bs_brand_change,
                format_func=lambda b: f"{b} ({catalog['brand_totals'].get(b, 0):,})",
            )

            candidate_pairs = ui_helpers.brand_candidate_models(catalog, selected_brand)
            model_counts = dict(candidate_pairs)
            model_options = [ui_helpers.ALL_MODELS_OPTION] + [m for m, _ in candidate_pairs]
            if st.session_state["bs_model"] not in model_options:
                st.session_state["bs_model"] = ui_helpers.ALL_MODELS_OPTION

            st.selectbox(
                "Model",
                options=model_options,
                key="bs_model",
                on_change=_save_form_snapshot,
                format_func=lambda m: (
                    f"{ui_helpers.ALL_MODELS_OPTION} ({len(candidate_pairs)} models)"
                    if m == ui_helpers.ALL_MODELS_OPTION
                    else f"{m} ({model_counts.get(m, 0):,})"
                ),
            )

            st.markdown('<div class="group-label">Budget &amp; Year Window</div>', unsafe_allow_html=True)
            b_lo_m, b_hi_m = st.slider(
                "Target Budget Range (Million VND)",
                min_value=100,
                max_value=5000,
                step=25,
                key="bs_budget_m",
                on_change=_save_form_snapshot,
            )
            st.caption(
                f"Active target: {ui_helpers.format_short_vnd(b_lo_m * 1_000_000).replace(' VND', '')} – "
                f"{ui_helpers.format_short_vnd(b_hi_m * 1_000_000)} "
                f"(center {ui_helpers.format_short_vnd(0.5 * (b_lo_m + b_hi_m) * 1_000_000)})"
            )

            slider_yr_min = min(max(1995, int(catalog["year_min"])), int(catalog["capture_year"]))
            slider_yr_max = int(catalog["capture_year"])
            cur_yr_lo, cur_yr_hi = st.session_state.get("bs_years", (slider_yr_min, slider_yr_max))
            cur_yr_lo = max(slider_yr_min, min(int(cur_yr_lo), slider_yr_max))
            cur_yr_hi = max(cur_yr_lo, min(int(cur_yr_hi), slider_yr_max))
            st.session_state["bs_years"] = (cur_yr_lo, cur_yr_hi)

            st.slider(
                "Manufacture Year Window",
                min_value=slider_yr_min,
                max_value=slider_yr_max,
                step=1,
                key="bs_years",
                on_change=_save_form_snapshot,
            )

            st.markdown('<div class="group-label">Optional Filters &amp; Ranking</div>', unsafe_allow_html=True)
            f1, f2 = st.columns(2)
            body_opts = [ui_helpers.ALL_BODY_OPTION] + [
                v for v in catalog["categories"].get("body_type", []) if v != "Unknown"
            ]
            trans_opts = [ui_helpers.ALL_TRANS_OPTION] + [
                v for v in catalog["categories"].get("transmission", []) if v != "Unknown"
            ]
            fuel_opts = [ui_helpers.ALL_FUEL_OPTION] + [
                v for v in catalog["categories"].get("fuel_type", []) if v != "Unknown"
            ]
            sort_opts = list(ui_helpers.BUDGET_SORT_OPTIONS)

            if st.session_state["bs_body"] not in body_opts:
                st.session_state["bs_body"] = ui_helpers.ALL_BODY_OPTION
            if st.session_state["bs_trans"] not in trans_opts:
                st.session_state["bs_trans"] = ui_helpers.ALL_TRANS_OPTION
            if st.session_state["bs_fuel"] not in fuel_opts:
                st.session_state["bs_fuel"] = ui_helpers.ALL_FUEL_OPTION
            if st.session_state["bs_sort"] not in sort_opts:
                st.session_state["bs_sort"] = sort_opts[0]

            with f1:
                st.selectbox(
                    "Body Type",
                    options=body_opts,
                    key="bs_body",
                    on_change=_save_form_snapshot,
                )
            with f2:
                st.selectbox(
                    "Transmission",
                    options=trans_opts,
                    key="bs_trans",
                    on_change=_save_form_snapshot,
                )

            f3, f4 = st.columns(2)
            with f3:
                st.selectbox(
                    "Fuel Type",
                    options=fuel_opts,
                    key="bs_fuel",
                    on_change=_save_form_snapshot,
                )
            with f4:
                st.selectbox(
                    "Rank Results By",
                    options=sort_opts,
                    key="bs_sort",
                    on_change=_save_form_snapshot,
                )

            st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
            st.button(
                "Search & Recommend Lineup",
                key="bs_submit_btn",
                type="primary",
                width="stretch",
                on_click=_trigger_budget_search,
                args=(catalog,),
            )

    with right_col:
        current_q = _current_bs_query(catalog)
        committed_q = st.session_state.get("bs_committed_query")
        is_synced = isinstance(committed_q, dict) and committed_q == current_q

        if not is_synced:
            active_filters = [
                current_q[k]
                for k, default_opt in (
                    ("body_type", ui_helpers.ALL_BODY_OPTION),
                    ("transmission", ui_helpers.ALL_TRANS_OPTION),
                    ("fuel_type", ui_helpers.ALL_FUEL_OPTION),
                )
                if current_q[k] != default_opt
            ]
            filter_chip = ", ".join(active_filters) if active_filters else "All specs"
            heading = (
                "Criteria updated — run Search to refresh recommendations"
                if isinstance(committed_q, dict)
                else "Configure your target budget & lineup criteria"
            )
            desc = (
                "Price schedules, conformal P10–P90 comparisons, and ranked vehicle matches remain hidden "
                "until you click Search & Recommend Lineup on the left."
            )
            with st.container(border=True):
                st.markdown(
                    f'<div class="bs-standby-card">'
                    f'  <div class="bs-standby-kicker">INVERSE VALUATION · KNOWLEDGE-BASED RECOMMENDER</div>'
                    f'  <h3 class="bs-standby-title">{html.escape(heading)}</h3>'
                    f'  <p class="bs-standby-desc">{html.escape(desc)}</p>'
                    f'  <div class="bs-query-chips">'
                    f'    <span class="bs-chip"><strong>Brand</strong> {html.escape(current_q["brand"])}</span>'
                    f'    <span class="bs-chip"><strong>Model</strong> {html.escape(current_q["model"])}</span>'
                    f'    <span class="bs-chip"><strong>Budget</strong> {current_q["budget_min_m"]:,}M – {current_q["budget_max_m"]:,}M VND</span>'
                    f'    <span class="bs-chip"><strong>Years</strong> {current_q["year_min"]} – {current_q["year_max"]}</span>'
                    f'    <span class="bs-chip"><strong>Specs</strong> {html.escape(filter_chip)}</span>'
                    f'    <span class="bs-chip"><strong>Sort</strong> {html.escape(current_q["sort_by"])}</span>'
                    f'  </div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            return

        just_searched = bool(st.session_state.pop("_bs_just_searched", False))
        scan_slot = st.empty()
        if just_searched:
            scan_slot.markdown(
                f'<div class="bs-scan-banner">'
                f'  <div class="bs-scan-label">Evaluating <strong>{html.escape(committed_q["brand"])}</strong> '
                f'({html.escape(committed_q["model"])}, {committed_q["year_min"]}–{committed_q["year_max"]}) '
                f'across LightGBM v2 conformal intervals…</div>'
                f'  <div class="bs-scan-track"><div class="bs-scan-bar"></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        lineup_df = cached_brand_lineup(
            str(DEFAULT_BUNDLE),
            committed_q["brand"],
            committed_q["year_min"],
            committed_q["year_max"],
            committed_q["model"],
        )
        rec = ui_helpers.rank_budget_candidates(
            lineup_df,
            committed_q["budget_min_vnd"],
            committed_q["budget_max_vnd"],
            model=committed_q["model"],
            body_type=committed_q["body_type"],
            transmission=committed_q["transmission"],
            fuel_type=committed_q["fuel_type"],
            sort_by=committed_q["sort_by"],
        )

        if just_searched:
            time.sleep(0.18)
            scan_slot.empty()

        if rec["mode"] == "empty_filters":
            with st.container(border=True):
                st.markdown(
                    '<div class="panel-header">No Matching Configurations</div>'
                    '<div class="panel-caption">No configurations under this brand and year window match the selected '
                    'Body Type / Transmission / Fuel filters. Reset one optional filter to All and search again.</div>',
                    unsafe_allow_html=True,
                )
            return

        ranked = rec["ranked"]
        highlights = rec["highlights"]
        seq = int(st.session_state.get("bs_search_seq") or 1)

        # Stage 1: Summary strip + Top-3 curated cards
        with st.container(key=f"bs_reveal_s1_{seq}"):
            if rec["mode"] == "closest_fallback":
                st.info(
                    f"No {committed_q['brand']} configuration fell directly inside "
                    f"{committed_q['budget_min_m']:,}M–{committed_q['budget_max_m']:,}M VND for "
                    f"{committed_q['year_min']}–{committed_q['year_max']}. Showing the closest alternatives by budget gap."
                )

            best_row = highlights.iloc[0]
            best_label = f"{best_row['model']} ({int(best_row['manufacture_year'])})"
            median_price = float(ranked["price_vnd"].median())
            match_val = (
                f"{rec['total_matches']} configs"
                if rec["mode"] == "matched"
                else f"0 exact · {len(ranked)} closest"
            )
            match_sub = (
                f"{rec['in_budget_count']} point-in-budget"
                if rec["mode"] == "matched"
                else "Closest by budget distance"
            )

            st.markdown(
                f'<div class="metrics-strip metrics-strip-4">'
                f'  <div class="metric-cell"><div class="metric-cell-label">Matched Configurations</div>'
                f'    <div class="metric-cell-val">{html.escape(match_val)}</div>'
                f'    <div class="metric-cell-sub">{html.escape(match_sub)}</div></div>'
                f'  <div class="metric-cell"><div class="metric-cell-label">Top Recommended Match</div>'
                f'    <div class="metric-cell-val">{html.escape(best_label)}</div>'
                f'    <div class="metric-cell-sub">Fit Score {float(best_row["fit_score"]):.1f}%</div></div>'
                f'  <div class="metric-cell"><div class="metric-cell-label">Median Match Estimate</div>'
                f'    <div class="metric-cell-val">{ui_helpers.format_short_vnd(median_price)}</div>'
                f'    <div class="metric-cell-sub">Across top {len(ranked)} ranked rows</div></div>'
                f'  <div class="metric-cell"><div class="metric-cell-label">Target Budget Window</div>'
                f'    <div class="metric-cell-val">{committed_q["budget_min_m"]:,}M – {committed_q["budget_max_m"]:,}M</div>'
                f'    <div class="metric-cell-sub">{committed_q["year_min"]}–{committed_q["year_max"]} · {html.escape(committed_q["brand"])}</div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            rank_tags = ("#1 TOP FIT", "#2 ALTERNATIVE", "#3 ALTERNATIVE")
            cards_html = []
            for idx, (_, row) in enumerate(highlights.iterrows()):
                p10 = row.get("p10_vnd")
                p90 = row.get("p90_vnd")
                if pd.notna(p10) and pd.notna(p90):
                    band_str = f"P10–P90: {ui_helpers.format_short_vnd(p10).replace(' VND', '')} – {ui_helpers.format_short_vnd(p90)}"
                else:
                    band_str = "P10–P90: Unavailable"
                eng_str = f" · {float(row['engine_capacity']):.1f}L" if pd.notna(row.get("engine_capacity")) else ""
                specs_line = (
                    f"{row['body_type']} · {row['transmission']} · {row['fuel_type']} · "
                    f"{int(row['seats'])} seats{eng_str} · {int(row['train_rows']):,} ads"
                )
                rank_cls = " rec-rank-1" if idx == 0 else ""
                tag_txt = rank_tags[idx] if idx < len(rank_tags) else f"#{idx + 1} MATCH"
                cards_html.append(
                    f'<div class="rec-card{rank_cls}">'
                    f'  <div>'
                    f'    <div class="rec-top-row">'
                    f'      <span class="rec-rank-tag">{tag_txt}</span>'
                    f'      <span class="rec-fit-pill">{float(row["fit_score"]):.1f}% Fit</span>'
                    f'    </div>'
                    f'    <div class="rec-title">{html.escape(str(row["nameplate"]))} ({int(row["manufacture_year"])})</div>'
                    f'    <div class="rec-price">{ui_helpers.format_short_vnd(row["price_vnd"])}</div>'
                    f'    <div class="rec-band">{html.escape(band_str)}</div>'
                    f'  </div>'
                    f'  <div class="rec-specs">{html.escape(specs_line)}</div>'
                    f'</div>'
                )
            st.markdown(f'<div class="rec-cards-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)

        # Stage 2: Budget Window vs P10-P90 Chart
        with st.container(key=f"bs_reveal_s2_{seq}", border=True):
            st.plotly_chart(
                charts.budget_recommendations_figure(
                    ranked,
                    committed_q["budget_min_vnd"],
                    committed_q["budget_max_vnd"],
                ),
                width="stretch",
            )

        # Stage 3: Ranked Valuation Schedule Table & 1-Click Dossier Inspect
        with st.container(key=f"bs_reveal_s3_{seq}", border=True):
            st.markdown(
                '<div class="panel-header">Ranked Valuation Schedule</div>'
                '<div class="panel-caption">Modal specs per nameplate and age-median mileage are imputed identically to single-car valuation.</div>',
                unsafe_allow_html=True,
            )
            tbl = pd.DataFrame({
                "Model": ranked["model"].astype(str),
                "Year": pd.to_numeric(ranked["manufacture_year"], errors="coerce").astype("Int64"),
                "Est. Price (VND)": pd.to_numeric(ranked["price_vnd"], errors="coerce").astype("Int64"),
                "P10–P90": [
                    f"{float(r['p10_vnd']) / 1e6:,.0f}–{float(r['p90_vnd']) / 1e6:,.0f}M"
                    if pd.notna(r.get("p10_vnd")) and pd.notna(r.get("p90_vnd"))
                    else "N/A"
                    for _, r in ranked.iterrows()
                ],
                "Fit": pd.to_numeric(ranked["fit_score"], errors="coerce"),
                "Profile": [
                    f"{r['body_type']} · "
                    f"{'Auto' if str(r['transmission']) == 'Automatic' else ('MT' if str(r['transmission']) == 'Manual' else r['transmission'])} · "
                    f"{'Gas' if str(r['fuel_type']) == 'Gasoline' else ('EV' if str(r['fuel_type']) == 'Electric' else r['fuel_type'])} · "
                    f"{int(r['seats'])}s"
                    for _, r in ranked.iterrows()
                ],
                "Ads": pd.to_numeric(ranked["train_rows"], errors="coerce").astype("Int64"),
            })
            st.dataframe(
                tbl,
                width="stretch",
                height=min(380, 42 + 35 * len(tbl)),
                hide_index=True,
                column_config={
                    "Year": st.column_config.NumberColumn(format="%d"),
                    "Est. Price (VND)": st.column_config.NumberColumn(format="localized", alignment="right"),
                    "Fit": st.column_config.NumberColumn(format="%.1f%%", alignment="right"),
                    "Ads": st.column_config.NumberColumn(format="localized", alignment="right"),
                },
            )

            inspect_indices = list(range(len(ranked)))
            if st.session_state.get("bs_inspect_idx", 0) not in inspect_indices:
                st.session_state["bs_inspect_idx"] = 0

            h1, h2 = st.columns([1.85, 1.0], gap="medium", vertical_alignment="bottom")
            with h1:
                selected_idx = st.selectbox(
                    "Inspect a recommended vehicle in Single-Vehicle Valuation",
                    options=inspect_indices,
                    key="bs_inspect_idx",
                    format_func=lambda idx: (
                        f"#{idx + 1} · {ranked.iloc[idx]['nameplate']} ({int(ranked.iloc[idx]['manufacture_year'])}) — "
                        f"{ui_helpers.format_short_vnd(ranked.iloc[idx]['price_vnd'])} ({ranked.iloc[idx]['fit_score']:.1f}% fit)"
                    ),
                )
            with h2:
                selected_row = ranked.iloc[int(selected_idx)].to_dict()
                st.button(
                    "Inspect in Valuation Dossier →",
                    key="bs_inspect_btn",
                    type="secondary",
                    width="stretch",
                    on_click=_inspect_recommended_vehicle,
                    args=(selected_row, catalog),
                )


def _render_valuation_tab(predictor: Predictor, catalog: dict) -> None:
    _ensure_state(catalog)
    _render_hero()
    _render_scenarios_strip(catalog)

    st.markdown('<div id="valuation-workspace" class="scroll-anchor" style="height:0.65rem;"></div>', unsafe_allow_html=True)
    mode = st.session_state.get("ui_workspace_mode", "single")
    if mode == "budget":
        _render_section_opener(
            "01 · Valuation Workspace",
            "Budget Search & Lineup Recommender",
            note="Filter by brand, model lineup, and buyer budget; LightGBM v2 scores feasible configurations on demand.",
        )
    else:
        _render_section_opener(
            "01 · Valuation Workspace",
            "Vehicle Specification & Valuation Dossier",
            note="Choose a brand, All Models or a specific nameplate, then click Run Valuation & Screening to reveal calibrated price bands and diagnostics.",
        )

    with st.container(key="workspace_mode_bar"):
        m1, m2 = st.columns(2, gap="small")
        with m1:
            st.button(
                "Single-Vehicle Valuation",
                key="mode_btn_single",
                type="primary" if mode == "single" else "secondary",
                width="stretch",
                on_click=_set_workspace_mode,
                args=("single",),
            )
        with m2:
            st.button(
                "Budget & Lineup Search",
                key="mode_btn_budget",
                type="primary" if mode == "budget" else "secondary",
                width="stretch",
                on_click=_set_workspace_mode,
                args=("budget",),
            )

    if mode == "budget":
        _render_budget_search_workspace(catalog)
        return

    left_col, right_col = st.columns([0.95, 1.45], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown(
                '<div class="panel-header">Vehicle Specifications</div>'
                '<div class="panel-caption">Select Brand, Model (All Models or a single nameplate), and Year, then run valuation. Blank optional fields are auto-imputed.</div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="group-label group-label-first">Identity</div>', unsafe_allow_html=True)

            brand_options = ui_helpers.budget_brand_options(catalog) + [ui_helpers.CUSTOM_BRAND_OPTION]
            if st.session_state["ui_brand"] not in brand_options:
                st.session_state["ui_brand"] = brand_options[0]

            selected_brand = st.selectbox(
                "Brand",
                options=brand_options,
                key="ui_brand",
                on_change=_on_ui_brand_change,
                format_func=lambda b: (
                    b if b == ui_helpers.CUSTOM_BRAND_OPTION
                    else f"{b} ({catalog['brand_totals'].get(b, 0):,})"
                ),
            )

            if selected_brand == ui_helpers.CUSTOM_BRAND_OPTION:
                brand_value = st.text_input(
                    "Custom brand name",
                    key="ui_custom_brand",
                    placeholder="e.g. Chery",
                    on_change=_clear_active_preset,
                )
                model_value = st.text_input(
                    "Model name",
                    key="ui_custom_model",
                    placeholder="e.g. Tiggo 7 Pro",
                    on_change=_clear_active_preset,
                )
            else:
                brand_value = selected_brand
                model_pairs = catalog["models_by_brand"].get(selected_brand, [])
                candidate_pairs = ui_helpers.brand_candidate_models(catalog, selected_brand)
                model_counts = dict(model_pairs)
                model_options = (
                    [ui_helpers.ALL_MODELS_OPTION]
                    + [m for m, _ in model_pairs]
                    + [ui_helpers.CUSTOM_MODEL_OPTION]
                )
                if st.session_state["ui_model"] not in model_options:
                    st.session_state["ui_model"] = ui_helpers.ALL_MODELS_OPTION
                selected_model = st.selectbox(
                    "Model",
                    options=model_options,
                    key="ui_model",
                    on_change=_clear_active_preset,
                    format_func=lambda m: (
                        f"{ui_helpers.ALL_MODELS_OPTION} ({len(candidate_pairs)} models)"
                        if m == ui_helpers.ALL_MODELS_OPTION
                        else (
                            m if m == ui_helpers.CUSTOM_MODEL_OPTION
                            else f"{m} ({model_counts.get(m, 0):,})"
                        )
                    ),
                )
                if selected_model == ui_helpers.CUSTOM_MODEL_OPTION:
                    model_value = st.text_input(
                        "Custom model name",
                        key="ui_custom_model",
                        placeholder="e.g. Yaris Cross",
                        on_change=_clear_active_preset,
                    )
                else:
                    model_value = selected_model

            trim_val = st.text_input(
                "Sub-model / Trim (optional)",
                key="ui_trim",
                placeholder="e.g. 2.0L Luxury, 1.4 AT Đặc biệt, 1.8HV",
                on_change=_clear_active_preset,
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
                    on_change=_clear_active_preset,
                )
            with c2:
                mileage_val = st.number_input(
                    "Odometer (km)",
                    min_value=0.0,
                    step=5000.0,
                    key="ui_mileage",
                    placeholder="Auto-impute if blank",
                    on_change=_clear_active_preset,
                )

            c3, c4 = st.columns(2)
            trans_options = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("transmission", []))
            if st.session_state["ui_transmission"] not in trans_options:
                st.session_state["ui_transmission"] = ui_helpers.AUTO_IMPUTE_LABEL
            with c3:
                trans_val = st.selectbox(
                    "Transmission",
                    options=trans_options,
                    key="ui_transmission",
                    on_change=_clear_active_preset,
                )

            prov_options = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["provinces"])
            if st.session_state["ui_province"] not in prov_options:
                st.session_state["ui_province"] = ui_helpers.AUTO_IMPUTE_LABEL
            with c4:
                prov_val = st.selectbox(
                    "Location Province",
                    options=prov_options,
                    key="ui_province",
                    on_change=_clear_active_preset,
                )

            st.markdown('<div class="group-label">Listing Price Check</div>', unsafe_allow_html=True)
            asking_val = st.number_input(
                "Seller Asking Price (VND — optional)",
                min_value=0.0,
                step=10_000_000.0,
                key="ui_asking",
                placeholder="Leave blank for valuation only",
                help="Supply an asking price to classify Fair / Bargain / Overpriced / Suspicious.",
                on_change=_clear_active_preset,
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
                        on_change=_clear_active_preset,
                    )
                with a2:
                    seats_val = st.number_input(
                        "Seats",
                        min_value=0,
                        max_value=60,
                        step=1,
                        key="ui_seats",
                        placeholder="Auto-impute",
                        on_change=_clear_active_preset,
                    )

                a3, a4 = st.columns(2)
                body_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("body_type", []))
                fuel_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("fuel_type", []))
                if st.session_state["ui_body"] not in body_opts:
                    st.session_state["ui_body"] = ui_helpers.AUTO_IMPUTE_LABEL
                if st.session_state["ui_fuel"] not in fuel_opts:
                    st.session_state["ui_fuel"] = ui_helpers.AUTO_IMPUTE_LABEL
                with a3:
                    body_val = st.selectbox(
                        "Body Type",
                        options=body_opts,
                        key="ui_body",
                        on_change=_clear_active_preset,
                    )
                with a4:
                    fuel_val = st.selectbox(
                        "Fuel Type",
                        options=fuel_opts,
                        key="ui_fuel",
                        on_change=_clear_active_preset,
                    )

                a5, a6 = st.columns(2)
                origin_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("origin", []))
                seller_opts = [ui_helpers.AUTO_IMPUTE_LABEL] + list(catalog["categories"].get("seller_type", []))
                if st.session_state["ui_origin"] not in origin_opts:
                    st.session_state["ui_origin"] = ui_helpers.AUTO_IMPUTE_LABEL
                if st.session_state["ui_seller"] not in seller_opts:
                    st.session_state["ui_seller"] = ui_helpers.AUTO_IMPUTE_LABEL
                with a5:
                    origin_val = st.selectbox(
                        "Origin",
                        options=origin_opts,
                        key="ui_origin",
                        on_change=_clear_active_preset,
                    )
                with a6:
                    seller_val = st.selectbox(
                        "Seller Type",
                        options=seller_opts,
                        key="ui_seller",
                        on_change=_clear_active_preset,
                    )

            st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
            st.button(
                "Run Valuation & Screening",
                key="ui_submit_btn",
                type="primary",
                width="stretch",
                on_click=_commit_single_valuation,
                args=(catalog,),
            )

    _save_form_snapshot()

    with right_col:
        current_spec = _current_single_spec(catalog)
        committed_spec = st.session_state.get("ui_committed_spec")
        is_synced = isinstance(committed_spec, dict) and committed_spec == current_spec

        if not is_synced:
            heading = (
                "Specifications updated — run Valuation to refresh dossier"
                if isinstance(committed_spec, dict)
                else "Configure specifications or load a Quick Inspection Preset"
            )
            desc = (
                "Estimated prices, conformal P10–P90 bands, anomaly diagnostics, and sensitivity curves "
                "remain hidden until you click Run Valuation & Screening on the left (or select a scenario card above)."
            )
            chips = [
                f'<span class="bs-chip"><strong>Brand</strong> {html.escape(current_spec["brand"] or "Pending")}</span>',
                f'<span class="bs-chip"><strong>Model</strong> {html.escape(current_spec["model"] or "Pending")}</span>',
                f'<span class="bs-chip"><strong>Year</strong> {current_spec["year"]}</span>',
            ]
            if current_spec["mileage_km"] is not None:
                chips.append(f'<span class="bs-chip"><strong>Odometer</strong> {int(round(current_spec["mileage_km"])):,} km</span>')
            if current_spec["price_vnd"] is not None:
                chips.append(f'<span class="bs-chip"><strong>Asking</strong> {ui_helpers.format_short_vnd(current_spec["price_vnd"])}</span>')
            if current_spec["location_province"] != ui_helpers.AUTO_IMPUTE_LABEL:
                chips.append(f'<span class="bs-chip"><strong>Location</strong> {html.escape(current_spec["location_province"])}</span>')
            with st.container(border=True):
                st.markdown(
                    f'<div class="bs-standby-card">'
                    f'  <div class="bs-standby-kicker">LIGHTGBM V2 · CONFORMAL VALUATION &amp; ANOMALY SCREENING</div>'
                    f'  <h3 class="bs-standby-title">{html.escape(heading)}</h3>'
                    f'  <p class="bs-standby-desc">{html.escape(desc)}</p>'
                    f'  <div class="bs-query-chips">{"".join(chips)}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            return

        if not brand_value.strip() or not model_value.strip():
            with st.container(border=True):
                st.info("Enter both a **Brand** and **Model** on the left, then click **Run Valuation & Screening**.")
            return

        just_evaluated = bool(st.session_state.pop("_ui_just_evaluated", False))
        scan_slot = st.empty()
        if just_evaluated:
            target_lbl = (
                f"{brand_value.strip()} · {ui_helpers.ALL_MODELS_OPTION} ({int(year_val)})"
                if committed_spec["is_all_models"]
                else f"{brand_value.strip()} {model_value.strip()} ({int(year_val)})"
            )
            scan_slot.markdown(
                f'<div class="bs-scan-banner">'
                f'  <div class="bs-scan-label">Computing LightGBM v2 valuation &amp; conformal P10–P90 band for '
                f'<strong>{html.escape(target_lbl)}</strong>…</div>'
                f'  <div class="bs-scan-track"><div class="bs-scan-bar"></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        seq = int(st.session_state.get("ui_eval_seq") or 1)

        # --- Branch A: All Models selected for this Brand + Year ---
        if committed_spec["is_all_models"]:
            spec_json = json.dumps(committed_spec, sort_keys=True, ensure_ascii=False)
            snap_df = cached_brand_year_snapshot(str(DEFAULT_BUNDLE), spec_json)
            if just_evaluated:
                time.sleep(0.18)
                scan_slot.empty()

            if snap_df.empty:
                with st.container(border=True):
                    st.markdown(
                        '<div class="panel-header">No Matching Models</div>'
                        '<div class="panel-caption">No models under this brand match the optional Body Type, Transmission, '
                        'Fuel, Seats, or Engine filters. Reset optional attributes to Auto-impute and run again.</div>',
                        unsafe_allow_html=True,
                    )
                return

            has_asking = committed_spec["price_vnd"] is not None
            med_est = float(snap_df["price_vnd"].median())
            lo_est = float(snap_df["price_vnd"].min())
            hi_est = float(snap_df["price_vnd"].max())
            lead = snap_df.iloc[0]

            # Stage 1: Summary Strip + Top 3 Models Cards
            with st.container(key=f"sv_reveal_s1_{seq}"):
                fourth_label = "Closest to Asking" if has_asking else "Most Liquid Model"
                fourth_val = str(lead["model"])
                fourth_sub = (
                    f"{ui_helpers.format_short_vnd(lead['price_vnd'])} · {lead['assessment']}"
                    if has_asking and lead.get("assessment")
                    else f"{int(lead['train_rows']):,} training ads"
                )
                st.markdown(
                    f'<div class="metrics-strip metrics-strip-4">'
                    f'  <div class="metric-cell"><div class="metric-cell-label">Models Evaluated</div>'
                    f'    <div class="metric-cell-val">{len(snap_df)} models</div>'
                    f'    <div class="metric-cell-sub">{html.escape(brand_value.strip())} · {int(year_val)}</div></div>'
                    f'  <div class="metric-cell"><div class="metric-cell-label">Lineup Median Est.</div>'
                    f'    <div class="metric-cell-val">{ui_helpers.format_short_vnd(med_est)}</div>'
                    f'    <div class="metric-cell-sub">Calibrated asking prices</div></div>'
                    f'  <div class="metric-cell"><div class="metric-cell-label">Lineup Price Spread</div>'
                    f'    <div class="metric-cell-val">{ui_helpers.format_short_vnd(lo_est).replace(" VND", "")} – {ui_helpers.format_short_vnd(hi_est)}</div>'
                    f'    <div class="metric-cell-sub">Lowest to highest model</div></div>'
                    f'  <div class="metric-cell"><div class="metric-cell-label">{fourth_label}</div>'
                    f'    <div class="metric-cell-val">{html.escape(fourth_val)}</div>'
                    f'    <div class="metric-cell-sub">{html.escape(fourth_sub)}</div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                top_cards = snap_df.head(3)
                cards_html = []
                for idx, (_, row) in enumerate(top_cards.iterrows()):
                    p10_v = row.get("p10_vnd")
                    p90_v = row.get("p90_vnd")
                    band_str = (
                        f"P10–P90: {ui_helpers.format_short_vnd(p10_v).replace(' VND', '')} – {ui_helpers.format_short_vnd(p90_v)}"
                        if pd.notna(p10_v) and pd.notna(p90_v)
                        else "P10–P90: Unavailable"
                    )
                    eng_str = f" · {float(row['engine_capacity']):.1f}L" if pd.notna(row.get("engine_capacity")) else ""
                    specs_line = (
                        f"{row['body_type']} · {row['transmission']} · {row['fuel_type']} · "
                        f"{int(row['seats'])} seats{eng_str} · {int(row['train_rows']):,} ads"
                    )
                    pill_txt = (
                        str(row["assessment"])
                        if (has_asking and row.get("assessment"))
                        else f"{int(row['train_rows']):,} ads"
                    )
                    rank_cls = " rec-rank-1" if idx == 0 else ""
                    rank_lbl = f"#{idx + 1} CLOSEST" if has_asking else f"#{idx + 1} LIQUIDITY"
                    cards_html.append(
                        f'<div class="rec-card{rank_cls}">'
                        f'  <div>'
                        f'    <div class="rec-top-row">'
                        f'      <span class="rec-rank-tag">{rank_lbl}</span>'
                        f'      <span class="rec-fit-pill">{html.escape(pill_txt)}</span>'
                        f'    </div>'
                        f'    <div class="rec-title">{html.escape(str(row["nameplate"]))} ({int(year_val)})</div>'
                        f'    <div class="rec-price">{ui_helpers.format_short_vnd(row["price_vnd"])}</div>'
                        f'    <div class="rec-band">{html.escape(band_str)}</div>'
                        f'  </div>'
                        f'  <div class="rec-specs">{html.escape(specs_line)}</div>'
                        f'</div>'
                    )
                st.markdown(f'<div class="rec-cards-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)

            # Stage 2: Horizontal Brand Lineup Price-Band Chart
            with st.container(key=f"sv_reveal_s2_{seq}", border=True):
                st.plotly_chart(
                    charts.brand_models_comparison_figure(
                        snap_df,
                        brand_value.strip(),
                        int(year_val),
                        asking_vnd=committed_spec["price_vnd"],
                    ),
                    width="stretch",
                )

            # Stage 3: Full Lineup Price Schedule & 1-Click Single-Model Dossier Handoff
            with st.container(key=f"sv_reveal_s3_{seq}", border=True):
                st.markdown(
                    f'<div class="panel-header">{html.escape(brand_value.strip())} ({int(year_val)}) Valuation Schedule</div>'
                    f'<div class="panel-caption">Select any model below to open its full single-car dossier, diagnostics, and What-If sensitivity curves.</div>',
                    unsafe_allow_html=True,
                )
                tbl_data: dict[str, object] = {
                    "Model": snap_df["model"].astype(str),
                    "Est. Price (VND)": pd.to_numeric(snap_df["price_vnd"], errors="coerce").astype("Int64"),
                    "P10–P90": [
                        f"{float(r['p10_vnd']) / 1e6:,.0f}–{float(r['p90_vnd']) / 1e6:,.0f}M"
                        if pd.notna(r.get("p10_vnd")) and pd.notna(r.get("p90_vnd"))
                        else "N/A"
                        for _, r in snap_df.iterrows()
                    ],
                }
                if has_asking:
                    tbl_data["Status"] = snap_df["assessment"].astype(str)
                tbl_data["Profile"] = [
                    f"{r['body_type']} · "
                    f"{'Auto' if str(r['transmission']) == 'Automatic' else ('MT' if str(r['transmission']) == 'Manual' else r['transmission'])} · "
                    f"{'Gas' if str(r['fuel_type']) == 'Gasoline' else ('EV' if str(r['fuel_type']) == 'Electric' else r['fuel_type'])} · "
                    f"{int(r['seats'])}s"
                    for _, r in snap_df.iterrows()
                ]
                tbl_data["Ads"] = pd.to_numeric(snap_df["train_rows"], errors="coerce").astype("Int64")

                tbl_df = pd.DataFrame(tbl_data)
                st.dataframe(
                    tbl_df,
                    width="stretch",
                    height=min(380, 42 + 35 * len(tbl_df)),
                    hide_index=True,
                    column_config={
                        "Est. Price (VND)": st.column_config.NumberColumn(format="localized", alignment="right"),
                        "Ads": st.column_config.NumberColumn(format="localized", alignment="right"),
                    },
                )

                open_indices = list(range(len(snap_df)))
                if st.session_state.get("sv_open_idx", 0) not in open_indices:
                    st.session_state["sv_open_idx"] = 0

                o1, o2 = st.columns([1.85, 1.0], gap="medium", vertical_alignment="bottom")
                with o1:
                    chosen_idx = st.selectbox(
                        "Open a specific model in Single-Car Dossier",
                        options=open_indices,
                        key="sv_open_idx",
                        format_func=lambda idx: (
                            f"{snap_df.iloc[idx]['nameplate']} ({int(year_val)}) — "
                            f"{ui_helpers.format_short_vnd(snap_df.iloc[idx]['price_vnd'])}"
                        ),
                    )
                with o2:
                    chosen_model = str(snap_df.iloc[int(chosen_idx)]["model"])
                    st.button(
                        "Open Single-Car Dossier →",
                        key="sv_open_model_btn",
                        type="secondary",
                        width="stretch",
                        on_click=_inspect_single_model_from_lineup,
                        args=(chosen_model, catalog),
                    )
            return

        # --- Branch B: Single Specific Model Dossier ---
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
        if just_evaluated:
            time.sleep(0.18)
            scan_slot.empty()

        train_count, seg_median = ui_helpers.lookup_segment_stats(catalog, brand_value, model_value)
        p10, p50, p90 = result.get("p10_vnd"), result.get("p50_vnd"), result.get("p90_vnd")
        width_ratio = ((p90 - p10) / result["price_vnd"]) if (p10 and p90 and result["price_vnd"]) else None
        assessment = result.get("assessment")

        # --- Stage 1: Primary Valuation Dossier ---
        with st.container(key=f"sv_reveal_s1_{seq}", border=True):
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
                    '<span class="status-pill" style="background:#2A2C32;border-color:#44464E;color:#FAF8F4;">'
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
                f'<div class="val-dossier-top">'
                f'  <div>'
                f'    <div class="val-eyebrow">Estimated Asking Price · {html.escape(brand_value.strip())} {html.escape(model_value.strip())} ({int(year_val)})</div>'
                f'    <div class="val-price">{ui_helpers.format_short_vnd(result["price_vnd"])}</div>'
                f'    <div class="val-exact">{ui_helpers.format_vnd(result["price_vnd"])}</div>'
                f'  </div>'
                f'  {status_html}'
                f'</div>'
                f'<div class="metrics-strip">'
                f'  <div class="metric-cell">'
                f'    <div class="metric-cell-label">Fair Band (P10–P90)</div>'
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

        # --- Stage 2: Anomaly & Screening Diagnostics ---
        with st.container(key=f"sv_reveal_s2_{seq}", border=True):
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
                    "high": ("#881337", "#FFF1F2", "#7D1722"),
                    "medium": ("#9A3412", "#FFF7ED", "#B45309"),
                    "low": ("#1D4ED8", "#EFF6FF", "#1D4ED8"),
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

        # --- Stage 3: Analytical Drill-Down (Inline Tabs) ---
        with st.container(key=f"sv_reveal_s3_{seq}", border=True):
            st.markdown('<div class="panel-header">Analytical Sensitivity &amp; Inference Trace</div>', unsafe_allow_html=True)
            trace = result.get("trace", {})
            record_json = json.dumps(record, sort_keys=True, ensure_ascii=False)
            bundle_str = str(DEFAULT_BUNDLE)
            sub_yr, sub_km, sub_trace = st.tabs([
                "Depreciation (Year)",
                "Usage (Odometer)",
                "Inference Trace",
            ])
            with sub_yr:
                yr_df = cached_what_if_year(
                    bundle_str,
                    record_json,
                    year_min=catalog["year_min"],
                    year_max=catalog["capture_year"],
                    span=3,
                )
                st.plotly_chart(
                    charts.what_if_figure(yr_df, "manufacture_year", "Manufacture Year", int(year_val)),
                    width="stretch",
                )
            with sub_km:
                km_df = cached_what_if_mileage(bundle_str, record_json)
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
    _render_section_opener(
        "02 · Portfolio Screening",
        "Batch CSV Valuation & Anomaly Screening",
        note="Upload raw listings (required: brand, model, manufacture_year; optional price_vnd enables Fair/Bargain/Overpriced/Suspicious screening) or evaluate the 6-listing sample.",
    )

    with st.container(border=True):
        u_col, s_col, d_col = st.columns([2.2, 1.0, 1.0], gap="medium", vertical_alignment="center")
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

    with st.container(key="balanced_batch_pair"):
        left_b, right_b = st.columns([1.0, 2.0], gap="large", border=True)
        with left_b:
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
        if "manufacture_year" in view.columns:
            view["manufacture_year"] = pd.to_numeric(view["manufacture_year"], errors="coerce").round().astype("Int64")
        if label_opts and selected_labels:
            view = view[view["assessment"].fillna("").isin(selected_labels) | (view["assessment"].fillna("") == "")]
        if warn_only:
            view = view[view["warnings"].fillna("").str.strip() != ""]

        col_cfg = {
            "manufacture_year": st.column_config.NumberColumn("Year", format="%d", alignment="right"),
            "mileage_km": st.column_config.NumberColumn("Odometer (km)", format="localized", alignment="right"),
            "asking_vnd": st.column_config.NumberColumn("Asking (VND)", format="localized", alignment="right"),
            "price_vnd": st.column_config.NumberColumn("Estimated (VND)", format="localized", alignment="right"),
            "p10_vnd": st.column_config.NumberColumn("P10 (VND)", format="localized", alignment="right"),
            "p90_vnd": st.column_config.NumberColumn("P90 (VND)", format="localized", alignment="right"),
        }

        with right_b:
            with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
                st.markdown(
                    f'<div class="panel-header" style="margin-bottom:0;">Screened Listings ({len(view):,} shown)</div>',
                    unsafe_allow_html=True,
                )
                st.download_button(
                    "Export Scored CSV",
                    data=scored.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"scored_{source_name or 'listings.csv'}",
                    mime="text/csv",
                )
            st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
            st.dataframe(view, width="stretch", height=368, hide_index=True, column_config=col_cfg)


def _render_market_tab(catalog: dict, tables: dict[str, pd.DataFrame]) -> None:
    saved_market = st.session_state.get("_saved_market")
    if isinstance(saved_market, dict):
        for key in _MARKET_STATE_KEYS:
            if key not in st.session_state and key in saved_market:
                st.session_state[key] = saved_market[key]

    _render_section_opener(
        "03 · Market Intelligence",
        "Vietnam Used-Car Market Report",
        note="Cross-sectional liquidity, value retention, and regional asking-price indexes derived strictly from frozen training statistics (zero raw CSV reads).",
    )

    top_df = tables["top_nameplates"]
    n_brands = len(catalog["brands"])
    n_provinces = len(catalog["provinces"])
    top_nameplate = str(top_df.iloc[0]["nameplate"]) if not top_df.empty else "N/A"
    top_count = int(top_df.iloc[0]["train_rows"]) if not top_df.empty else 0

    st.markdown(
        f'<div class="metrics-strip metrics-strip-4">'
        f'  <div class="metric-cell"><div class="metric-cell-label">Merged Market Corpus</div>'
        f'    <div class="metric-cell-val">100,887 listings</div>'
        f'    <div class="metric-cell-sub">8 secondary portals · 2026-10</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">Active Coverage</div>'
        f'    <div class="metric-cell-val">{n_brands} brands · {len(top_df):,} models</div>'
        f'    <div class="metric-cell-sub">{n_provinces} provinces indexed</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">Most Liquid Nameplate</div>'
        f'    <div class="metric-cell-val">{html.escape(top_nameplate)}</div>'
        f'    <div class="metric-cell-sub">{top_count:,} training listings</div></div>'
        f'  <div class="metric-cell"><div class="metric-cell-label">Grouped Deduplication</div>'
        f'    <div class="metric-cell-val">75,496 vehicle groups</div>'
        f'    <div class="metric-cell-sub">Zero cross-portal leakage</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    f1, _ = st.columns([1.1, 2.4], gap="large")
    with f1:
        brand_filter = st.selectbox(
            "Filter Nameplates by Brand",
            options=["All Brands"] + list(catalog["brands"]),
            key="market_brand_filter",
            on_change=_save_market_snapshot,
        )
    filtered = top_df if brand_filter == "All Brands" else top_df[top_df["brand"] == brand_filter]
    top_slice = filtered.head(15).copy()

    with st.container(key="balanced_market_1"):
        c_bar, c_tbl = st.columns(2, gap="large", border=True)
        with c_bar:
            st.plotly_chart(
                charts.horizontal_bar_figure(
                    top_slice,
                    x_col="train_rows",
                    y_col="nameplate",
                    title=f"Top {len(top_slice)} Nameplates by Training Volume ({brand_filter})",
                    x_title="Training Listings",
                    color="#7D1722",
                    height=410,
                ),
                width="stretch",
            )
        with c_tbl:
            st.markdown('<div class="panel-header">Nameplate Volume &amp; Median Price</div>', unsafe_allow_html=True)
            display_tbl = top_slice[["nameplate", "train_rows", "median_price_vnd"]].rename(columns={
                "nameplate": "Nameplate",
                "train_rows": "Train Ads",
                "median_price_vnd": "Median Asking (VND)",
            })
            st.dataframe(
                display_tbl,
                width="stretch",
                height=368,
                hide_index=True,
                column_config={
                    "Train Ads": st.column_config.NumberColumn(format="localized", alignment="right"),
                    "Median Asking (VND)": st.column_config.NumberColumn(format="localized", alignment="right"),
                },
            )

    st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
    with st.container(key="balanced_market_2"):
        m1, m2 = st.columns(2, gap="large", border=True)
        with m1:
            ret_df = tables["brand_retention"].head(15)
            st.plotly_chart(
                charts.horizontal_bar_figure(
                    ret_df,
                    x_col="retention_rate",
                    y_col="brand",
                    title="Cross-Sectional Brand Retention Rate (Age 5–6 vs. Age 1–2)",
                    x_title="Median Price Ratio (higher = stronger retention)",
                    color="#23252A",
                    height=385,
                ),
                width="stretch",
            )
            st.caption(
                "Cross-sectional ratio across distinct vehicles listed in 2026-10 "
                "(brands with >= 20 listings in both age bands), not a single-car lifecycle trace."
            )
        with m2:
            prov_view = st.radio(
                "Province Index View",
                options=["Top 15 Highest-Priced", "Bottom 10 Lowest-Priced"],
                horizontal=True,
                key="market_prov_view",
                on_change=_save_market_snapshot,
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
                    color="#7D1722",
                    height=332,
                ),
                width="stretch",
            )
            st.caption(
                "Empirical-Bayes shrinkage pulls small-sample provinces toward the national median (1.00)."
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

    _render_section_opener(
        "04 · Technical Dossier",
        "Model Card, Validation & Structural Limitations",
        note="Frozen v2 bundle specification, conformal prediction calibration, validation error diagnostics, and documented scope boundaries.",
    )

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

    st.markdown('<div class="group-label" style="margin-top:1.1rem;">Technical Configuration &amp; Structural Limitations</div>', unsafe_allow_html=True)
    with st.container(key="model_spec_row"):
        spec_col, lim_col = st.columns([1.0, 1.65], gap="large", vertical_alignment="top")
        with spec_col:
            with st.container(border=True, height="stretch"):
                st.markdown('<div class="panel-header">Bundle Specification</div>', unsafe_allow_html=True)
                st.markdown(
                    f'<table class="kv-table">'
                    f'<tr><td class="kv-key">Architecture</td><td class="kv-val">LightGBM Regressor</td></tr>'
                    f'<tr><td class="kv-key">Feature Count</td><td class="kv-val">{len(meta.get("features", []))} (7 interactions + 6 aggregates)</td></tr>'
                    f'<tr><td class="kv-key">Training Corpus</td><td class="kv-val">100,887 listings · 8 markets</td></tr>'
                    f'<tr><td class="kv-key">Snapshot Window</td><td class="kv-val">2026-10-29 / 2026-10-30</td></tr>'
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
            cards_html = "".join(
                f'<div class="limit-box"><div class="limit-num">LIMITATION {num}</div>'
                f'<div class="limit-title">{title}</div>'
                f'<p class="limit-body">{body}</p></div>'
                for num, title, body in limits
            )
            st.markdown(f'<div class="limits-grid">{cards_html}</div>', unsafe_allow_html=True)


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

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Valuation & Listing Check",
            "Batch CSV Screening",
            "Market Insights",
            "Model Card & Limitations",
        ],
        key="nav_tab",
        on_change="rerun",
        bind="query-params",
    )
    with tab1:
        if tab1.open:
            _render_valuation_tab(predictor, catalog)
    with tab2:
        if tab2.open:
            _render_batch_tab(predictor)
    with tab3:
        if tab3.open:
            _render_market_tab(catalog, tables)
    with tab4:
        if tab4.open:
            _render_model_card_tab(catalog)


if __name__ == "__main__":
    main()
