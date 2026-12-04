"""Unit tests for Week 5 fixes and tools (impute snapshot parity and model figures).

Synthetic inputs only — CI runs this without `data/master/` or `models/v2/`.

Run: python -m unittest tests.test_week5 -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor

from tools import export_v2_model, model_figures


class FitImputeStatsTests(unittest.TestCase):

    def test_fit_impute_stats_parses_engine_from_trim_before_group_median(self):
        synthetic = [
            {"brand": "Honda", "model": "CR-V", "sub_model_trim": "1.5 L", "engine_capacity": "1.5",
             "manufacture_year": "2020", "mileage_km": "40000", "seats": "5",
             "body_type": "SUV", "transmission": "Automatic", "fuel_type": "Gasoline",
             "origin": "CKD", "seller_type": "Dealership/Salon", "scraped_at": "2026-10-30"},
            {"brand": "Honda", "model": "CR-V", "sub_model_trim": "2.0", "engine_capacity": "2.0",
             "manufacture_year": "2020", "mileage_km": "50000", "seats": "5",
             "body_type": "SUV", "transmission": "Automatic", "fuel_type": "Gasoline",
             "origin": "CKD", "seller_type": "Dealership/Salon", "scraped_at": "2026-10-30"},
            {"brand": "Honda", "model": "CR-V", "sub_model_trim": "2.4 TGDI", "engine_capacity": "",
             "manufacture_year": "2019", "mileage_km": "60000", "seats": "5",
             "body_type": "SUV", "transmission": "Automatic", "fuel_type": "Gasoline",
             "origin": "CKD", "seller_type": "Dealership/Salon", "scraped_at": "2026-10-30"},
            {"brand": "Honda", "model": "CR-V", "sub_model_trim": "2.4 TGDI", "engine_capacity": "",
             "manufacture_year": "2019", "mileage_km": "62000", "seats": "5",
             "body_type": "SUV", "transmission": "Automatic", "fuel_type": "Gasoline",
             "origin": "CKD", "seller_type": "Dealership/Salon", "scraped_at": "2026-10-30"},
            {"brand": "Honda", "model": "CR-V", "sub_model_trim": "2.4 TGDI", "engine_capacity": "",
             "manufacture_year": "2019", "mileage_km": "65000", "seats": "5",
             "body_type": "SUV", "transmission": "Automatic", "fuel_type": "Gasoline",
             "origin": "CKD", "seller_type": "Dealership/Salon", "scraped_at": "2026-10-30"},
        ]
        with mock.patch.object(export_v2_model, "train_rows", return_value=synthetic):
            stats = export_v2_model.fit_impute_stats()
        # With fill_engine_from_trim applied first, [1.5, 2.0, 2.4, 2.4, 2.4] has median 2.4 (not 1.75).
        self.assertEqual(stats["engine_by_model"]["groups"]["honda|cr-v"], 2.4)


class ModelFiguresTests(unittest.TestCase):

    def test_permutation_importance_and_all_plots_write_valid_pngs(self):
        x = pd.DataFrame({
            "manufacture_year": [2018, 2019, 2020, 2021, 2022, 2023],
            "mileage_km": [70000.0, 60000.0, 50000.0, 40000.0, 30000.0, 20000.0],
            "trim_rank": pd.Categorical(["base", "mid", "top", "top", "mid", "base"]),
        })
        y_log = np.log([350e6, 420e6, 510e6, 590e6, 650e6, 720e6])
        model = DummyRegressor(strategy="mean").fit(x[["manufacture_year", "mileage_km"]], y_log)

        importance = model_figures.permutation_importance_v2(
            model, x, y_log, repeats=2, sample_rows=6, seed=42
        )
        self.assertEqual(list(importance.columns), ["feature", "importance", "std"])
        self.assertEqual(len(importance), 3)

        bench_rows = [
            {"model": "lightgbm+tuned", "mape": 0.114, "clean_mape": 0.103, "r2_log": 0.9471},
            {"model": "ridge", "mape": 0.180, "clean_mape": 0.164, "r2_log": 0.8970},
            {"model": "LightGBM v2 (adopted)", "mape": 0.1125, "clean_mape": 0.0991, "r2_log": 0.9470},
        ]
        by_band = [
            {"slice": "under 300M", "rows": 10, "mape": 0.219, "median_ape": 0.091, "coverage_p10_p90": 0.774},
            {"slice": "300-500M", "rows": 20, "mape": 0.078, "median_ape": 0.053, "coverage_p10_p90": 0.835},
        ]
        by_band_clean = [
            {"slice": "under 300M", "rows": 8, "mape": 0.160, "median_ape": 0.085, "coverage_p10_p90": 0.785},
            {"slice": "300-500M", "rows": 19, "mape": 0.077, "median_ape": 0.052, "coverage_p10_p90": 0.837},
        ]

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            paths = [
                out / "fig6.png",
                out / "fig7.png",
                out / "fig8.png",
                out / "fig9.png",
            ]
            model_figures.plot_benchmark(bench_rows, paths[0])
            model_figures.plot_predicted_vs_asking(
                np.exp(y_log), np.exp(y_log) * 1.05,
                np.array([True, False, False, False, False, False]), paths[1],
            )
            model_figures.plot_error_and_coverage_by_band(by_band, by_band_clean, paths[2])
            model_figures.plot_feature_importance_v2(importance, paths[3], top_n=3)
            for path in paths:
                self.assertTrue(path.exists())
                self.assertGreater(path.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
