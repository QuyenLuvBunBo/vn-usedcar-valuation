# Phong — week 3 anomaly status

## Completed locally

- `src/models/anomaly.py`: train-only Isolation Forest and unsupervised minimal
  preprocessing; validation-only threshold calibration; keyed prediction
  alignment; train/validation/test group-overlap guards.
- Delta formula, two-sided delta labels, high-is-more-anomalous score direction,
  review reasons, and separate joint review flags.
- Provisional outputs exist locally: `data/master/anomaly_labels.csv` (14,964
  validation rows; 448 review rows, 2.9939%),
  `data/master/anomaly_thresholds.json`,
  `data/master/predictions_val_anomaly_baseline.csv`, and
  `models/anomaly_pipeline.joblib`. The labels use the train-only median
  stand-in, not the valuation team's official predictions.
- P10/P90 and Suspicious rules are implemented. No real interval labels were
  produced because the available predictions contain no P10/P90 values.
- The optional Isolation Forest/LOF/One-Class SVM comparison is recorded in
  `data/master/anomaly_detector_comparison.json`.
- `docs/phong_week3_test_results.txt` records 173 passing tests from the prior
  local run. The fixtures are synthetic; this status update did not rerun tests.

## Still waiting on external inputs or review

| Needed | Why |
|---|---|
| Official `data/master/predictions_val.csv` and final model/version ID | Recompute validation labels and calibrate final thresholds on the selected valuation model |
| Official `p10_vnd` / `p90_vnd`, if available | Produce real interval labels and Suspicious decisions |
| Official `data/master/predictions_test.csv` and team confirmation of the test freeze | Apply the frozen validation artifact and thresholds to test once |
| `SHA256SUMS.txt` from Drive | Independently verify the frozen data snapshot against the Drive handoff |
| Tuấn Anh's review comment and paired PR review | Satisfy the team's cross-review and merge gate |

The CLI's date check is only a technical guard; it does not establish team approval or authorize repeated test runs. Never tune thresholds using test results.

## Sharing and git state

Derived CSV, JSON and joblib files are local/generated artifacts; share them
through the team's Drive, not public git. The anomaly source, tests and docs are
present in the working tree but have not been committed or pushed. The
`.gitignore` change anchors the ignored artifact directory at repository-root
`/models/`, allowing the source package `src/models/` to be tracked.

## Interpretation limits

The 2–5% review rate is an operational queue target, not measured precision or a
false-positive rate. Current Bargain/Overpriced counts use a provisional price
baseline; they are not verified value judgments. Outlier scores do not prove
fraud. The data contains asking prices, not transaction prices. The fallback
inherits upstream cohort imputation and duplicate grouping. Detector comparison
is exploratory because there are no independently reviewed anomaly labels.

Implementation details and final-run procedure: `docs/anomaly.md`.
Aggregate evidence for the 5 November draft: `docs/anomaly_run_evidence.json`.
