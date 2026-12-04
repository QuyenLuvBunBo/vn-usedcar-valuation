"""Interactive Plotly chart builders for the Streamlit web UI."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from app.ui_helpers import ASSESSMENT_META, format_vnd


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
            line=dict(color="rgba(29, 78, 216, 0.25)", width=26),
            name="80% Band (P10–P90)",
            hovertemplate=f"P10–P90 Band: {format_vnd(p10)} .. {format_vnd(p90)}<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=[p10_m, p90_m],
            y=[0, 0],
            mode="markers+text",
            marker=dict(symbol="line-ns-open", size=18, line=dict(color="#1D4ED8", width=2)),
            text=[f"P10: {p10_m:,.0f}M", f"P90: {p90_m:,.0f}M"],
            textposition="bottom center",
            showlegend=False,
            hoverinfo="skip",
        ))

    if p50 is not None:
        fig.add_trace(go.Scatter(
            x=[float(p50) / 1e6],
            y=[0],
            mode="markers",
            marker=dict(symbol="circle-open", size=11, color="#475569", line=dict(width=2)),
            name="P50 Quantile",
            hovertemplate=f"P50 Quantile: {format_vnd(p50)}<extra></extra>",
        ))

    if segment_median:
        seg_m = float(segment_median) / 1e6
        fig.add_vline(
            x=seg_m,
            line_dash="dash",
            line_color="#64748B",
            line_width=1.5,
            annotation_text=f"Nameplate Median ({seg_m:,.0f}M)",
            annotation_position="top",
            annotation_font=dict(size=11, color="#475569"),
        )

    est_m = price / 1e6
    fig.add_trace(go.Scatter(
        x=[est_m],
        y=[0],
        mode="markers+text",
        marker=dict(symbol="diamond", size=15, color="#1D4ED8", line=dict(color="#FFFFFF", width=1.5)),
        text=[f"Est: {est_m:,.0f}M"],
        textposition="top center",
        textfont=dict(color="#1D4ED8", size=12),
        name="Estimated Price",
        hovertemplate=f"Estimated Price: {format_vnd(price)}<extra></extra>",
    ))

    if assessment is not None:
        asking = float(assessment["asking_vnd"])
        ask_m = asking / 1e6
        label = assessment["label"]
        color = ASSESSMENT_META.get(label, {}).get("fg", "#BE123C")
        fig.add_trace(go.Scatter(
            x=[ask_m],
            y=[0],
            mode="markers+text",
            marker=dict(symbol="star", size=16, color=color, line=dict(color="#FFFFFF", width=1.2)),
            text=[f"Asking: {ask_m:,.0f}M ({label})"],
            textposition="bottom center",
            textfont=dict(color=color, size=12),
            name=f"Asking ({label})",
            hovertemplate=f"Asking Price ({label}): {format_vnd(asking)}<extra></extra>",
        ))

    fig.update_layout(
        height=215,
        margin=dict(l=20, r=20, t=35, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Price (Million VND)", showgrid=True, gridcolor="#E2E8F0", zeroline=False),
        yaxis=dict(visible=False, range=[-0.65, 0.7]),
        legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="left", x=0, font=dict(size=11)),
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
            fillcolor="rgba(29, 78, 216, 0.14)",
            name="P10–P90 Band",
            hoverinfo="skip",
        ))

    fig.add_trace(go.Scatter(
        x=x_vals,
        y=df["price_vnd"] / 1e6,
        mode="lines+markers",
        line=dict(color="#1D4ED8", width=2.5),
        marker=dict(size=7, color="#1D4ED8"),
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
                marker=dict(symbol="star", size=14, color="#D97706", line=dict(color="#FFFFFF", width=1)),
                name="Current Vehicle",
                hovertemplate=f"Current ({current_x}): {y_cur:,.1f}M VND<extra></extra>",
            ))

    fig.update_layout(
        height=310,
        margin=dict(l=20, r=20, t=20, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title=x_title, showgrid=True, gridcolor="#E2E8F0"),
        yaxis=dict(title="Estimated Price (Million VND)", showgrid=True, gridcolor="#E2E8F0"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


def batch_assessment_figure(summary: dict[str, int]) -> go.Figure:
    """Donut chart summarizing batch CSV assessment labels."""
    items = [
        ("Fair", summary.get("fair", 0), ASSESSMENT_META["Fair"]["fg"]),
        ("Bargain", summary.get("bargain", 0), ASSESSMENT_META["Bargain"]["fg"]),
        ("Overpriced", summary.get("overpriced", 0), ASSESSMENT_META["Overpriced"]["fg"]),
        ("Suspicious", summary.get("suspicious", 0), ASSESSMENT_META["Suspicious"]["fg"]),
        ("Valuation Only", summary.get("unassessed", 0), "#64748B"),
    ]
    labels = [label for label, count, _ in items if count > 0]
    values = [count for _, count, _ in items if count > 0]
    colors = [color for _, count, color in items if count > 0]

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.56,
        marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
        textinfo="label+value",
        hovertemplate="%{label}: %{value} listings (%{percent})<extra></extra>",
    )])
    fig.update_layout(
        height=290,
        margin=dict(l=10, r=10, t=20, b=10),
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
    color: str = "#1D4ED8",
    height: int = 420,
) -> go.Figure:
    """Horizontal bar chart ordered with the top row at the top."""
    ordered = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=ordered[x_col],
        y=ordered[y_col],
        orientation="h",
        marker_color=color,
        hovertemplate="%{y}: %{x:.3f}<extra></extra>"
        if pd.api.types.is_float_dtype(ordered[x_col])
        else "%{y}: %{x:,}<extra></extra>",
    ))
    if ref_line is not None:
        fig.add_vline(
            x=ref_line,
            line_dash="dash",
            line_color="#475569",
            line_width=1.4,
            annotation_text=f"Baseline ({ref_line:.2f})",
            annotation_position="top right",
        )
    fig.update_layout(
        title=dict(text=title, font=dict(size=15)),
        height=height,
        margin=dict(l=10, r=20, t=42, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title=x_title, showgrid=True, gridcolor="#E2E8F0"),
        yaxis=dict(automargin=True),
    )
    return fig
