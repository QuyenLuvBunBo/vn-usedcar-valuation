"""Unit tests for `app/ui_helpers.py` — synthetic bundle only, no Streamlit or `data/master/` needed.

Run: python -m unittest tests.test_ui_helpers -v
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from app import ui_helpers
from src.models.predict import Predictor
from tests.test_predict import RECORD, make_bundle


class UiHelpersTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bundle = make_bundle(Path(self.tmp.name))
        self.predictor = Predictor.load(self.bundle)

    def tearDown(self):
        self.tmp.cleanup()

    def test_load_catalog_sorts_by_popularity_and_never_reads_csv(self):
        with mock.patch("pandas.read_csv", side_effect=AssertionError("must not read CSV")):
            catalog = ui_helpers.load_catalog(self.bundle)
        self.assertEqual(catalog["brands"], ["Toyota"])
        self.assertEqual(catalog["models_by_brand"]["Toyota"], [("Camry", 500)])
        self.assertEqual(catalog["provinces"], ["Hà Nội"])
        self.assertEqual(catalog["year_min"], 1980)
        self.assertEqual(catalog["capture_year"], 2026)

        noisy_catalog = {"brands": ["Toyota", "Mazda", "Unknown", "All", "Hãng khác"]}
        self.assertEqual(ui_helpers.budget_brand_options(noisy_catalog), ["Toyota", "Mazda"])

    def test_format_vnd_and_short_vnd(self):
        self.assertEqual(ui_helpers.format_vnd(696_574_334), "696,574,334 VND")
        self.assertEqual(ui_helpers.format_vnd(None), "N/A")
        self.assertEqual(ui_helpers.format_short_vnd(696_574_334), "696.6M VND")
        self.assertEqual(ui_helpers.format_short_vnd(1_222_686_291), "1.22B VND")
        self.assertEqual(ui_helpers.format_short_vnd(None), "N/A")

    def test_build_record_strips_auto_impute_and_keeps_placeholder_odometer(self):
        rec = ui_helpers.build_record(
            " Kia ",
            " Seltos ",
            2021,
            sub_model_trim="",
            mileage_km=50,
            transmission=ui_helpers.AUTO_IMPUTE_LABEL,
            fuel_type="Gasoline",
            engine_capacity=0,
            seats=None,
            location_province=ui_helpers.AUTO_IMPUTE_LABEL,
            price_vnd=120_000_000,
        )
        self.assertEqual(rec["brand"], "Kia")
        self.assertEqual(rec["model"], "Seltos")
        self.assertEqual(rec["mileage_km"], 50.0)
        self.assertEqual(rec["fuel_type"], "Gasoline")
        self.assertEqual(rec["price_vnd"], 120_000_000.0)
        self.assertNotIn("transmission", rec)
        self.assertNotIn("location_province", rec)
        self.assertNotIn("engine_capacity", rec)
        self.assertNotIn("seats", rec)

    def test_all_presets_run_cleanly_through_predictor(self):
        self.assertEqual(len(ui_helpers.PRESETS), 4)
        for preset in ui_helpers.PRESETS:
            out = self.predictor.predict_one(preset["record"])
            self.assertGreater(out["price_vnd"], 0)
            self.assertIn("warnings", out)

    def test_what_if_curves_return_valid_bands(self):
        years = ui_helpers.what_if_year_curve(self.predictor, RECORD, span=2)
        self.assertEqual(list(years.columns), ["manufacture_year", "price_vnd", "p10_vnd", "p90_vnd"])
        self.assertIn(2020, years["manufacture_year"].tolist())
        self.assertTrue((years["p10_vnd"] <= years["p90_vnd"]).all())

        kms = ui_helpers.what_if_mileage_curve(self.predictor, RECORD)
        self.assertEqual(list(kms.columns), ["mileage_km", "price_vnd", "p10_vnd", "p90_vnd"])
        self.assertIn(45_000, kms["mileage_km"].tolist())
        self.assertTrue((kms["p10_vnd"] <= kms["p90_vnd"]).all())

    def test_sample_batch_csv_scores_and_summarizes(self):
        csv_text = ui_helpers.sample_batch_csv()
        frame = pd.read_csv(io.StringIO(csv_text))
        self.assertEqual(len(frame), 6)
        scored = self.predictor.predict_frame(frame)
        summary = ui_helpers.batch_summary(scored)
        self.assertEqual(summary["total"], 6)
        self.assertEqual(summary["invalid"], 0)
        self.assertEqual(
            summary["fair"] + summary["bargain"] + summary["overpriced"]
            + summary["suspicious"] + summary["unassessed"],
            6,
        )

    def test_market_tables_build_without_reading_master_csvs(self):
        # Add retention/index entries into the synthetic feature_stats.json
        fstats_path = self.bundle / "feature_stats.json"
        fstats = json.loads(fstats_path.read_text(encoding="utf-8"))
        fstats["brand_retention_rate"] = {"Toyota": 0.95, "Mazda": 0.85}
        fstats["province_price_index"] = {"Hà Nội": 1.17, "TP. Hồ Chí Minh": 1.10}
        fstats_path.write_text(json.dumps(fstats), encoding="utf-8")

        with mock.patch("pandas.read_csv", side_effect=AssertionError("must not read CSV")):
            tables = ui_helpers.market_tables(self.bundle)
        self.assertEqual(len(tables["top_nameplates"]), 1)
        self.assertEqual(tables["top_nameplates"].loc[0, "nameplate"], "Toyota Camry")
        self.assertEqual(tables["brand_retention"].loc[0, "brand"], "Toyota")
        self.assertEqual(tables["province_index"].loc[0, "province"], "Hà Nội")

    def test_find_logo_path_and_data_uri(self):
        with tempfile.TemporaryDirectory() as folder:
            assets = Path(folder)
            self.assertIsNone(ui_helpers.find_logo_path(assets))
            self.assertIsNone(ui_helpers.logo_data_uri(None))

            (assets / "README.md").write_text("docs", encoding="utf-8")
            (assets / "aaa_other.svg").write_text("<svg></svg>", encoding="utf-8")
            self.assertEqual(ui_helpers.find_logo_path(assets).name, "aaa_other.svg")

            preferred = assets / "hust_logo.png"
            preferred.write_bytes(b"\x89PNG\r\n\x1a\n")
            found = ui_helpers.find_logo_path(assets)
            self.assertEqual(found, preferred)
            uri = ui_helpers.logo_data_uri(found)
            self.assertIsNotNone(uri)
            self.assertTrue(uri.startswith("data:image/png;base64,"))

    def test_find_logo_variants_and_assessment_meta(self):
        with tempfile.TemporaryDirectory() as folder:
            assets = Path(folder)
            (assets / "Bộ toolkit logo ĐHBK Hà Nội-01.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            (assets / "Bộ toolkit logo ĐHBK Hà Nội-06.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            self.assertEqual(ui_helpers.find_logo_path(assets, "emblem").name, "Bộ toolkit logo ĐHBK Hà Nội-01.png")
            self.assertEqual(ui_helpers.find_logo_path(assets, "horizontal").name, "Bộ toolkit logo ĐHBK Hà Nội-06.png")

        for label, meta in ui_helpers.ASSESSMENT_META.items():
            self.assertTrue({"title", "glyph", "fg", "bg", "border", "guidance"} <= set(meta), label)

    def test_presets_editorial_metadata_and_find_asset_image(self):
        required_keys = {"id", "label", "caption", "title", "subtitle", "year", "badge", "badge_tone", "image", "record"}
        for preset in ui_helpers.PRESETS:
            self.assertTrue(required_keys <= set(preset), preset.get("id"))
        with tempfile.TemporaryDirectory() as folder:
            assets = Path(folder)
            (assets / "vehicles").mkdir()
            img = assets / "vehicles" / "preset_cx5.jpg"
            img.write_bytes(b"\xff\xd8\xff\xe0")
            self.assertEqual(ui_helpers.find_asset_image(assets, "vehicles/preset_cx5.jpg"), img)
            self.assertIsNone(ui_helpers.find_asset_image(assets, "vehicles/missing.jpg"))
            self.assertIsNone(ui_helpers.find_asset_image(assets, ""))

    def test_score_brand_lineup_parity_and_no_csv_reads(self):
        catalog = ui_helpers.load_catalog(self.bundle)
        with mock.patch("pandas.read_csv", side_effect=AssertionError("must not read CSV")):
            lineup = ui_helpers.score_brand_lineup(
                self.predictor, catalog, "Toyota", 2019, 2021, model=ui_helpers.ALL_MODELS_OPTION
            )
        self.assertEqual(list(lineup.columns), list(ui_helpers.LINEUP_COLUMNS))
        self.assertEqual(lineup["manufacture_year"].tolist(), [2019, 2020, 2021])
        for _, row in lineup.iterrows():
            one = self.predictor.predict_one({
                "brand": row["brand"],
                "model": row["model"],
                "manufacture_year": int(row["manufacture_year"]),
            })
            self.assertEqual(int(row["price_vnd"]), int(one["price_vnd"]))
            self.assertEqual(int(row["p10_vnd"]), int(one["p10_vnd"]))
            self.assertEqual(int(row["p90_vnd"]), int(one["p90_vnd"]))

    def test_rank_budget_candidates_modes_filters_and_sorts(self):
        lineup = pd.DataFrame([
            {
                "brand": "Mazda", "model": "CX-5", "nameplate": "Mazda CX-5",
                "manufacture_year": 2022, "price_vnd": 700_000_000,
                "p10_vnd": 620_000_000, "p50_vnd": 695_000_000, "p90_vnd": 790_000_000,
                "body_type": "SUV", "transmission": "Automatic", "fuel_type": "Gasoline",
                "seats": 5, "engine_capacity": 2.0, "mileage_km": 32_000,
                "train_rows": 1025, "retention_rate": 0.85,
            },
            {
                "brand": "Mazda", "model": "3", "nameplate": "Mazda 3",
                "manufacture_year": 2021, "price_vnd": 540_000_000,
                "p10_vnd": 470_000_000, "p50_vnd": 538_000_000, "p90_vnd": 610_000_000,
                "body_type": "Sedan", "transmission": "Automatic", "fuel_type": "Gasoline",
                "seats": 5, "engine_capacity": 1.5, "mileage_km": 42_000,
                "train_rows": 1132, "retention_rate": 0.85,
            },
            {
                "brand": "Mazda", "model": "CX-8", "nameplate": "Mazda CX-8",
                "manufacture_year": 2023, "price_vnd": 940_000_000,
                "p10_vnd": 840_000_000, "p50_vnd": 935_000_000, "p90_vnd": 1_050_000_000,
                "body_type": "SUV", "transmission": "Automatic", "fuel_type": "Gasoline",
                "seats": 7, "engine_capacity": 2.5, "mileage_km": 18_000,
                "train_rows": 310, "retention_rate": 0.85,
            },
        ])

        res_all = ui_helpers.rank_budget_candidates(
            lineup, 500_000_000, 750_000_000, model=ui_helpers.ALL_MODELS_OPTION
        )
        self.assertEqual(res_all["mode"], "matched")
        self.assertEqual(res_all["in_budget_count"], 2)
        self.assertEqual(len(res_all["highlights"]), 2)

        res_suv = ui_helpers.rank_budget_candidates(
            lineup, 500_000_000, 750_000_000, body_type="SUV"
        )
        self.assertEqual(res_suv["ranked"]["model"].tolist(), ["CX-5"])

        res_empty = ui_helpers.rank_budget_candidates(
            lineup, 500_000_000, 750_000_000, fuel_type="Electric"
        )
        self.assertEqual(res_empty["mode"], "empty_filters")
        self.assertTrue(res_empty["ranked"].empty)

        res_fallback = ui_helpers.rank_budget_candidates(
            lineup, 10_000_000, 20_000_000
        )
        self.assertEqual(res_fallback["mode"], "closest_fallback")
        self.assertEqual(res_fallback["ranked"].iloc[0]["model"], "3")

        for sort_opt in ui_helpers.BUDGET_SORT_OPTIONS:
            res_sort = ui_helpers.rank_budget_candidates(lineup, 400_000_000, 1_100_000_000, sort_by=sort_opt)
            self.assertEqual(len(res_sort["ranked"]), 3)

    def test_score_brand_year_snapshot_parity_and_asking_assessment(self):
        catalog = ui_helpers.load_catalog(self.bundle)
        with mock.patch("pandas.read_csv", side_effect=AssertionError("must not read CSV")):
            snap = ui_helpers.score_brand_year_snapshot(
                self.predictor,
                catalog,
                "Toyota",
                2020,
                mileage_km=45_000,
                location_province="Hà Nội",
                price_vnd=600_000_000,
            )
        self.assertEqual(len(snap), 1)
        row = snap.iloc[0]
        one = self.predictor.predict_one({
            "brand": "Toyota",
            "model": "Camry",
            "manufacture_year": 2020,
            "mileage_km": 45_000,
            "location_province": "Hà Nội",
            "price_vnd": 600_000_000,
        })
        self.assertEqual(int(row["price_vnd"]), int(one["price_vnd"]))
        self.assertEqual(int(row["p10_vnd"]), int(one["p10_vnd"]))
        self.assertEqual(int(row["p90_vnd"]), int(one["p90_vnd"]))
        self.assertEqual(row["assessment"], one["assessment"]["label"])

        # Filtering by a non-matching body type returns an empty frame cleanly
        empty_snap = ui_helpers.score_brand_year_snapshot(
            self.predictor, catalog, "Toyota", 2020, body_type="Pickup"
        )
        self.assertTrue(empty_snap.empty)


if __name__ == "__main__":
    unittest.main()
