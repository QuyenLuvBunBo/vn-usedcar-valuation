# Anomaly screening — Phong, week 3

This module consumes valuation predictions; it does not retrain a valuation
model. The current output is a **provisional validation draft**, using a
train-only median stand-in because official predictions are not present.
The frozen cohort inputs are not modified. No crawl, merge, split, or test
evaluation is part of the draft command.

## Current result

- Train: 70,244 rows and 26 columns; validation: 14,964 rows and 26 columns.
- Isolation Forest: 300 trees, max_samples=256, random_state=42; fit on train.
- Review queue: **448 / 14,964 = 2.9939%**, calibrated on validation only.
- Delta labels: 112 Bargain, 114 Overpriced, 14,738 Fair. These are proxy
  screening labels, not verified deals, overpricing, fraud or transaction values.
- `review_required` is a separate decision: either a delta-tail flag or an
  Isolation Forest flag sends a listing for review. It is not the count of
  Bargain/Overpriced labels alone.
- P10/P90 availability: 0 rows. No intervals are fabricated, and no record is
  called Suspicious without interval evidence. The interval code is tested
  using synthetic data, not evaluated on unavailable official intervals.

## Reproduce the draft

Run at repository root using an environment with numpy, pandas, scikit-learn,
scipy and joblib (already in the team requirements):

```powershell
$env:PYTHONIOENCODING = 'utf-8'
python -m src.models.anomaly
python -m unittest tests.test_anomaly -v
python -m unittest discover -s tests
```

The draft intentionally refuses to overwrite existing artifacts by default.
For a deliberate draft refresh, use `--overwrite`. It cannot overwrite
finalized thresholds with a draft. It never overwrites frozen cohort files.

The local environment used for this handover is:
`C:/Python Project/data science/phong_week3/.venv/Scripts/python.exe`.
It uses Python 3.12.7, numpy 2.1.3, pandas 2.2.3, scikit-learn 1.8.0 and joblib
1.5.3. These are recorded runtime values, **not a claim of matching every pin
in the team's runtime requirements**. No team preprocessor binary was loaded;
the fallback artifacts were freshly fitted in this environment. For exchange
with another environment, rebuild there and record its versions. Do not alter
the shared requirements merely to match this local run.

## Inputs and fallback boundaries

`train_cohort_imputed.csv` and `val_cohort_imputed.csv` are required for the
minimal fallback. The CLI checks their expected row counts and 26-column
width, nonempty IDs/groups, unique listing IDs, positive finite prices, and
train/evaluation disjointness for both listing and duplicate-group keys.

Train SHA256: `8c6138495676c4dcf308b09bac30f34c807fd8011b02eefc1bbfc0dd07427`.
Validation SHA256: `fb534f2d6421ca9952312dc8f574988280df5452076d37f5284fd9a302d41da0`.
Train also matches the hash recorded by the existing preprocessing evidence.
`SHA256SUMS.txt` from Drive is missing, so these local hashes cannot establish
independent authenticity of the full Drive snapshot. Obtain that checksum
file before claiming the download was verified against Drive.

The median stand-in uses train prices grouped by brand/model/year, then train
brand medians, then the train global median. Validation prices never determine
the prediction. Its output is `predictions_val_anomaly_baseline.csv`, separate
from Hiếu's official `predictions_val.csv`.

The Isolation Forest fallback uses an explicit whitelist: four numeric fields
(`manufacture_year`, `mileage_km`, `engine_capacity`, `seats`) and ten categorical
fields listed in `NUMERIC`/`CATEGORICAL` in the module. Train-only numeric median
imputation, scaling and one-hot encoding yield 4,216 encoded features in this
run. Validation only transforms; unseen categories are ignored.

Prices, raw price text, price status, listing/capture dates, URLs, listing IDs,
duplicate-group IDs, quality flags, predictions, residuals and quantiles never
enter X. IDs/groups are used for alignment and partition guards only. This
fallback is intentionally unsupervised; it does not rebuild the team's
supervised target-encoding preprocessor or its engineered feature tables.
Upstream imputation is inherited from the frozen cohort.

## Scores, thresholds and labels

`delta = (y_pred_vnd - price_vnd) / price_vnd`. Positive delta means the asking
price is below the prediction. Negative delta means it is above the prediction.
Two numeric delta bounds are selected on validation with equal nominal tail
probabilities. Bounds may be asymmetric: delta is bounded below by -1 for
positive prices/predictions but is unbounded above. A symmetric absolute-delta
cutoff can otherwise omit the entire overpriced tail.

