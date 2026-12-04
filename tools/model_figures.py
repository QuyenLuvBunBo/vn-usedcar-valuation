"""Model evaluation figures and v2 permutation importance for the report and docs.

Reads only the frozen v2 bundle, the validation feature table, label flags, benchmark results,
and readiness summary — **fits nothing** and **never reads the test split**.

Produces:
    data/master/v2/feature_importance_v2.csv
    docs/figures/fig6_benchmark_models.png
    docs/figures/fig7_predicted_vs_asking.png
    docs/figures/fig8_error_and_coverage_by_band.png
    docs/figures/fig9_feature_importance_v2.png

Run:
    python -m tools.model_figures
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common import config  # noqa: E402
from src.models.predict import DEFAULT_BUNDLE  # noqa: E402

REPO = config.ROOT
V2_DIR = config.DATA_MASTER / "v2"
DEFAULT_VAL_FEATURES = V2_DIR / "val_features_full.csv"
DEFAULT_FLAGS = config.DATA_MASTER / "label_flags.csv"
DEFAULT_BENCHMARK = REPO / "docs" / "model_results.json"
DEFAULT_READINESS = config.DATA_MASTER / "readiness_v2.json"
DEFAULT_IMPORTANCE_OUT = V2_DIR / "feature_importance_v2.csv"
DEFAULT_FIGURES = REPO / "docs" / "figures"


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _save(fig, path: Path) -> None:
    plt = _plt()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def prepare_matrix(features: pd.DataFrame, bundle: Path) -> pd.DataFrame:
    """Align the v2 feature frame to the bundle's exact column order and categorical levels."""
    metadata = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    categories = json.loads((bundle / "categories.json").read_text(encoding="utf-8"))["categories"]
    x = features[metadata["features"]].copy()
    for column, values in categories.items():
        if column in x.columns:
            text = x[column].astype(str)
            x[column] = pd.Categorical(text.where(text.isin(values)), categories=values)
    return x


def permutation_importance_v2(model, x_val: pd.DataFrame, y_val_log: np.ndarray,
                              repeats: int = 5, sample_rows: int = 4000,
                              seed: int = 42) -> pd.DataFrame:
    """Permutation importance (RMSE increase in log-price space) on a fixed-seed val slice."""
    from sklearn.inspection import permutation_importance

    n_rows = min(sample_rows, len(x_val))
    rng = np.random.RandomState(seed)
    index = rng.choice(len(x_val), n_rows, replace=False) if n_rows < len(x_val) else np.arange(len(x_val))
    x_slice = x_val.iloc[index]
    y_slice = np.asarray(y_val_log, dtype=float)[index]
    result = permutation_importance(model, x_slice, y_slice, n_repeats=repeats,
                                    random_state=seed, n_jobs=-1,
                                    scoring="neg_mean_squared_error")
    table = pd.DataFrame({
        "feature": list(x_val.columns),
        "importance": np.sqrt(np.maximum(0.0, result.importances_mean)),
        "std": np.sqrt(np.abs(result.importances_std)),
    })
    return table.sort_values("importance", ascending=False).reset_index(drop=True)


def benchmark_rows(benchmark_path: Path, metadata: dict) -> list[dict]:
    """Collect deduplicated full-feature validation benchmark rows plus the adopted v2 model."""
    payload = json.loads(benchmark_path.read_text(encoding="utf-8"))
    best_by_model: dict[str, dict] = {}
    for row in payload.get("results", []):
        if row.get("holdout") != "val" or row.get("features") != "full" or row.get("quantiles"):
            continue
        name = str(row["model"])
        prev = best_by_model.get(name)
        if prev is None or float(row.get("r2_log", -1.0)) > float(prev.get("r2_log", -1.0)):
            best_by_model[name] = row

    rows = [
        {
            "model": name,
            "mape": float(entry["mape"]),
            "clean_mape": float(entry.get("clean_mape", entry["mape"])),
            "r2_log": float(entry["r2_log"]),
        }
        for name, entry in best_by_model.items()
    ]
    metrics = metadata.get("metrics") or {}
    val_full = metrics.get("val_full") or {}
    val_clean = metrics.get("val_clean") or {}
    if val_full:
        rows.append({
            "model": "LightGBM v2 (adopted)",
            "mape": float(val_full["mape"]),
            "clean_mape": float(val_clean.get("mape", val_full["mape"])),
            "r2_log": float(val_full.get("r2_log", 0.0)),
        })
    return rows


