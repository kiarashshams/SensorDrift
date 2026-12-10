# SensorDrift Project Context

> **Purpose:** Persistent handover document for continuing the SensorDrift research project across ChatGPT conversations.
>
> **Last updated:** 2026-12-09
> **Status:** Matched-FAR calibration is in progress. Final test has **not** been run.

---

## 1. Project overview

The project concerns sensor-drift detection in an online sensing/edge-computing setting, using the Stack4Things / Lightning-rod ecosystem. The current experimental focus is to evaluate how contamination in the warm-up/calibration period affects online drift detection, and whether robust baseline/noise estimation improves detection performance.

The main comparison is between three warm-up estimators:

- **Oracle:** uses the known data-generating baseline and noise level; serves as an ideal reference.
- **Mean_Std:** estimates location and scale using mean and standard deviation.
- **Median_MAD:** estimates location and scale using median and median absolute deviation (with the implementation's scale conversion).

The detectors under evaluation are:

- **ADWIN**
- **Page-Hinkley (PH)**

The transformed signal used in the online detector experiments is:

`((values - estimated_baseline) / estimated_noise) ** 2`

This document records only details established in the project handover and experiment notes. Where exact implementation details or output files have not yet been inspected, that is stated explicitly rather than guessed.

## 2. Working principles

1. Continue from the existing repository and preserve previous work.
2. Do not overwrite or casually modify existing experiment scripts.
3. Prefer new, independent scripts for new experiments.
4. Inspect diffs and outputs before staging or committing.
5. Keep GitHub updated with meaningful, separate commits at important milestones, as requested by the project supervisor.
6. Do not commit temporary files, backups, or unreviewed preliminary outputs.
7. Work step by step and explain the purpose of each command.
8. Keep experiment seeds, calibration/validation/test splits, and evaluation procedures explicit and reproducible.

## 3. Repository and environment

Previously used working directory:

`/mnt/c/Projects/SensorDrift`

Previously used environment:

- Ubuntu under WSL
- Python virtual environment, usually shown by the `(.venv)` prompt
- Shell prompt previously resembled: `(.venv) kiarash1380@KiaBook:/mnt/c/Projects/SensorDrift$`

Use WSL/Linux commands in this workflow. The user's Windows PowerShell environment may not support shell chaining with `&&` in the same way, so avoid giving PowerShell-specific commands unless requested.

**Important:** The repository path and current Git status have not been verified in this conversation. Confirm that the path exists before running commands.

## 4. Experimental setup established so far

Common settings used in the online experiments:

| Setting | Value |
|---|---:|
| Baseline | 24 |
| Noise standard deviation | 0.12 |
| Warm-up length | 125 samples |
| Normal monitoring period | 125 samples |
| Post-change period | 125 samples |
| Total stream length | 375 samples |
| Drift/change begins | Sample 251 |
| Contamination levels | 5%, 10%, 20% |
| Contamination types | Outlier contamination, drift contamination |
| Estimators | Oracle, Mean_Std, Median_MAD |
| Detectors | ADWIN, Page-Hinkley |

The online stream is divided as follows:

- Samples 1–125: warm-up / parameter estimation.
- Samples 126–250: normal monitoring period, used to measure false alarms.
- Samples 251–375: post-change period, used to evaluate detection.

The exact contamination-generation implementation should be checked in the relevant scripts before changing or reproducing it.

## 5. Experiments completed and findings

### 5.1 Initial detector calibration

Script mentioned in the project history: `calibrate_detectors_v2.py`.

Settings recorded:

- 100 seeds: 3100–3199
- Stream length: 100,000
- Baseline: 24
- Noise standard deviation: 0.12
- ADWIN deltas: `[0.0001, 0.0005, 0.001, 0.002, 0.005, 0.01]`
- ADWIN clock: 1
- Page-Hinkley thresholds: `[5, 10, 20, 30, 50, 75, 100, 150, 200, 300, 500, 750, 1000, 1500]`
- Page-Hinkley common settings: `min_instances=30`, `delta=0.005`, `alpha=0.9999`

Findings recorded:

- Raw-signal ADWIN produced no alarms for the tested delta values.
- Raw-signal Page-Hinkley with threshold 30 alarmed in about 82% of runs; threshold 50 in about 1%; thresholds 75 and above produced zero alarms in the recorded sweep.
- Variance-based ADWIN alarm probability increased as delta increased.
- Variance-based Page-Hinkley required higher thresholds.

These are historical findings from the earlier sweep; consult the original result files before quoting exact tables or confidence intervals.

### 5.2 Warm-up estimator evaluation

Script: `evaluate_warmup_estimators.py`.

Recorded setup:

- 100 seeds
- Warm-up size: 125
- Compared Mean_Std and Median_MAD
- Conditions included clean/normal data, sudden offset, gradual drift, and increased variance.

Recorded finding:

- On clean data, the two estimators performed similarly.

### 5.3 Warm-up contamination evaluation

Script: `evaluate_warmup_contamination.py`.

Compared Mean_Std and Median_MAD under outlier/drift contamination at 0%, 5%, 10%, and 20%.

Recorded finding:

- Mean and standard deviation became substantially biased as contamination increased.
- Median and MAD were more robust to contamination.

### 5.4 Online contaminated detection

Script: `evaluate_contaminated_online.py`.

Recorded setup:

- Seeds 5000–5099 (100 seeds)
- Baseline 24; noise standard deviation 0.12
- Warm-up 125; normal monitoring 125; post-change 125
- ADWIN delta 0.002
- Page-Hinkley threshold 50
- Estimators: Oracle, Mean_Std, Median_MAD
- Detector input: squared standardized deviation, `((x - baseline) / noise) ** 2`

Recorded 10% contamination findings:

- Detection rate was 100% for all methods in the reported conditions.
- For drift contamination:
  - ADWIN detection delay: Mean_Std ~16.19, Median_MAD ~10.42, Oracle ~9.57.
  - Page-Hinkley detection delay: Mean_Std ~19.90, Median_MAD ~6.35, Oracle ~5.22.
- For outlier contamination:
  - Page-Hinkley detection delay: Mean_Std ~21.24, Median_MAD ~6.77, Oracle ~5.22.
- No pre-change alarms were observed in that particular 125-sample normal monitoring window.
- At 10% contamination, estimated noise was recorded as:
  - Oracle: 0.12
  - Mean_Std: ~0.21436 for drift contamination and ~0.22169 for outlier contamination
  - Median_MAD: ~0.13131 for drift contamination and ~0.13398 for outlier contamination

### 5.5 Online contamination sensitivity

Script: `evaluate_contaminated_online_sensitivity.py`.

Varied contamination levels 5%, 10%, and 20%, using 100 seeds, both contamination types, all estimators, and both detectors.

Recorded examples for Page-Hinkley under outlier contamination:

| Contamination | Mean_Std delay | Median_MAD delay | Oracle delay |
|---:|---:|---:|---:|
| 5% | 12.95 | 5.95 | 5.22 |
| 10% | 21.24 | 6.77 | 5.22 |
| 20% | 40.15 | 9.78 | 5.22 |

Recorded examples for ADWIN under outlier contamination:

| Contamination | Mean_Std delay | Median_MAD delay | Oracle delay |
|---:|---:|---:|---:|
| 5% | 13.14 | 9.96 | 9.57 |
| 10% | 16.19 | 10.42 | 9.57 |
| 20% | 23.89 | 11.73 | 9.57 |

Important limitation:

- Detector thresholds were held fixed across estimators.
- Because the estimators produce different transformed signal scales, these comparisons were not fully fair.
- Faster detection might reflect greater sensitivity and/or a higher false-alarm rate, rather than a better estimator alone.

The evidence so far supports the robustness of Median_MAD during warm-up contamination, but it is not the final matched-false-alarm comparison.

## 6. Current experiment: Matched False Alarm Rate (Matched-FAR)

### 6.1 Why this experiment is needed

The earlier online comparisons used fixed detector thresholds. Different estimators can change the scale of the transformed signal, so the same detector parameter does not necessarily give the same false-alarm behaviour.

Matched-FAR addresses this by calibrating each estimator/detector/contamination condition separately on normal data, targeting a shared false-alarm budget, and then evaluating detection on independent data.

### 6.2 Agreed data split

| Split | Seeds | Purpose |
|---|---|---|
| Calibration | 6000–6099 | Select detector parameters |
| Validation | 7000–7099 | Independently assess achieved FAR |
| Final test | 8000–8099 | Final independent detection evaluation |

Each split contains 100 seeds.

Do not use final-test seeds to tune parameters. The final test has not yet been run.

### 6.3 FAR definition and target

- Target FAR: 5% (`TARGET_FAR = 0.05`)
- FAR is the probability of at least one false alarm during the 125-sample normal monitoring window.
- Calibration and validation use separate seed ranges.
- Wilson confidence intervals should be used when reporting FAR.
- With 100 seeds, observed FAR changes in 1-percentage-point increments and confidence intervals may be wide. Zero observed false alarms does not prove that the true FAR is zero or that a 5% bound is guaranteed.

### 6.4 Current script and settings

Main calibration script: `calibrate_matched_far.py`

Recorded implementation settings:

- `TARGET_FAR = 0.05`
- `ADWIN_DELTAS = np.geomspace(1e-6, 0.1, 31)`
- ADWIN is constructed with `clock=1`.
- Page-Hinkley thresholds use a geometric grid from 1 to 500 (40 values, rounded and uniqued).
- Page-Hinkley common settings: `min_instances=30`, `delta=0.005`, `alpha=0.9999`, `mode="up"`.
- Contamination levels: 5%, 10%, and 20%.
- Contamination types: outlier and drift.
- Estimators: Oracle, Mean_Std, and Median_MAD.
- Calibration outputs are stored in `results/calibration/matched_far_calibration/`.

Main calibration outputs:

- `calibration_detailed.csv`
- `validation_detailed.csv`
- `matched_far_summary.csv`

Extended ADWIN validation outputs are stored separately under:

`results/matched_far/adwin_matched_far_validation_extended/`

### 6.5 Extended ADWIN validation

The initial 100-seed validation was extended with 500 additional seeds, resulting in 600 validation seeds per condition.

The results show that achieved validation FAR varies substantially across estimator and contamination conditions. It does not consistently match the 5% target.

Important observations:

- Three configurations have Wilson 95% confidence intervals entirely above 5%:
  - Drift 5% / Mean_Std
  - Outlier 5% / Mean_Std
  - Outlier 5% / Median_MAD
- Two configurations have Wilson 95% confidence intervals entirely below 5%:
  - Drift 20% / Mean_Std
  - Outlier 20% / Mean_Std
- The confidence intervals for the remaining configurations include 5%. This does not establish equivalence to the target FAR.
- Oracle results are identical across the six contamination labels because the same normal stream is used for Oracle under each label. These repeated results are not independent evidence across contamination scenarios.

The additional 500 seeds were selected after inspecting the initial 100-seed validation results. Therefore, the combined 600-seed analysis must be described as an extended exploratory validation, not as a fully untouched final test.

The detailed results and Wilson confidence intervals are documented in `MATCHED_FAR_EXPERIMENT.md`.

The final test seed range, 8000–8099, remains unused.

### 6.6 Transformation diagnostic

A separate diagnostic investigated how warm-up contamination affects the estimated noise and transformed detector input.

The observations show that:

- Mean_Std estimates increasingly larger noise levels as outlier contamination increases.
- The mean transformed value decreases as the estimated noise increases.
- Median_MAD is also affected, but its estimated noise increases less than Mean_Std in the tested conditions.
- Oracle remains constant because it uses the known data-generation parameters.

These observations support the hypothesis that warm-up contamination can inflate estimated noise and reduce the scale of the transformed detector input. This may contribute to reduced ADWIN sensitivity in some conditions.

However, the diagnostic does not establish causality or prove that noise inflation is the sole explanation for the observed FAR differences.

A controlled Fixed-scale versus Estimated-scale experiment is needed to isolate this effect.

## 7. Research status and next steps

The main research direction is **Estimation-aware Drift Detection**.

The central question is how online estimation of baseline and noise affects drift detection performance, particularly when detector thresholds depend on signal scale.

The current evidence does not establish that ADWIN achieves a stable 5% FAR across all estimator and contamination conditions.

The next research steps are:

1. Conduct a controlled Fixed-scale versus Estimated-scale experiment to isolate the effect of noise estimation.
2. Further investigate online estimation of the true baseline and noise level.
3. Examine downward drift independently, using independent noise realizations or explicitly identifying the experiment as a symmetry check.
4. Continue fair comparisons with Page-Hinkley and KS-based methods. A sliding-window KS comparison should be considered, or its different detection granularity should be clearly distinguished.
5. Evaluate detection delay, false alarms, detection rate, and confidence intervals. Where appropriate, include precision, recall, F1, and computational cost.
6. Investigate online normalization and the effect of signal scale on detector thresholds.
7. Connect the synthetic experiments to public wearable-sensor datasets such as SisFall and UP-Fall.
8. Define the distinction between actual sensor drift and legitimate changes in user activity. Consider controlled injection of bias, gain, noise, and orientation changes to establish ground truth.
9. Investigate the downstream effect of undetected sensor drift on activity or fall-detection performance.
10. Preserve the final test seeds (8000–8099) until the experimental protocol and parameter choices are frozen.

The distinction between sensor drift and natural activity changes is important: a change in sensor readings does not necessarily indicate sensor degradation.

## 8. Repository organization and Git workflow

The repository is organized into the following main areas:

- `datasets/`: synthetic and online experiment datasets.
- `experiments/`: experiment scripts grouped by research stage.
- `results/`: generated experiment outputs, grouped by category.
- `reports/`: research reports and documentation.
- `project_paths.py`: centralized project paths.
- `PROJECT_CONTEXT.md`: current project state and working context.
- `MATCHED_FAR_EXPERIMENT.md`: detailed Matched-FAR methodology and results.

Experiment scripts should be executed as Python modules from the project root when applicable. For example:

```bash
python -m experiments.matched_far.validate_adwin_matched_far
```

Before committing changes:

1. Inspect `git status --short`.
2. Review source changes and generated outputs.
3. Stage only intended files; do not use `git add .` blindly.
4. Use a descriptive commit message for each meaningful milestone.
5. Push reviewed commits regularly.

Do not commit temporary files, duplicate datasets, local environment files, or unreviewed experimental outputs.

## 9. Research integrity and reproducibility notes

- Keep calibration, validation, and final-test data separate.
- Never use final-test seeds to tune detector parameters.
- Report observed FAR together with Wilson confidence intervals.
- Do not describe a confidence interval containing 5% as proof of exact FAR matching.
- Clearly distinguish exploratory validation from a fully independent final test.
- Preserve unsuccessful and inconclusive conditions in reported results.
- Treat diagnostic observations as evidence supporting hypotheses, not as proof of causality.
- Distinguish sensor drift from legitimate changes in sensor activity.
- Record software versions, experiment settings, seed ranges, and output locations so that experiments can be reproduced.
- Do not modify previous experimental results when reorganizing repository paths.
