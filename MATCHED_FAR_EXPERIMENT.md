# Matched-FAR Calibration and Validation

## 1. Objective

The objective of this experiment is to investigate the calibration and validation of online change-point detection using ADWIN under a matched False Alarm Rate (FAR) constraint.

The experiment compares three baseline and noise estimators:

- Oracle
- Mean_Std
- Median_MAD

The main motivation is to reduce the unfairness of comparing detectors or estimators using arbitrary fixed thresholds when their transformed input distributions may differ.

The target is an empirical False Alarm Rate of 5% during a 125-sample normal monitoring window.

This document focuses on the ADWIN calibration and validation experiments.
Although the initial calibration script also includes Page-Hinkley,
its results are outside the scope of the present analysis.

## 2. Experimental Setup

### 2.1 Environment

- Python: 3.14.4
- River: 0.26.1
- NumPy: 2.5.5
- Pandas: 3.1.2

The complete Python dependency versions are recorded in `requirements-lock.txt`.

### 2.2 Baseline and Noise Estimation

The initial synthetic data configuration uses:

- Baseline: 24.0
- Noise standard deviation: 0.12
- Warm-up size: 125 samples
- Normal monitoring size: 125 samples

Three estimators are considered:

- Oracle: uses the known data-generation baseline and noise.
- Mean_Std: estimates baseline and noise using the sample mean and standard deviation.
- Median_MAD: estimates baseline and noise using the median and median absolute deviation.

### 2.3 Detector Input Transformation

The detector receives squared standardized residuals:

`((values - estimated_baseline) / estimated_noise) ** 2`

This transformation is important because differences in estimated noise can change the scale of the detector input.

### 2.4 Contamination Scenarios

Warm-up contamination is evaluated under:

- Contamination types: outlier and drift
- Contamination levels: 5%, 10%, and 20%

The experiment evaluates the three estimators under these scenarios.

## 3. Matched-FAR Protocol

The target FAR is:

`TARGET_FAR = 0.05`

A false alarm is counted when at least one alarm occurs during the 125-sample normal monitoring window.

The experiment uses separate seed ranges:

| Dataset | Seeds | Purpose |
|---|---:|---|
| Calibration | 6000–6099 | Parameter selection |
| Initial Validation | 7000–7099 | Initial validation |
| Extended Validation | 7100–7599 | Additional validation |
| Final Test | 8000–8099 | Reserved; not executed |

Each calibration and initial validation condition uses 100 seeds.

The extended validation adds 500 new seeds, resulting in 600 validation seeds per condition.

Wilson confidence intervals are calculated for empirical FAR estimates.

## 4. ADWIN Calibration

The initial ADWIN parameter grid extended from `1e-6` to `0.1`.

The initial grid did not provide sufficient sensitivity to reach the target FAR in several conditions.

Additional experiments investigated larger delta values.

ADWIN was configured using:

`ADWIN(delta=float(parameter), clock=1)`

The delta investigation included:

- Initial diagnostic sweep
- Refinement of selected delta intervals
- Extended delta sweep for boundary conditions
- Reconstruction of calibration candidates from experiment summaries

The candidate selection procedure chooses the largest tested delta whose empirical calibration FAR does not exceed 5%.

This procedure does not guarantee that the selected parameter will produce exactly 5% FAR on new data.

### 4.1 Calibration Candidate Results

There are 18 estimator/scenario combinations.

Sixteen combinations reached the target empirical calibration FAR of 5%

on the calibration seeds. The remaining two combinations had FAR values

below the target, even at the largest tested delta.Sixteen combinations achieved an empirical calibration FAR of 5%.

Two combinations remained below the target, even at the upper tested delta boundary:

| Scenario | Estimator | Selected Delta | Calibration FAR |
|---|---|---:|---:|
| Outlier 10% | Mean_Std | 0.999 | 2% |
| Outlier 20% | Mean_Std | 0.999 | 0% |

These two cases should not be described as successfully matched to 5%.

The candidate table is stored in:

`adwin_final_calibration_candidates.csv`

The candidate reconstruction script is:

`build_adwin_candidates.py`

It reconstructs the candidate table from the diagnostic, refinement, and extended-sweep results.

## 5. Validation Results

### 5.1 Extended Validation

The extended validation combines the initial 100 validation seeds with 500 additional seeds.

The resulting dataset contains 600 seeds per condition.

| Scenario | Estimator | Delta | False Alarms | FAR | Wilson 95% CI |
|---|---|---:|---:|---:|---|
| Drift 5% | Mean_Std | 0.880 | 50/600 | 8.33% | [6.38%, 10.82%] |
| Drift 5% | Median_MAD | 0.380 | 34/600 | 5.67% | [4.08%, 7.81%] |
| Drift 5% | Oracle | 0.360 | 36/600 | 6.00% | [4.37%, 8.19%] |
| Drift 10% | Mean_Std | 0.945 | 32/600 | 5.33% | [3.80%, 7.43%] |
| Drift 10% | Median_MAD | 0.460 | 40/600 | 6.67% | [4.93%, 8.95%] |
| Drift 10% | Oracle | 0.360 | 36/600 | 6.00% | [4.37%, 8.19%] |
| Drift 20% | Mean_Std | 0.909 | 18/600 | 3.00% | [1.91%, 4.69%] |
| Drift 20% | Median_MAD | 0.420 | 29/600 | 4.83% | [3.39%, 6.86%] |
| Drift 20% | Oracle | 0.360 | 36/600 | 6.00% | [4.37%, 8.19%] |
| Outlier 5% | Mean_Std | 0.900 | 54/600 | 9.00% | [6.96%, 11.56%] |
| Outlier 5% | Median_MAD | 0.480 | 49/600 | 8.17% | [6.23%, 10.63%] |
| Outlier 5% | Oracle | 0.360 | 36/600 | 6.00% | [4.37%, 8.19%] |
| Outlier 10% | Mean_Std | 0.999 | 32/600 | 5.33% | [3.80%, 7.43%] |
| Outlier 10% | Median_MAD | 0.500 | 48/600 | 8.00% | [6.09%, 10.45%] |
| Outlier 10% | Oracle | 0.360 | 36/600 | 6.00% | [4.37%, 8.19%] |
| Outlier 20% | Mean_Std | 0.999 | 1/600 | 0.17% | [0.03%, 0.94%] |
| Outlier 20% | Median_MAD | 0.640 | 45/600 | 7.50% | [5.65%, 9.89%] |
| Outlier 20% | Oracle | 0.360 | 36/600 | 6.00% | [4.37%, 8.19%] |