def plot_benchmark(rows: list[dict], path: Path) -> None:
    """Horizontal grouped bar chart comparing validation MAPE (all vs clean) across models."""
    plt = _plt()
    ordered = sorted(rows, key=lambda item: item["clean_mape"], reverse=True)
    labels = [item["model"] for item in ordered]
    mape_all = [item["mape"] * 100.0 for item in ordered]
    mape_clean = [item["clean_mape"] * 100.0 for item in ordered]

    y = np.arange(len(labels))
    height = 0.38
    fig, axis = plt.subplots(figsize=(9, max(4.8, 0.45 * len(labels))))
    axis.barh(y + height / 2, mape_all, height=height, label="All validation rows", color="#8da0cb")
    axis.barh(y - height / 2, mape_clean, height=height, label="Clean rows (no quality flag)",
              color="#2b6cb0")
    axis.set_yticks(y)
    axis.set_yticklabels(labels)
    axis.set_xlabel("Mean Absolute Percentage Error (%)")
    axis.set_title("Validation MAPE by model (full feature set)")
    axis.legend(loc="upper right")
    axis.grid(axis="x", linestyle="--", alpha=0.35)
    _save(fig, path)


def plot_predicted_vs_asking(actual_vnd: np.ndarray, pred_vnd: np.ndarray,
                             deposit_mask: np.ndarray, path: Path) -> None:
    """Scatter plot of log10(asking price) vs log10(predicted price) with deposit ads highlighted."""
    plt = _plt()
    actual = np.asarray(actual_vnd, dtype=float)
    pred = np.asarray(pred_vnd, dtype=float)
    mask = np.asarray(deposit_mask, dtype=bool)
    valid = (actual > 0) & (pred > 0)
    x = np.log10(actual[valid])
    y = np.log10(pred[valid])
    dep = mask[valid]

    fig, axis = plt.subplots(figsize=(6.8, 6.2))
    axis.scatter(x[~dep], y[~dep], s=8, alpha=0.18, color="#3b6ea5", edgecolors="none",
                 label=f"Regular listings ({int((~dep).sum()):,})")
    if dep.any():
        axis.scatter(x[dep], y[dep], s=14, alpha=0.65, color="#d9480f", edgecolors="none",
                     label=f"Deposit-flagged ads ({int(dep.sum()):,})")
    low = float(min(x.min(), y.min()))
    high = float(max(x.max(), y.max()))
    axis.plot([low, high], [low, high], linestyle="--", color="#222222", linewidth=1.1,
              label="Parity (predicted = asking)")
    axis.set_xlabel("log10(Asking price, VND)")
    axis.set_ylabel("log10(Predicted price, VND)")
    axis.set_title(f"Predicted vs. asking price on validation ({len(x):,} listings)")
    axis.legend(loc="upper left")
    axis.grid(linestyle="--", alpha=0.3)
    _save(fig, path)


def plot_error_and_coverage_by_band(by_band_all: list[dict], by_band_clean: list[dict],
                                    path: Path) -> None:
    """Two-panel chart: percentage error and P10-P90 interval coverage across price bands."""
    plt = _plt()
    clean_map = {row["slice"]: row for row in by_band_clean}
    bands = [row["slice"] for row in by_band_all if row.get("rows")]
    mape_all = [row["mape"] * 100.0 for row in by_band_all if row.get("rows")]
    med_all = [row["median_ape"] * 100.0 for row in by_band_all if row.get("rows")]
    mape_clean = [(clean_map.get(band, {}).get("mape") or 0.0) * 100.0 for band in bands]
    coverage = [row["coverage_p10_p90"] * 100.0 for row in by_band_all if row.get("rows")]

    x = np.arange(len(bands))
    width = 0.26
    fig, (ax_err, ax_cov) = plt.subplots(1, 2, figsize=(11.5, 4.6))

    ax_err.bar(x - width, mape_all, width=width, label="MAPE (all rows)", color="#e07a5f")
    ax_err.bar(x, mape_clean, width=width, label="MAPE (price-clean)", color="#2b6cb0")
    ax_err.bar(x + width, med_all, width=width, label="Median APE (all rows)", color="#4f8a5b")
    ax_err.set_xticks(x)
    ax_err.set_xticklabels(bands, rotation=20, ha="right")
    ax_err.set_ylabel("Percentage error (%)")
    ax_err.set_title("Valuation error by asking-price band")
    ax_err.legend(loc="upper right", fontsize=8.5)
    ax_err.grid(axis="y", linestyle="--", alpha=0.35)

    ax_cov.bar(x, coverage, width=0.55, color="#3b6ea5", label="Empirical coverage")
    ax_cov.axhline(80.0, color="#c92a2a", linestyle="--", linewidth=1.2,
                   label="Nominal target (80%)")
    ax_cov.set_xticks(x)
    ax_cov.set_xticklabels(bands, rotation=20, ha="right")
    ax_cov.set_ylim(0, 100)
    ax_cov.set_ylabel("Inside P10-P90 interval (%)")
    ax_cov.set_title("P10-P90 interval coverage by price band")
    ax_cov.legend(loc="lower right", fontsize=8.5)
    ax_cov.grid(axis="y", linestyle="--", alpha=0.35)

    _save(fig, path)


