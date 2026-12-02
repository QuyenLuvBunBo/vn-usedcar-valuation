"""Leakage boundaries, ID alignment, calibration and interval screening."""
import unittest
from unittest.mock import patch
import json
import tempfile
from pathlib import Path

import joblib

import numpy as np
import pandas as pd

from src.models.anomaly import (NUMERIC, CATEGORICAL, FORBIDDEN, align_predictions, calibrate,
                                check_disjoint, feature_frame, fit_detector, freeze_guard,
                                isolation_scores, make_labels, median_predictions, validate_frame)


def cohort(n=80, prefix='T'):
    rng = np.random.default_rng(8)
    frame = pd.DataFrame({
        'listing_id': [f'{prefix}{i}' for i in range(n)],
        'duplicate_group_id': [f'{prefix}G{i//2}' for i in range(n)],
        'manufacture_year': rng.integers(2000, 2026, n),
        'mileage_km': rng.uniform(0, 150000, n), 'engine_capacity': rng.uniform(1, 4, n),
        'seats': rng.choice([4, 5, 7], n), 'price_vnd': rng.uniform(1e8, 1e9, n),
    })
    for col in CATEGORICAL:
        frame[col] = rng.choice(['A', 'B', 'C'], n)
    return frame


class AnomalyTests(unittest.TestCase):
    def test_features_never_include_prices_ids_or_predictions(self):
        frame = cohort()
        for col in FORBIDDEN - set(frame):
            frame[col] = 'should never enter X'
        x = feature_frame(frame)
        self.assertEqual(list(x), [*NUMERIC, *CATEGORICAL])
        self.assertFalse(set(x) & FORBIDDEN)

    def test_train_target_changes_do_not_change_isolation_model(self):
        train, val = cohort(), cohort(10, 'V')
        p, model = fit_detector(train, trees=8)
        expected = isolation_scores(p, model, val)
        train['price_vnd'] *= 1000
        q, other = fit_detector(train, trees=8)
        np.testing.assert_array_equal(expected, isolation_scores(q, other, val))

    def test_preprocessor_learns_only_training_categories_and_handles_unseen(self):
        train, val = cohort(), cohort(10, 'V')
        p, model = fit_detector(train, trees=8)
        means = p.named_transformers_['numeric'].named_steps['scale'].mean_.copy()
        val['brand'] = 'UNSEEN'
        val['mileage_km'] = 1e9
        self.assertTrue(np.isfinite(isolation_scores(p, model, val)).all())
        self.assertNotIn('UNSEEN', p.named_transformers_['categorical'].categories_[0])
        np.testing.assert_array_equal(means, p.named_transformers_['numeric'].named_steps['scale'].mean_)

    def test_median_baseline_fallbacks_use_train_only(self):
        train = cohort(3)
        train['brand'] = ['A', 'A', 'B']
        train['model'] = ['M', 'M', 'N']
        train['manufacture_year'] = [2020, 2020, 2021]
        train['price_vnd'] = [100., 300., 800.]
        val = cohort(3, 'V')
        val['brand'] = ['A', 'A', 'UNSEEN']
        val['model'] = ['M', 'UNSEEN', 'UNSEEN']
        val['manufacture_year'] = [2020, 1900, 2025]
        np.testing.assert_array_equal(median_predictions(train, val).y_pred_vnd, [200, 200, 300])
        val['price_vnd'] = 999999
        np.testing.assert_array_equal(median_predictions(train, val).y_pred_vnd, [200, 200, 300])

    def test_predictions_join_by_id_instead_of_row_order(self):
        frame = cohort(10, 'V')
        preds = median_predictions(cohort(), frame)
        out = align_predictions(frame, preds.sample(frac=1, random_state=9))
        self.assertEqual(list(out.listing_id), list(frame.listing_id))
        bad = preds.copy()
        bad.loc[0, 'duplicate_group_id'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'duplicate_group_id mismatch'):
            align_predictions(frame, bad)
        with self.assertRaisesRegex(ValueError, 'exactly'):
            align_predictions(frame, preds.iloc[:-1])

    def test_duplicate_and_cross_partition_keys_rejected(self):
        frame = cohort()
        with self.assertRaisesRegex(ValueError, 'duplicate listing_id'):
            validate_frame(pd.concat([frame, frame.iloc[:1]]), 'bad')
        val = cohort(10, 'V')
        val.loc[0, 'duplicate_group_id'] = frame.duplicate_group_id.iloc[0]
        with self.assertRaisesRegex(ValueError, 'overlap'):
            check_disjoint(frame, val)

    def test_calibration_controls_joint_review_rate_and_ties_are_explicit(self):
        rng = np.random.default_rng(42)
        delta, scores = rng.normal(size=2000), rng.normal(size=2000)
        t = calibrate(delta, scores)
        actual = ((delta < t['delta_lower_threshold']) | (delta > t['delta_upper_threshold']) |
                  (scores > t['isolation_review_threshold'])).mean()
        self.assertTrue(.02 <= actual <= .05)
        self.assertEqual(actual, t['validation_review_rate'])
        with self.assertRaisesRegex(ValueError, 'ties'):
            calibrate(np.zeros(100), np.zeros(100))

    def test_delta_direction_intervals_boundaries_and_suspicious_intersection(self):
        preds = pd.DataFrame({'price_vnd': [90., 100, 110, 120], 'y_pred_vnd': [100.]*4,
                              'p10_vnd': [100.]*4, 'p90_vnd': [110.]*4})
        t = {'delta_abs_threshold': .05, 'isolation_review_threshold': .5,
             'isolation_top_1pct_threshold': .9}
        result = make_labels(preds, [.95, .99, .99, .8], t, 'val', 'official_draft')
        self.assertEqual(list(result.delta_label), ['Bargain', 'Fair', 'Overpriced', 'Overpriced'])
        self.assertEqual(list(result.interval_label), ['Bargain', 'Fair', 'Fair', 'Overpriced'])
        self.assertEqual(list(result.suspicious), [True, False, False, False])
        self.assertEqual(result.label.iloc[0], 'Suspicious')
        # High anomaly score alone cannot label a listing suspicious.
        self.assertEqual(result.label.iloc[1], 'Fair')

    def test_missing_quantiles_leave_interval_labels_unavailable(self):
        t = {'delta_abs_threshold': .2, 'isolation_review_threshold': .5,
             'isolation_top_1pct_threshold': .9}
        out = make_labels(pd.DataFrame({'price_vnd': [100.], 'y_pred_vnd': [150.]}), [1.], t, 'val', 'baseline')
        self.assertTrue(out.interval_label.isna().all())
        self.assertFalse(out.suspicious.any())
        self.assertEqual(out.label.iloc[0], 'Bargain')

    def test_frozen_test_uses_fixed_thresholds_instead_of_its_own_percentiles(self):
        t = calibrate(np.linspace(-1, 1, 1000), np.linspace(0, 1, 1000))
        preds = pd.DataFrame({'price_vnd': [100.]*5, 'y_pred_vnd': [100.]*5})
        out = make_labels(preds, [2.]*5, t, 'test', 'official_final')
        self.assertTrue(out.isolation_flag.all())  # no forced 2-5% rate on test

    def test_test_gate_before_any_input_read(self):
        from src.models.anomaly import main
        with patch('src.models.anomaly.datetime') as clock, patch('src.models.anomaly.load_cohort') as load:
            clock.now.return_value.date.return_value.isoformat.return_value = '2026-11-05'
            with self.assertRaisesRegex(ValueError, '2026-11-07'):
                main(['--phase', 'final-test', '--confirm-freeze'])
            load.assert_not_called()
        freeze_guard('draft', today='2026-11-05')
        freeze_guard('final-validation', True, today='2026-11-07')
        with self.assertRaises(ValueError):
            freeze_guard('final-test', False, today='2026-11-08')

    def test_invalid_predictions_or_quantiles_rejected(self):
        frame = cohort(10, 'V')
        p = median_predictions(cohort(), frame)
        p.loc[0, 'y_pred_vnd'] = -1
        with self.assertRaisesRegex(ValueError, 'positive'):
            align_predictions(frame, p)
        t = {'delta_abs_threshold': .2, 'isolation_review_threshold': .5,
             'isolation_top_1pct_threshold': .9}
        with self.assertRaisesRegex(ValueError, 'inverted'):
            make_labels(pd.DataFrame({'price_vnd': [100.], 'y_pred_vnd': [150.], 'p10_vnd': [200.], 'p90_vnd': [100.]}), [.5], t, 'val', 'draft')

    def test_final_application_never_fits_or_recalibrates(self):
        from src.models.anomaly import main, sha256
        train, val, test = cohort(), cohort(10, 'V'), cohort(10, 'E')
        p, detector = fit_detector(train, trees=4)
        bundle = {'preprocessor': p, 'detector': detector,
                  'validation_keys': {k: list(val[k].astype(str)) for k in ('listing_id', 'duplicate_group_id')}}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            train_path, artifact, thresholds = root/'train.csv', root/'model.joblib', root/'thresholds.json'
            train_path.write_text('synthetic train input', encoding='utf-8')
            joblib.dump(bundle, artifact)
            metadata = {'phase': 'final-validation', 'prediction_model_id': 'frozen-model',
                        'artifact_sha256': sha256(artifact), 'inputs': {'train_sha256': sha256(train_path)},
                        'thresholds': {'delta_abs_threshold': .3, 'isolation_review_threshold': .6,
                                       'isolation_top_1pct_threshold': .7}}
            thresholds.write_text(json.dumps(metadata), encoding='utf-8')
            before = thresholds.read_bytes()
            predictions = root/'predictions.csv'
            median_predictions(train, test).to_csv(predictions, index=False)
            args = ['--phase', 'final-test', '--confirm-freeze', '--train', str(train_path),
                    '--artifact', str(artifact), '--thresholds', str(thresholds), '--predictions', str(predictions),
                    '--prediction-model-id', 'frozen-model', '--out-dir', str(root/'output')]
            with patch('src.models.anomaly.freeze_guard'), patch('src.models.anomaly.load_cohort', side_effect=[train, test]), \
                    patch('src.models.anomaly.fit_detector', side_effect=AssertionError('must not fit')), \
                    patch('src.models.anomaly.calibrate', side_effect=AssertionError('must not tune')):
                self.assertEqual(main(args), 0)
            self.assertEqual(thresholds.read_bytes(), before)
            with patch('src.models.anomaly.freeze_guard'):
                with self.assertRaisesRegex(ValueError, 'overwrite'):
                    main(args)


if __name__ == '__main__':
    unittest.main()