`isolation_score = -IsolationForest.score_samples(X)`: **higher is more unusual**.
The joint review decision is delta below the lower bound, delta above the
upper bound, **or** Isolation Forest score above its review threshold. A
validation quantile grid chooses a joint review rate nearest 3%, constrained
to 2–5%. Strict comparisons exclude threshold ties; impossible calibration
raises an error rather than assigning arbitrary tied records to review.

With real quantiles: Bargain if price<P10, Fair if P10<=price<=P90, Overpriced
if price>P90. Suspicious overrides that label only when the price is outside
the interval **and** its Isolation Forest score exceeds the validation 99th
percentile. The top-1% cutoff is fixed from validation, with ties excluded;
test is never reranked. Without quantiles, `interval_label` is empty and the
delta label is used. Review and anomaly rates on test are not forced to 2–5%.

Official predictions must cover exactly the cohort listing IDs; they are
reordered by ID and checked against duplicate-group IDs and observed prices.
The module requires `y_pred_log=log1p(y_pred_vnd)` and positive finite VND
predictions. The valuation model owner must provide its model/version ID.

## Outputs and handover

Local, ignored outputs:

- `data/master/anomaly_labels.csv`: validation labels, delta, score, separate
  review flags/reasons, interval availability and prediction provenance.
- `data/master/anomaly_thresholds.json`: thresholds, score direction, rules,
  configuration, versions, input/code/artifact hashes and draft/final status.
- `data/master/predictions_val_anomaly_baseline.csv`: provisional predictions.
- `models/anomaly_pipeline.joblib`: newly fitted fallback preprocessor and IF,
  plus validation alignment keys for the final application guard.
- `data/master/anomaly_detector_comparison.json`: optional sensitivity study.

Do not commit any of these data/artifacts, and do not use `git add -f` on them.
Share them through the team's Drive `04_models/<date>/`. Only source, tests,
documentation and aggregate evidence/test logs belong in git. Load joblib
artifacts only from a trusted local/team source.

## Final validation and the one test application

Both final commands are blocked before **7 November 2026, Vietnam time**, and
require explicit `--confirm-freeze`. They require official predictions, not
the median stand-in. The current session has not scheduled or executed them.
Coordinate with Hiếu and finish before 18:00 Vietnam time on 7 November.

```powershell
# 7 November: once the valuation model and validation predictions are final
python -m src.models.anomaly --phase final-validation --confirm-freeze --predictions data/master/predictions_val.csv --prediction-model-id FINAL_MODEL_ID --out-dir data/master/anomaly_final --artifact models/anomaly_final_pipeline.joblib

# Only after that validation run: one application to the released test predictions
python -m src.models.anomaly --phase final-test --confirm-freeze --predictions data/master/predictions_test.csv --prediction-model-id FINAL_MODEL_ID --thresholds data/master/anomaly_final/anomaly_thresholds.json --artifact models/anomaly_final_pipeline.joblib --out-dir data/master/anomaly_final
```

Replace `FINAL_MODEL_ID` with the same finalized identifier in both commands.
The test command loads the saved detector and thresholds without fit or
calibration; it checks artifact/train hashes and train/val/test group boundaries.
It writes `anomaly_labels_test.csv` and `anomaly_test_application.json`, preserving
the validation labels. Existing final label files cannot be overwritten.
Do not rerun in another output folder to bypass the one-evaluation protocol.
After final review, use the validated final files for the team handover.

## Secondary detector comparison

```powershell
python -m src.models.anomaly --overwrite --compare-detectors
```

For a bounded experiment, all three detectors use the same sample of 1,500
training duplicate groups (1,960 rows in this run), with seed 42, and the same
train-fitted representation. Validation sets a 97th-percentile threshold for
each detector. This study does not replace the primary IF fitted on all train.
Fit/score times, flag rates and Jaccard overlap with the sampled IF shortlist
are recorded. No precision, recall or superiority claim is possible without
independently reviewed anomaly labels. Low overlap indicates different
screening behavior, not proof that any detector is correct.

## Cross-review checklist (Phong ↔ Tuấn Anh)

- Verify train-only fitting, validation-only calibration and the frozen input hashes.
- Confirm no forbidden fields enter X and no group crosses partitions.
- Check score direction, strict tie policy, interval boundaries and model identity.
- Check `prediction_stage`; provisional results must not be presented as final.
- Keep real test unreleased until the freeze, and use the frozen artifact once.
- Confirm datasets/artifacts are ignored and no data was force-added to git.
- Tuấn Anh must comment on Phong's PR; Phong must review the paired PR before
  merge. No review comment has been posted or fabricated by this implementation.
