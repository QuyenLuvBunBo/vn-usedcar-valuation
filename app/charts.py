"""Interactive Plotly chart builders for the automotive analytics UI."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from app.ui_helpers import ASSESSMENT_META, format_vnd

_FONT = dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", color="#4C4B47")
_TITLE_FONT = dict(family="Cormorant Garamond, Georgia, serif", size=18, color="#171717")
_HOVERLABEL = dict(bgcolor="#FFFFFF", bordercolor="#D2CBBF", font=dict(color="#171717", size=12))
_GRID = "#EAE5DC"
_BURGUNDY = "#7D1722"
_GOLD = "#A98647"
_SLATE = "#23252A"


def price_band_figure(result: dict, segment_median: float | None = None) -> go.Figure:
    """Horizontal valuation range gauge showing P10–P90, P50, estimate, and asking price."""
    price = float(result["price_vnd"])
    p10 = result.get("p10_vnd")
    p50 = result.get("p50_vnd")
    p90 = result.get("p90_vnd")
    assessment = result.get("assessment")

    fig = go.Figure()

    if p10 is not None and p90 is not None:
        p10_m, p90_m = float(p10) / 1e6, float(p90) / 1e6
        fig.add_trace(go.Scatter(
            x=[p10_m, p90_m],
            y=[0, 0],
            mode="lines",
            line=dict(color="rgba(125, 23, 34, 0.14)", width=20),
            name="80% Band (P10–P90)",
            hovertemplate=f"P10–P90 Band: {format_vnd(p10)} .. {format_vnd(p90)}<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=[p10_m, p90_m],
            y=[0, 0],
            mode="markers+text",
            marker=dict(symbol="line-ns-open", size=16, line=dict(color=_BURGUNDY, width=2)),
            text=[f"P10: {p10_m:,.0f}M", f"P90: {p90_m:,.0f}M"],
            textposition="bottom center",
            textfont=dict(size=11, color="#4C4B47"),
            showlegend=False,
            hoverinfo="skip",
        ))

    if p50 is not None:
        fig.add_trace(go.Scatter(
            x=[float(p50) / 1e6],
            y=[0],
            mode="markers",
            marker=dict(symbol="circle-open", size=10, color="#4C4B47", line=dict(width=1.8)),
            name="P50 Quantile",
            hovertemplate=f"P50 Quantile: {format_vnd(p50)}<extra></extra>",
        ))

    est_m = price / 1e6
    xs = [est_m]
    if p10 is not None:
        xs.append(float(p10) / 1e6)
    if p50 is not None:
        xs.append(float(p50) / 1e6)
    if p90 is not None:
        xs.append(float(p90) / 1e6)
    if segment_median:
        xs.append(float(segment_median) / 1e6)
    if assessment is not None:
        xs.append(float(assessment["asking_vnd"]) / 1e6)
    span = max(max(xs) - min(xs), 120.0)
    pad = max(span * 0.22, 55.0)
    x_range = [max(0.0, min(xs) - pad), max(xs) + pad]
    x_mid = 0.5 * (x_range[0] + x_range[1])

    if segment_median:
        seg_m = float(segment_median) / 1e6
        fig.add_vline(
            x=seg_m,
            line_dash="dash",
            line_color=_GOLD,
            line_width=1.5,
        )
        fig.add_annotation(
            x=seg_m,
            y=0.92,
            xref="x",
            yref="paper",
            xanchor="right" if seg_m > x_mid else "left",
            xshift=-5 if seg_m > x_mid else 5,
            yanchor="bottom",
            showarrow=False,
            text=f"Segment Median ({seg_m:,.0f}M)",
            font=dict(size=11, color=_GOLD),
        )

    fig.add_trace(go.Scatter(
        x=[est_m],
        y=[0],
        mode="markers+text",
        marker=dict(symbol="diamond", size=13, color=_BURGUNDY, line=dict(color="#FFFFFF", width=1.5)),
        text=[f"Est: {est_m:,.0f}M"],
        textposition="top center",
        textfont=dict(color=_BURGUNDY, size=11),
        name="Estimated Price",
        hovertemplate=f"Estimated Price: {format_vnd(price)}<extra></extra>",
    ))

    if assessment is not None:
        asking = float(assessment["asking_vnd"])
        ask_m = asking / 1e6
        label = assessment["label"]
        color = ASSESSMENT_META.get(label, {}).get("fg", _BURGUNDY)
        fig.add_trace(go.Scatter(
            x=[ask_m],
            y=[0],
            mode="markers+text",
            marker=dict(symbol="star", size=14, color=color, line=dict(color="#FFFFFF", width=1.1)),
            text=[f"Asking: {ask_m:,.0f}M ({label})"],
            textposition="bottom center",
            textfont=dict(color=color, size=11),
            name=f"Asking ({label})",
            hovertemplate=f"Asking Price ({label}): {format_vnd(asking)}<extra></extra>",
        ))

    fig.update_layout(
        height=215,
        margin=dict(l=16, r=16, t=56, b=16),
        font=_FONT,
        hoverlabel=_HOVERLABEL,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Price (Million VND)", range=x_range, showgrid=True, gridcolor=_GRID, zeroline=False),
        yaxis=dict(visible=False, range=[-0.68, 0.68]),
        legend=dict(orientation="h", yanchor="bottom", y=1.22, xanchor="left", x=0, font=dict(size=11)),
    )
    return fig


def what_if_figure(df: pd.DataFrame, x_col: str, x_title: str,
                   current_x: float | None = None) -> go.Figure:
    """Line chart with shaded P10–P90 ribbon for What-If sensitivity curves."""
    fig = go.Figure()
    if df.empty:
        return fig

    x_vals = df[x_col]
    if df["p10_vnd"].notna().all() and df["p90_vnd"].notna().all():
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=df["p90_vnd"] / 1e6,
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip",
        ))
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=df["p10_vnd"] / 1e6,
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(125, 23, 34, 0.11)",
            name="P10–P90 Band",
            hoverinfo="skip",
        ))

    fig.add_trace(go.Scatter(
        x=x_vals,
        y=df["price_vnd"] / 1e6,
        mode="lines+markers",
        line=dict(color=_BURGUNDY, width=2.2),
        marker=dict(size=6, color=_BURGUNDY),
        name="Estimated Price",
        hovertemplate=f"{x_title}: %{{x}}<br>Estimate: %{{y:,.1f}}M VND<extra></extra>",
    ))

    if current_x is not None:
        match = df[df[x_col] == current_x]
        if not match.empty:
            y_cur = float(match["price_vnd"].iloc[0]) / 1e6
            fig.add_trace(go.Scatter(
                x=[current_x],
                y=[y_cur],
                mode="markers",
                marker=dict(symbol="star", size=13, color=_GOLD, line=dict(color="#FFFFFF", width=1)),
                name="Current Vehicle",
                hovertemplate=f"Current ({current_x}): {y_cur:,.1f}M VND<extra></extra>",
            ))

    fig.update_layout(
        height=275,
        margin=dict(l=14, r=14, t=18, b=16),
        font=_FONT,
        hoverlabel=_HOVERLABEL,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title=x_title, showgrid=False),
        yaxis=dict(title="Estimated Price (Million VND)", showgrid=True, gridcolor=_GRID),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=11)),
    )
    return fig


def batch_assessment_figure(summary: dict[str, int]) -> go.Figure:
    """Restrained donut chart summarizing batch CSV assessment labels."""
    items = [
        ("Fair", summary.get("fair", 0), ASSESSMENT_META["Fair"]["fg"]),
        ("Bargain", summary.get("bargain", 0), ASSESSMENT_META["Bargain"]["fg"]),
        ("Overpriced", summary.get("overpriced", 0), ASSESSMENT_META["Overpriced"]["fg"]),
        ("Suspicious", summary.get("suspicious", 0), ASSESSMENT_META["Suspicious"]["fg"]),
        ("Valuation Only", summary.get("unassessed", 0), "#76736D"),
    ]
    labels = [label for label, count, _ in items if count > 0]
    values = [count for _, count, _ in items if count > 0]
    colors = [color for _, count, color in items if count > 0]

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.64,
        marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
        textinfo="label+value",
        textfont=dict(size=11),
        hovertemplate="%{label}: %{value} listings (%{percent})<extra></extra>",
    )])
    fig.update_layout(
        height=245,
        margin=dict(l=8, r=8, t=14, b=8),
        font=_FONT,
        hoverlabel=_HOVERLABEL,
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    return fig


def horizontal_bar_figure(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    x_title: str,
    ref_line: float | None = None,
    color: str = _SLATE,
    height: int = 400,
) -> go.Figure:
    """Horizontal bar chart ordered with the top row at the top."""
    ordered = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=ordered[x_col],
        y=ordered[y_col],
        orientation="h",
        marker=dict(color=color, line=dict(color="rgba(255,255,255,0.25)", width=0.5)),
        hovertemplate="%{y}: %{x:.3f}<extra></extra>"
        if pd.api.types.is_float_dtype(ordered[x_col])
        else "%{y}: %{x:,}<extra></extra>",
    ))
    if ref_line is not None:
        fig.add_vline(
            x=ref_line,
            line_dash="dash",
            line_color=_GOLD,
            line_width=1.5,
            annotation_text=f"Baseline ({ref_line:.2f})",
            annotation_position="bottom right",
            annotation_y=1.02,
            annotation_yref="paper",
            annotation_font=dict(size=11, color=_GOLD),
        )
    fig.update_layout(
        title=dict(text=title, font=_TITLE_FONT),
        height=height,
        margin=dict(l=12, r=18, t=50, b=18),
        font=_FONT,
        hoverlabel=_HOVERLABEL,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title=x_title, showgrid=True, gridcolor=_GRID, zeroline=False),
        yaxis=dict(automargin=True),
    )
    return fig


def budget_recommendations_figure(
    df: pd.DataFrame,
    budget_min_vnd: float,
    budget_max_vnd: float,
) -> go.Figure:
    """Compare Top-10 recommended configurations' P10–P90 bands against the buyer budget."""
    fig = go.Figure()
    if df.empty:
        return fig

    top = df.head(10).iloc[::-1].reset_index(drop=True)
    y_labels: list[str] = []
    seen_labels: dict[str, int] = {}
    for _, row in top.iterrows():
        base = f"{row['model']} ({int(row['manufacture_year'])})"
        count = seen_labels.get(base, 0) + 1
        seen_labels[base] = count
        y_labels.append(base if count == 1 else f"{base} #{count}")

    b_lo_m = float(min(budget_min_vnd, budget_max_vnd)) / 1e6
    b_hi_m = float(max(budget_min_vnd, budget_max_vnd)) / 1e6

    xs: list[float] = [b_lo_m, b_hi_m]
    band_x: list[float | None] = []
    band_y: list[str | None] = []
    has_any_band = False

    est_m: list[float] = []
    customdata: list[list[str]] = []
    for lbl, (_, row) in zip(y_labels, top.iterrows()):
        price_val = float(row["price_vnd"])
        price_m = price_val / 1e6
        est_m.append(price_m)
        xs.append(price_m)

        p10_val = row.get("p10_vnd")
        p90_val = row.get("p90_vnd")
        if p10_val is not None and p90_val is not None and pd.notna(p10_val) and pd.notna(p90_val):
            has_any_band = True
            p10_m = float(p10_val) / 1e6
            p90_m = float(p90_val) / 1e6
            xs.extend([p10_m, p90_m])
            band_x.extend([p10_m, p90_m, None])
            band_y.extend([lbl, lbl, None])
            band_str = f"{format_vnd(p10_val)} .. {format_vnd(p90_val)}"
        else:
            band_str = "Unavailable"

        customdata.append([
            str(row.get("nameplate") or ""),
            str(int(row["manufacture_year"])),
            format_vnd(price_val),
            band_str,
            f"{float(row.get('fit_score') or 0):.1f}%",
            str(row.get("match_tier") or ""),
        ])

    if has_any_band:
        fig.add_trace(go.Scatter(
            x=band_x,
            y=band_y,
            mode="lines",
            line=dict(color="rgba(125, 23, 34, 0.28)", width=9),
            name="Fair Band (P10–P90)",
            hoverinfo="skip",
        ))

    fig.add_trace(go.Scatter(
        x=est_m,
        y=y_labels,
        mode="markers",
        marker=dict(symbol="diamond", size=10, color=_BURGUNDY, line=dict(color="#FFFFFF", width=1.1)),
        name="Estimated Fair Price",
        customdata=customdata,
        hovertemplate=(
            "<b>%{customdata[0]} (%{customdata[1]})</b><br>"
            "Estimated: %{customdata[2]}<br>"
            "P10–P90: %{customdata[3]}<br>"
            "Fit Score: %{customdata[4]} · %{customdata[5]}<extra></extra>"
        ),
    ))

    fig.add_vrect(
        x0=b_lo_m,
        x1=b_hi_m,
        fillcolor="rgba(169, 134, 71, 0.13)",
        line_width=0,
        layer="below",
    )
    for bx in (b_lo_m, b_hi_m):
        fig.add_vline(
            x=bx,
            line_dash="dash",
            line_color=_GOLD,
            line_width=1.4,
        )

    span = max(max(xs) - min(xs), 80.0)
    pad = max(span * 0.14, 40.0)
    x_range = [max(0.0, min(xs) - pad), max(xs) + pad]
    b_mid_m = 0.5 * (b_lo_m + b_hi_m)

    fig.add_annotation(
        x=b_mid_m,
        y=1.01,
        xref="x",
        yref="paper",
        xanchor="center",
        yanchor="bottom",
        showarrow=False,
        text=f"Target Budget ({b_lo_m:,.0f}M–{b_hi_m:,.0f}M)",
        font=dict(size=11, color=_GOLD),
    )

    fig.update_layout(
        title=dict(text="Top Configurations vs. Target Budget Window", font=_TITLE_FONT, y=0.97, yanchor="top"),
        height=max(280, 70 + 30 * len(top)),
        margin=dict(l=12, r=18, t=66, b=66),
        font=_FONT,
        hoverlabel=_HOVERLABEL,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Price (Million VND)", range=x_range, showgrid=True, gridcolor=_GRID, zeroline=False),
        yaxis=dict(automargin=True),
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="left", x=0, font=dict(size=11)),
    )
    return fig


