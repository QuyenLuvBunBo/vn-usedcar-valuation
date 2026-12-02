"""Train-only Isolation Forest; validation-calibrated listing review labels.

Drafts use official validation predictions if supplied, otherwise a train-only
group-median stand-in. No valuation estimator is trained or retrained here.
Test application is a separate, date-gated command using frozen artifacts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
NUMERIC = ('manufacture_year', 'mileage_km', 'engine_capacity', 'seats')
CATEGORICAL = ('brand', 'model', 'model_group', 'transmission', 'fuel_type',
               'origin', 'body_type', 'seller_type', 'source_platform', 'location_province')
KEYS = ('listing_id', 'duplicate_group_id')
FORBIDDEN = {'price_vnd', 'raw_price_text', 'price_status', 'listing_date', 'scraped_at',
             'source_url', 'listing_id', 'duplicate_group_id', 'quality_flags',
             'y_pred_vnd', 'y_pred_log', 'p10_vnd', 'p90_vnd', 'residual', 'abs_pct_error'}
FREEZE_DATE = '2026-11-07'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_frame(frame, name):
    required = {*KEYS, *NUMERIC, *CATEGORICAL, 'price_vnd'}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f'{name}: missing columns {sorted(missing)}')
    if not len(frame) or not frame.columns.is_unique:
        raise ValueError(f'{name}: empty data or duplicate columns')
    for key in KEYS:
        if frame[key].isna().any() or frame[key].astype(str).str.strip().eq('').any():
            raise ValueError(f'{name}: missing {key}')
    if frame.listing_id.duplicated().any():
        raise ValueError(f'{name}: duplicate listing_id')
    price = pd.to_numeric(frame.price_vnd, errors='coerce').to_numpy(float)
    if not np.isfinite(price).all() or (price <= 0).any():
        raise ValueError(f'{name}: price_vnd must be finite and positive')
    return frame


def check_disjoint(train, other):
    for key in KEYS:
        if set(train[key].astype(str)) & set(other[key].astype(str)):
            raise ValueError(f'Train/evaluation overlap in {key}')


def feature_frame(frame):
    """Whitelist only; no prices, identifiers or target encodings enter X."""
    features = frame.loc[:, [*NUMERIC, *CATEGORICAL]].copy()
    assert not (set(features.columns) & FORBIDDEN)
    for col in NUMERIC:
        features[col] = pd.to_numeric(features[col], errors='raise')
        if np.isinf(features[col].to_numpy(float)).any():
            raise ValueError(f'Infinite feature: {col}')
    for col in CATEGORICAL:
        features[col] = features[col].fillna('__MISSING__').astype(str)
    return features


def fit_detector(train, seed=42, trees=300):
    x = feature_frame(train)
    if x[list(NUMERIC)].isna().all().any():
        raise ValueError('Cannot learn a median for an entirely missing train feature')
    # This fallback is unsupervised: the shared valuation preprocessor includes
    # target encoding, so rebuilding it is deliberately avoided here.
    preprocessor = ColumnTransformer([
        ('numeric', Pipeline([('median', SimpleImputer(strategy='median')),
                              ('scale', StandardScaler())]), list(NUMERIC)),
        ('categorical', OneHotEncoder(handle_unknown='ignore', sparse_output=True), list(CATEGORICAL)),
    ], remainder='drop', sparse_threshold=1.0)
    matrix = preprocessor.fit_transform(x)
    detector = IsolationForest(n_estimators=trees, max_samples=min(256, len(train)),
                               contamination='auto', random_state=seed, n_jobs=2)
    detector.fit(matrix)
    return preprocessor, detector


def isolation_scores(preprocessor, detector, frame):
    # sklearn score_samples is lower for outliers. Negate it once: HIGH = unusual.
    return -detector.score_samples(preprocessor.transform(feature_frame(frame)))


def compare_detectors(train, val, preprocessor, seed=42, max_train_groups=1500):
    """Secondary, sampled sensitivity study; no accuracy claim without labels.

    All three detectors see the same train-only group sample and the same
    train-fitted unsupervised representation. Validation only sets cutoffs.
    """
    from sklearn.neighbors import LocalOutlierFactor
    from sklearn.svm import OneClassSVM
    groups = train.duplicate_group_id.astype(str)
    unique = np.sort(groups.unique())
    selected = np.random.default_rng(seed).choice(unique, min(max_train_groups, len(unique)), replace=False)
    subset = train.loc[groups.isin(selected)]
    x = preprocessor.transform(feature_frame(subset))
    v = preprocessor.transform(feature_frame(val))
    detectors = {
        'IsolationForest': IsolationForest(n_estimators=100, max_samples=min(256, len(subset)), random_state=seed, n_jobs=2),
        'LOF': LocalOutlierFactor(n_neighbors=min(20, len(subset)-1), novelty=True, n_jobs=2),
        'OneClassSVM': OneClassSVM(kernel='rbf', gamma='scale', nu=.03),
    }
    results, flags = {}, {}
    for name, detector in detectors.items():
        started = time.monotonic()
        detector.fit(x)
        fitted = time.monotonic()
        score = -detector.score_samples(v)
        scored = time.monotonic()
        threshold = float(np.quantile(score, .97, method='higher'))
        flags[name] = score > threshold
        results[name] = {'fit_seconds': fitted-started, 'score_seconds': scored-fitted,
                         'validation_threshold': threshold, 'validation_review_rate': float(flags[name].mean())}
    reference = flags['IsolationForest']
    for name in results:
        union = int((reference | flags[name]).sum())
        results[name]['flagged_jaccard_vs_sampled_iforest'] = float((reference & flags[name]).sum()/union) if union else None
    return {'purpose': 'sampled sensitivity/runtime comparison, not supervised accuracy or model selection',
            'train_groups': len(selected), 'train_rows': len(subset), 'validation_rows': len(val),
            'sample_seed': seed, 'preprocessing_fit': 'entire train only',
            'detector_fit': 'same sampled training groups for all three detectors',
            'score_direction': 'higher = more unusual (-score_samples)', 'test_read_or_evaluated': False,
            'primary_full_train_iforest_replaced': False, 'results': results}


def median_predictions(train, frame):
    """Same brand/model/year median, then brand median, then global TRAIN median."""
    keys = ['brand', 'model', 'manufacture_year']
    grouped = train.groupby(keys, dropna=False, observed=True).price_vnd.median()
    brands = train.groupby('brand', observed=True).price_vnd.median()
    global_median = float(train.price_vnd.median())
    index = pd.MultiIndex.from_frame(frame[keys])
    predicted = grouped.reindex(index).to_numpy(float)
    fallback = frame.brand.map(brands).fillna(global_median).to_numpy(float)
    predicted = np.where(np.isfinite(predicted), predicted, fallback)
    out = frame.loc[:, [*KEYS, 'brand', 'model', 'manufacture_year', 'mileage_km',
                         'location_province', 'source_platform', 'price_vnd']].copy()
    out['y_pred_vnd'] = predicted
    out['y_pred_log'] = np.log1p(predicted)
    out['p10_vnd'], out['p90_vnd'] = np.nan, np.nan
    out['residual'] = out.price_vnd - predicted
    out['abs_pct_error'] = np.abs(predicted - out.price_vnd) / out.price_vnd
    return out


def align_predictions(frame, predictions):
    needed = {*KEYS, 'price_vnd', 'y_pred_log', 'y_pred_vnd'}
    if needed - set(predictions.columns):
        raise ValueError('Predictions lack required IDs, price_vnd or prediction columns')
    if predictions.listing_id.isna().any() or predictions.listing_id.duplicated().any():
        raise ValueError('Prediction listing_id must be present and unique')
    if set(predictions.listing_id) != set(frame.listing_id):
        raise ValueError('Prediction IDs must cover exactly the evaluation cohort')
    aligned = predictions.set_index('listing_id').loc[frame.listing_id].reset_index()
    if not np.array_equal(aligned.duplicate_group_id.astype(str), frame.duplicate_group_id.astype(str).to_numpy()):
        raise ValueError('Prediction duplicate_group_id mismatch')
    prices = pd.to_numeric(aligned.price_vnd, errors='raise').to_numpy(float)
    # CSV float round-trips can differ below one cent of VND. Use an absolute
    # tolerance only; relative tolerance would hide large monetary mismatches.
    if not np.allclose(prices, frame.price_vnd.to_numpy(float), atol=.005, rtol=0):
        raise ValueError('Prediction prices differ from the frozen cohort')
    predicted = pd.to_numeric(aligned.y_pred_vnd, errors='raise').to_numpy(float)
    logged = pd.to_numeric(aligned.y_pred_log, errors='raise').to_numpy(float)
    if not np.isfinite(predicted).all() or (predicted <= 0).any() or not np.isfinite(logged).all():
        raise ValueError('Predictions must be finite and positive in VND')
    if not np.allclose(logged, np.log1p(predicted), atol=1e-5, rtol=0):
        raise ValueError('y_pred_log must use log1p(y_pred_vnd)')
    return aligned


def deltas(predictions):
    return (predictions.y_pred_vnd.to_numpy(float) - predictions.price_vnd.to_numpy(float)) / predictions.price_vnd.to_numpy(float)


def calibrate(delta, scores, target_rate=.03):
    """Choose fixed numeric thresholds ONLY on validation; no per-test ranks."""
    delta, scores = np.asarray(delta, float), np.asarray(scores, float)
    if len(delta) != len(scores) or not len(delta) or not np.isfinite(delta).all() or not np.isfinite(scores).all():
        raise ValueError('Finite, aligned validation deltas and scores required')
    if not .02 <= target_rate <= .05:
        raise ValueError('Review target must be between 2% and 5%')
    candidates = []
    for q in np.linspace(.95, .999, 491):
        lower = float(np.quantile(delta, (1-q)/2, method='higher'))
        upper = float(np.quantile(delta, 1-(1-q)/2, method='higher'))
        it = float(np.quantile(scores, q, method='higher'))
        rate = float(((delta < lower) | (delta > upper) | (scores > it)).mean())
        if .02 <= rate <= .05:
            candidates.append((abs(rate - target_rate), q, lower, upper, it, rate))
    if not candidates:
        raise ValueError('Score ties prevent a 2-5% review rate; no arbitrary tie-breaking applied')
    _, q, lower, upper, it, rate = min(candidates)
    return {'delta_lower_threshold': lower, 'delta_upper_threshold': upper, 'isolation_review_threshold': it,
            'isolation_top_1pct_threshold': float(np.quantile(scores, .99, method='higher')),
            'calibration_quantile': float(q), 'validation_review_rate': rate,
            'target_review_rate': target_rate, 'comparison': 'strictly_greater',
            'score_direction': 'higher_is_more_anomalous: -IsolationForest.score_samples',
            'review_rule': 'delta < lower OR delta > upper OR isolation_score > isolation_review_threshold',
            'delta_tail_rule': 'equal nominal tail probabilities; asymmetric numeric bounds because delta is bounded below by -1',
            'top_1pct_rule': 'score > validation 99th-percentile (higher); ties excluded; test never reranked'}


def make_labels(predictions, scores, thresholds, partition, stage):
    out = predictions.copy().reset_index(drop=True)
    out['delta'] = deltas(out)
    out['isolation_score'] = np.asarray(scores)
    lower = thresholds.get('delta_lower_threshold', -thresholds.get('delta_abs_threshold', 0))
    upper = thresholds.get('delta_upper_threshold', thresholds.get('delta_abs_threshold', 0))
    out['delta_flag'] = (out.delta < lower) | (out.delta > upper)
    out['isolation_flag'] = out.isolation_score > thresholds['isolation_review_threshold']
    out['review_required'] = out.delta_flag | out.isolation_flag
    out['delta_label'] = np.select(
        [out.delta > upper, out.delta < lower],
        ['Bargain', 'Overpriced'], default='Fair')
    out['isolation_top_1pct'] = out.isolation_score > thresholds['isolation_top_1pct_threshold']
    for col in ('p10_vnd', 'p90_vnd'):
        if col not in out:
            out[col] = np.nan
        out[col] = pd.to_numeric(out[col], errors='raise')
    low, high = out.p10_vnd, out.p90_vnd
    valid = low.notna() & high.notna()
    if (low.notna() ^ high.notna()).any() or ((low > high) & valid).any():
        raise ValueError('Incomplete or inverted P10/P90 intervals')
    if valid.any() and (not np.isfinite(low[valid]).all() or not np.isfinite(high[valid]).all() or (low[valid] < 0).any()):
        raise ValueError('Intervals must be finite and nonnegative')
    outside = valid & ((out.price_vnd < low) | (out.price_vnd > high))
    out['interval_label'] = pd.Series(pd.NA, index=out.index, dtype='string')
    out.loc[valid, 'interval_label'] = 'Fair'
    out.loc[valid & (out.price_vnd < low), 'interval_label'] = 'Bargain'
    out.loc[valid & (out.price_vnd > high), 'interval_label'] = 'Overpriced'
    out['suspicious'] = outside & out.isolation_top_1pct
    out['label'] = out.interval_label.fillna(out.delta_label)
    out.loc[out.suspicious, 'label'] = 'Suspicious'
    out['partition'], out['prediction_stage'] = partition, stage
    out['residual'] = out.price_vnd - out.y_pred_vnd
    out['abs_pct_error'] = out.delta.abs()
    out['review_reason'] = np.select(
        [out.delta_flag & out.isolation_flag, out.delta_flag, out.isolation_flag],
        ['delta;isolation_forest', 'delta', 'isolation_forest'], default='')
    return out


def freeze_guard(phase, confirmed=False, today=None):
    if phase == 'draft':
        return
    day = today or datetime.now(timezone(timedelta(hours=7))).date().isoformat()
    if day < FREEZE_DATE or not confirmed:
        raise ValueError('Final validation/test requires --confirm-freeze and Vietnam date >= 2026-11-07')


def load_cohort(path, expected_rows=None):
    frame = pd.read_csv(path, dtype={k: str for k in KEYS}, low_memory=False)
    validate_frame(frame, str(path))
    if expected_rows is not None and (len(frame) != expected_rows or len(frame.columns) != 26):
        raise ValueError(f'{path}: not the frozen snapshot ({expected_rows} rows, 26 columns expected)')
    return frame


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=['draft', 'final-validation', 'final-test'], default='draft')
    parser.add_argument('--train', type=Path, default=ROOT/'data/master/train_cohort_imputed.csv')
    parser.add_argument('--val', type=Path, default=ROOT/'data/master/val_cohort_imputed.csv')
    parser.add_argument('--test', type=Path, default=ROOT/'data/master/test_cohort_imputed.csv')
    parser.add_argument('--predictions', type=Path, help='Official validation predictions, or test predictions in final-test mode')
    parser.add_argument('--prediction-model-id', help='Valuation model/version ID supplied by the prediction owner')
    parser.add_argument('--out-dir', type=Path, default=ROOT/'data/master')
    parser.add_argument('--artifact', type=Path, default=ROOT/'models/anomaly_pipeline.joblib')
    parser.add_argument('--thresholds', type=Path, help='Frozen JSON from final-validation; required in final-test')
    parser.add_argument('--target-review-rate', type=float, default=.03)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--trees', type=int, default=300)
    parser.add_argument('--confirm-freeze', action='store_true')
    parser.add_argument('--overwrite', action='store_true')
    parser.add_argument('--compare-detectors', action='store_true', help='Draft-only sampled LOF/OneClassSVM sensitivity study')
    args = parser.parse_args(argv)
    freeze_guard(args.phase, args.confirm_freeze)  # before ANY test file is opened
    if args.compare_detectors and args.phase != 'draft':
        parser.error('Detector comparison is draft-only, never a test-set selection step')
    if args.phase != 'draft' and not args.predictions:
        parser.error('Final labels require official predictions; baseline is draft-only')
    if args.predictions and not args.prediction_model_id:
        parser.error('--prediction-model-id required with official predictions')
    if args.phase == 'final-test' and not args.thresholds:
        parser.error('final-test requires frozen --thresholds')
    label_path = args.out_dir/('anomaly_labels_test.csv' if args.phase == 'final-test' else 'anomaly_labels.csv')
    threshold_path = args.out_dir/'anomaly_thresholds.json'
    if label_path.exists() and (args.phase != 'draft' or not args.overwrite):
        raise ValueError(f'Refusing to overwrite {label_path}; final runs must use a new output directory')
    if args.phase != 'final-test' and (threshold_path.exists() or args.artifact.exists()) and not args.overwrite:
        raise ValueError('Thresholds/artifact already exist; choose new output locations or --overwrite for drafts')
    if args.phase == 'draft' and threshold_path.exists():
        previous = json.loads(threshold_path.read_text(encoding='utf-8'))
        if previous.get('phase') != 'draft':
            raise ValueError('A draft may not overwrite finalized thresholds')
    train = load_cohort(args.train, 70244)
    if args.phase == 'final-test':
        metadata = json.loads(args.thresholds.read_text(encoding='utf-8'))
        if metadata['phase'] != 'final-validation' or metadata['prediction_model_id'] != args.prediction_model_id:
            raise ValueError('Final test must use the finalized validation model and thresholds')
        if sha256(args.artifact) != metadata['artifact_sha256'] or sha256(args.train) != metadata['inputs']['train_sha256']:
            raise ValueError('Frozen training snapshot or anomaly artifact changed')
        bundle = joblib.load(args.artifact)  # local trusted artifact only
        frame = load_cohort(args.test, 14980)
        check_disjoint(train, frame)
        # The saved validation identities prevent train/val/test group crossing.
        for key in KEYS:
            if set(frame[key].astype(str)) & set(bundle['validation_keys'][key]):
                raise ValueError('Test/validation overlap in '+key)
        preprocessor, detector = bundle['preprocessor'], bundle['detector']
        predictions = align_predictions(frame, pd.read_csv(args.predictions, dtype={k: str for k in KEYS}))
        scores = isolation_scores(preprocessor, detector, frame)
        labels = make_labels(predictions, scores, metadata['thresholds'], 'test', 'official_final')
        args.out_dir.mkdir(parents=True, exist_ok=True)
        labels.to_csv(label_path, index=False, encoding='utf-8-sig')
        application = {'test_rows': len(labels), 'review_rate': float(labels.review_required.mean()),
                       'thresholds_sha256': sha256(args.thresholds), 'predictions_sha256': sha256(args.predictions),
                       'thresholds_recalibrated': False, 'prediction_model_id': args.prediction_model_id}
        (args.out_dir/'anomaly_test_application.json').write_text(json.dumps(application, indent=2), encoding='utf-8')
    else:
        frame = load_cohort(args.val, 14964)
        check_disjoint(train, frame)
        predictions = (align_predictions(frame, pd.read_csv(args.predictions, dtype={k: str for k in KEYS}))
                       if args.predictions else median_predictions(train, frame))
        stage = 'official_final' if args.phase == 'final-validation' else ('official_draft' if args.predictions else 'provisional_train_median')
        preprocessor, detector = fit_detector(train, args.seed, args.trees)
        scores = isolation_scores(preprocessor, detector, frame)
        thresholds = calibrate(deltas(predictions), scores, args.target_review_rate)
        labels = make_labels(predictions, scores, thresholds, 'val', stage)
        metadata = {
            'phase': args.phase, 'prediction_stage': stage, 'prediction_model_id': args.prediction_model_id,
            'generated_at': datetime.now(timezone.utc).isoformat(),
            'implementation_sha256': sha256(Path(__file__)),
            'inputs': {'train_sha256': sha256(args.train), 'val_sha256': sha256(args.val),
                       'predictions_sha256': sha256(args.predictions) if args.predictions else None},
            'train_rows': len(train), 'validation_rows': len(frame), 'test_read_or_evaluated': False,
            'feature_mode': 'minimal_cohort_unsupervised_fallback',
            'feature_columns': [*NUMERIC, *CATEGORICAL], 'feature_count_encoded': len(preprocessor.get_feature_names_out()),
            'preprocessing': 'train-only median, StandardScaler, OneHotEncoder(handle_unknown=ignore); no target encoding',
            'detector': {'name': 'IsolationForest', 'n_estimators': args.trees, 'max_samples': min(256, len(train)), 'random_state': args.seed},
            'thresholds': thresholds, 'delta_formula': '(y_pred_vnd - price_vnd) / price_vnd',
            'interval_rule': 'Bargain <P10; Fair inclusive P10/P90; Overpriced >P90; Suspicious outside AND top-1%-iso',
            'interval_available_rows': int(labels.interval_label.notna().sum()),
            'label_counts': {str(k): int(v) for k, v in labels.label.value_counts().items()},
            'review_count': int(labels.review_required.sum()),
            'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
                         'scikit-learn': sklearn.__version__, 'joblib': joblib.__version__},
            'caveats': ['screening labels, not verified fraud or transaction values',
                        'no official predictions/quantiles when prediction_stage is provisional_train_median',
                        'grouped train snapshot and imputation inherited; SHA256SUMS required for independent Drive verification'],
        }
        args.out_dir.mkdir(parents=True, exist_ok=True)
        args.artifact.parent.mkdir(parents=True, exist_ok=True)
        bundle = {'preprocessor': preprocessor, 'detector': detector,
                  'validation_keys': {key: sorted(set(frame[key].astype(str))) for key in KEYS}}
        joblib.dump(bundle, args.artifact)
        metadata['artifact_sha256'] = sha256(args.artifact)
        labels.to_csv(label_path, index=False, encoding='utf-8-sig')
        threshold_path.write_text(json.dumps(metadata, indent=2, allow_nan=False), encoding='utf-8')
        if not args.predictions:
            predictions.to_csv(args.out_dir/'predictions_val_anomaly_baseline.csv', index=False, encoding='utf-8-sig')
        if args.compare_detectors:
            comparison = compare_detectors(train, frame, preprocessor, args.seed)
            (args.out_dir/'anomaly_detector_comparison.json').write_text(json.dumps(comparison, indent=2, allow_nan=False), encoding='utf-8')
    print(f'{args.phase}: rows={len(labels)}, review={int(labels.review_required.sum())} ({labels.review_required.mean():.2%})')
    print(label_path)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
