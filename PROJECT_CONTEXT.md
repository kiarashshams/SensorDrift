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

Current script: `calibrate_matched_far.py`

Recorded implementation settings:

- `TARGET_FAR = 0.05`
- `ADWIN_DELTAS = np.geomspace(1e-6, 0.1, 31)`
- ADWIN constructed as `ADWIN(delta=float(parameter), clock=1)`
- Page-Hinkley thresholds use a geometric grid from 1 to 500 (40 values, rounded/uniqued).
- Page-Hinkley common settings: `min_instances=30`, `delta=0.005`, `alpha=0.9999`, `mode="up"`
- Contamination levels: 5%, 10%, 20%
- Contamination types: outlier and drift
- Estimators: Oracle, Mean_Std, Median_MAD
- The script writes outputs to `matched_far_calibration/`:
  - `calibration_detailed.csv`
  - `validation_detailed.csv`
  - `matched_far_summary.csv`

The script's exact current contents should be checked before editing. The above reflects the recorded design, not a fresh inspection of the file.

### 6.5 Initial ADWIN result and unresolved issue

The user ran `python calibrate_matched_far.py` and shared summary rows showing that, for every displayed contamination type/level/estimator combination:

- The selected ADWIN parameter was `0.1`, the upper edge of the current grid.
- Calibration FAR was 0.00 or 0.01.
- Validation FAR was 0.00.

This indicates that the current ADWIN grid did not reach the 5% target. The selected value is at the grid boundary, so the current result should not be described as a successful 5%-matched calibration.

Next actions:

1. Inspect the `choose_threshold` implementation around lines 190–215.
2. Verify how ADWIN sensitivity changes with delta in the installed River version / actual experiment.
3. If appropriate, expand the ADWIN grid beyond 0.1 (for example, test a wider range up to 0.9) and rerun calibration/validation.
4. Check whether each condition can attain a FAR near 5% without exceeding the target.
5. If a condition cannot attain the target, report the attainable FAR honestly; do not force a parameter choice or claim matched FAR.
6. Review Page-Hinkley calibration results separately; do not assume it reached the target.
7. Only after calibration and validation are satisfactory, run the final independent test on seeds 8000–8099.

The user was previously asked to run:

```bash
sed -n '190,215p' calibrate_matched_far.py
```

The output has not yet been provided. Continue from this exact point.

## 7. Immediate next step

In WSL, from the project directory:

```bash
cd /mnt/c/Projects/SensorDrift
sed -n '190,215p' calibrate_matched_far.py
```

Share the output before changing the script. The goal is to inspect the parameter-selection logic first, then make the smallest justified change.

## 8. Git workflow

Before making changes:

```bash
git status --short
git diff -- calibrate_matched_far.py
```

After a reviewed experiment milestone:

1. Inspect changed files and generated outputs.
2. Stage only intended source files and selected report/results files.
3. Use a descriptive commit message.
4. Push after reviewing what will be included.

Do not stage all files blindly with `git add .`, because the repository has previously contained multiple untracked experiment scripts and output directories.

## 9. Known repository hygiene notes

At an earlier point, `git status` showed:

- `calibrate_detectors_v2.py` modified only by an end-of-file newline difference according to the recorded `git diff`.
- Several untracked experiment scripts and output directories, including:
  - `calibrate_detectors.py`
  - `evaluate_calibrated_detectors.py`
  - `evaluate_false_alarms.py`
  - `evaluate_warmup_estimators.py`
  - `evaluate_warmup_contamination.py`
  - `evaluate_contaminated_online.py`
  - `evaluate_contaminated_online_sensitivity.py`

This is historical status only. Re-run `git status --short` to determine the current state.

## 10. How to continue in a new ChatGPT conversation

Upload this file and, when needed, the relevant current scripts and CSV outputs. Start with a message such as:

> Continue the SensorDrift project using `PROJECT_CONTEXT.md` as the handover reference. Preserve previous work and decisions. We are currently at Section 7: inspect `calibrate_matched_far.py` lines 190–215 before changing the ADWIN grid. Guide me step by step in Persian, with executable WSL commands.

Do not assume the repository files or experiment outputs are visible in a new conversation unless they are uploaded or otherwise accessible.