def plot_feature_importance_v2(importance: pd.DataFrame, path: Path, top_n: int = 15) -> None:
    """Horizontal bar chart with error bars for top-N permutation importances."""
    plt = _plt()
    top = importance.head(top_n).iloc[::-1]
    fig, axis = plt.subplots(figsize=(8.5, max(4.8, 0.38 * len(top))))
    axis.barh(top["feature"], top["importance"], xerr=top["std"],
              color="#3b6ea5", ecolor="#333333", capsize=3)
    axis.set_xlabel("Permutation importance (RMSE increase in log-price space)")
    axis.set_title(f"Top {len(top)} features by permutation importance (30-feature v2 model)")
    axis.grid(axis="x", linestyle="--", alpha=0.35)
    _save(fig, path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate model evaluation figures and v2 feature importance")
    parser.add_argument("--bundle", default=str(DEFAULT_BUNDLE))
    parser.add_argument("--val-features", default=str(DEFAULT_VAL_FEATURES))
    parser.add_argument("--flags", default=str(DEFAULT_FLAGS))
    parser.add_argument("--benchmark-json", default=str(DEFAULT_BENCHMARK))
    parser.add_argument("--readiness-json", default=str(DEFAULT_READINESS))
    parser.add_argument("--importance-out", default=str(DEFAULT_IMPORTANCE_OUT))
    parser.add_argument("--figures", default=str(DEFAULT_FIGURES))
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--sample-rows", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    bundle = Path(args.bundle)
    figures_dir = Path(args.figures)
    if not figures_dir.is_absolute():
        figures_dir = REPO / figures_dir

    metadata = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    model = joblib.load(bundle / "model_point.joblib")

    val_frame = pd.read_csv(args.val_features, low_memory=False)
    val_frame["listing_id"] = val_frame["listing_id"].astype(str)
    x_val = prepare_matrix(val_frame, bundle)
    y_val = pd.to_numeric(val_frame["price_vnd"], errors="coerce").to_numpy(dtype=float)
    y_val_log = np.log(y_val)
    pred_vnd = np.exp(model.predict(x_val))

    flags = pd.read_csv(args.flags, low_memory=False, usecols=["listing_id", "deposit_suspected"])
    flags["listing_id"] = flags["listing_id"].astype(str)
    merged_flags = val_frame[["listing_id"]].merge(flags, on="listing_id", how="left")
    deposit_mask = merged_flags["deposit_suspected"].fillna(False).to_numpy(dtype=bool)

    importance = permutation_importance_v2(
        model, x_val, y_val_log, repeats=args.repeats,
        sample_rows=args.sample_rows, seed=args.seed,
    )
    importance_out = Path(args.importance_out)
    importance_out.parent.mkdir(parents=True, exist_ok=True)
    importance.to_csv(importance_out, index=False, lineterminator="\n")

    bench_rows = benchmark_rows(Path(args.benchmark_json), metadata)
    readiness = json.loads(Path(args.readiness_json).read_text(encoding="utf-8"))

    fig6 = figures_dir / "fig6_benchmark_models.png"
    fig7 = figures_dir / "fig7_predicted_vs_asking.png"
    fig8 = figures_dir / "fig8_error_and_coverage_by_band.png"
    fig9 = figures_dir / "fig9_feature_importance_v2.png"

    plot_benchmark(bench_rows, fig6)
    plot_predicted_vs_asking(y_val, pred_vnd, deposit_mask, fig7)
    plot_error_and_coverage_by_band(readiness["by_price_band"], readiness["by_price_band_clean"], fig8)
    plot_feature_importance_v2(importance, fig9)

    print(f"  importance -> {importance_out} ({len(importance)} features)")
    for path in (fig6, fig7, fig8, fig9):
        print(f"  figure     -> {path} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