### 5.2 Interpretation

The extended validation shows that calibration FAR does not necessarily generalize to the validation seeds.

Three configurations have Wilson lower confidence bounds above the 5% target:

- Drift 5% / Mean_Std
- Outlier 5% / Mean_Std
- Outlier 5% / Median_MAD

Two configurations have Wilson upper confidence bounds below 5%:

- Drift 20% / Mean_Std
- Outlier 20% / Mean_Std

For the remaining configurations, the confidence intervals include 5%. This does not establish equivalence to the target FAR.

The Oracle results are identical across the six contamination labels because the same normal stream is used for Oracle under each label. These repeated results should not be interpreted as independent evidence across contamination scenarios.

### 5.3 Validation Limitation

The extended validation was conducted after inspecting the initial 100-seed validation results.

Although the additional 500 seeds use new seed values, the combined 600-seed analysis should be described as an extended exploratory validation rather than a fully untouched final test.

The final test seed range, 8000–8099, remains unused.

## 6. Transformation Diagnostic

A separate diagnostic investigated how warm-up contamination affects the transformed detector input.

The following table reports the mean estimated noise and mean transformed value:

| Contamination | Estimator | Estimated Noise | Mean Transformed Value |
|---|---|---:|---:|
| 5% | Mean_Std | 0.177523 | 0.467258 |
| 10% | Mean_Std | 0.220794 | 0.302775 |
| 20% | Mean_Std | 0.295215 | 0.173596 |
| 5% | Median_MAD | 0.126349 | 0.937048 |
| 10% | Median_MAD | 0.135155 | 0.824450 |
| 20% | Median_MAD | 0.158131 | 0.598585 |
| All levels | Oracle | 0.120000 | 0.996033 |

### Observation

As outlier contamination increases, Mean_Std estimates a larger noise level.

The mean transformed value consequently decreases.

Median_MAD is also affected, but the increase in its estimated noise is smaller.

Oracle remains constant because it uses the known data-generation parameters.

### Interpretation and Hypothesis

These observations suggest that warm-up contamination can inflate estimated noise and reduce the scale of the transformed detector input.

This may contribute to reduced ADWIN sensitivity in some Mean_Std conditions.

However, this diagnostic alone does not establish that noise inflation is the sole cause of the observed FAR differences.

A controlled Fixed-scale versus Estimated-scale experiment is needed to isolate this effect.

## 7. Reproducibility

The main experiment scripts and their outputs are organized as follows:

| Script | Purpose |
|---|---|
| `calibrate_matched_far.py` | Initial Matched-FAR calibration |
| `diagnose_adwin_delta.py` | ADWIN delta sensitivity diagnostic |
| `refine_adwin_delta.py` | Delta refinement |
| `extend_adwin_delta.py` | Extended delta sweep |
| `build_adwin_candidates.py` | Reconstruct calibration candidates |
| `validate_adwin_matched_far.py` | Initial validation |
| `extend_adwin_validation.py` | Additional 500-seed validation |
| `diagnose_transformation.py` | Transformation-scale diagnostic |

The corresponding CSV outputs are stored in their experiment-specific directories.

To reproduce the main calibration:

### Execution Dependencies

The experimental workflow follows this order:

1. Run `calibrate_matched_far.py`.
2. Run `diagnose_adwin_delta.py`.
3. Run `refine_adwin_delta.py`.
4. Run `extend_adwin_delta.py`.
5. Run `build_adwin_candidates.py`.
6. Run `validate_adwin_matched_far.py`.
7. Run `extend_adwin_validation.py`.
8. Run `diagnose_transformation.py`.

Some scripts depend on CSV outputs generated by earlier steps.
They should not be executed independently without their required inputs.

```bash
python calibrate_matched_far.py
```

The diagnostic and validation scripts should be run after their required input files have been generated.

The exact dependency versions are recorded in `requirements-lock.txt`.

## 8. Current Limitations and Next Steps

The current results do not establish that ADWIN achieves a stable 5% FAR across all estimator and contamination conditions.

The following tasks remain:

1. Conduct a controlled Fixed-scale versus Estimated-scale experiment to isolate the effect of noise estimation.
2. Investigate online baseline and noise estimation rather than relying only on fixed parameters.
3. Examine downward drift independently.
4. Continue the fair comparison with Page-Hinkley and KS-based methods.
5. Evaluate detection delay, FAR, precision, recall, F1, and computational cost.
6. Preserve the final test seeds for a later evaluation after the experimental protocol is frozen.

The final test has not been executed.

## 9. Research Integrity Notes

The calibration candidates were selected using calibration seeds, not final-test seeds.

The extended validation results are reported with confidence intervals and are not presented as proof of exact FAR matching.

Conditions that failed to reach the target are explicitly retained rather than omitted.

The transformation diagnostic is treated as evidence supporting a hypothesis, not as proof of causality.

All future comparisons should preserve consistent experimental conditions and clearly distinguish calibration, validation, and final testing.