def brand_models_comparison_figure(
    df: pd.DataFrame,
    brand: str,
    year: int,
    asking_vnd: float | None = None,
) -> go.Figure:
    """Horizontal P10–P90 price-band comparison across models of one brand for a given year."""
    fig = go.Figure()
    if df.empty:
        return fig

    top = df.head(12).iloc[::-1].reset_index(drop=True)
    y_labels = [str(m) for m in top["model"]]

    xs: list[float] = []
    band_x: list[float | None] = []
    band_y: list[str | None] = []
    has_any_band = False
    est_m: list[float] = []
    customdata: list[list[str]] = []

    for lbl, (_, row) in zip(y_labels, top.iterrows()):
        price_val = float(row["price_vnd"])
        price_m = price_val / 1e6
        est_m.append(price_m)
        xs.append(price_m)

        p10_val = row.get("p10_vnd")
        p90_val = row.get("p90_vnd")
        if p10_val is not None and p90_val is not None and pd.notna(p10_val) and pd.notna(p90_val):
            has_any_band = True
            p10_m = float(p10_val) / 1e6
            p90_m = float(p90_val) / 1e6
            xs.extend([p10_m, p90_m])
            band_x.extend([p10_m, p90_m, None])
            band_y.extend([lbl, lbl, None])
            band_str = f"{format_vnd(p10_val)} .. {format_vnd(p90_val)}"
        else:
            band_str = "Unavailable"

        assess_lbl = str(row.get("assessment") or "")
        assess_txt = f" · {assess_lbl}" if assess_lbl else ""
        customdata.append([
            str(row.get("nameplate") or ""),
            format_vnd(price_val),
            band_str,
            f"{int(row.get('train_rows') or 0):,} ads{assess_txt}",
        ])

    if has_any_band:
        fig.add_trace(go.Scatter(
            x=band_x,
            y=band_y,
            mode="lines",
            line=dict(color="rgba(125, 23, 34, 0.28)", width=9),
            name="Fair Band (P10–P90)",
            hoverinfo="skip",
        ))

    fig.add_trace(go.Scatter(
        x=est_m,
        y=y_labels,
        mode="markers",
        marker=dict(symbol="diamond", size=10, color=_BURGUNDY, line=dict(color="#FFFFFF", width=1.1)),
        name="Estimated Fair Price",
        customdata=customdata,
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            "Estimated: %{customdata[1]}<br>"
            "P10–P90: %{customdata[2]}<br>"
            "Support: %{customdata[3]}<extra></extra>"
        ),
    ))

    asking_m: float | None = None
    if asking_vnd is not None and pd.notna(asking_vnd) and float(asking_vnd) > 0:
        asking_m = float(asking_vnd) / 1e6
        xs.append(asking_m)

    span = max(max(xs) - min(xs), 80.0) if xs else 100.0
    pad = max(span * 0.14, 40.0)
    x_range = [max(0.0, min(xs) - pad), max(xs) + pad] if xs else [0.0, 1000.0]

    if asking_m is not None:
        x_mid = 0.5 * (x_range[0] + x_range[1])
        fig.add_vline(x=asking_m, line_dash="dash", line_color=_GOLD, line_width=1.6)
        fig.add_annotation(
            x=asking_m,
            y=1.01,
            xref="x",
            yref="paper",
            xanchor="right" if asking_m > x_mid else "left",
            xshift=-5 if asking_m > x_mid else 5,
            yanchor="bottom",
            showarrow=False,
            text=f"Asking ({asking_m:,.0f}M)",
            font=dict(size=11, color=_GOLD),
        )

    fig.update_layout(
        title=dict(text=f"{brand} Lineup Valuations ({int(year)} Model Year)", font=_TITLE_FONT, y=0.97, yanchor="top"),
        height=max(290, 72 + 29 * len(top)),
        margin=dict(l=12, r=18, t=66, b=66),
        font=_FONT,
        hoverlabel=_HOVERLABEL,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Price (Million VND)", range=x_range, showgrid=True, gridcolor=_GRID, zeroline=False),
        yaxis=dict(automargin=True),
        legend=dict(orientation="h", yanchor="top", y=-0.20, xanchor="left", x=0, font=dict(size=11)),
    )
    return fig
