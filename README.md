# SensorDrift: Estimation-Aware Sensor Drift Detection

Research project on online sensor drift detection in edge IoT systems, with an experimental focus on baseline and noise estimation, statistical change detection, and the effects of warm-up contamination.

Repository: https://github.com/kiarashshams/SensorDrift

## 1. Overview

SensorDrift investigates how statistical change detection methods can identify changes in streaming sensor data and how their performance is affected by the estimation of signal baseline and noise.

The project initially compares three statistical approaches:

- **ADWIN** — Adaptive Windowing for detecting changes in streaming data.
- **Page-Hinkley** — A sequential statistical method for detecting changes in the mean.
- **Kolmogorov–Smirnov (KS) test** — A two-sample statistical test for detecting distributional changes.

The research has progressively moved from fixed-parameter detector comparisons toward **estimation-aware drift detection**.

The central concern is that different baseline and noise estimators can produce different transformed signal scales. Consequently, identical detector parameters may result in different false-alarm behaviour and detection sensitivity.

The experiments currently use reproducible synthetic sensor streams. Integration with the Stack4Things / Lightning-rod edge IoT ecosystem is investigated separately.

## 2. Research Motivation

In an online sensing system, a detector may receive measurements whose statistical properties change over time.

However, not every change in sensor readings represents sensor drift. Changes may also result from legitimate variations in user activity or operating conditions.

A reliable drift-detection approach should therefore consider:

- How the baseline and noise level are estimated.
- Whether the warm-up period contains outliers or drift.
- How estimation errors affect the detector input scale.
- Whether detector parameters remain comparable across estimators.
- Whether actual sensor drift can be distinguished from legitimate activity changes.

### Research Direction

**Estimation-aware Drift Detection**

The current research direction investigates how online baseline and noise estimation influence false alarms and detection performance, and how this influence can be controlled.

A further research question is how to distinguish sensor degradation from natural changes in wearable-sensor activity.

## 3. Experimental Methodology

The project uses synthetic sensor streams with controlled operating conditions and injected changes.

Common settings in the initial synthetic experiments include:

| Setting | Value |
|---|---:|
| Baseline | 24.0 |
| Initial noise standard deviation | 0.12 |
| Stream length | 250 samples |
| Change point | Zero-based index 125 |
| Change-point sample | 126 |

The investigated scenarios include:

| Scenario | Description |
|---|---|
| Normal | Stable readings with Gaussian noise |
| Sudden Offset | Sudden increase in the sensor value |
| Gradual Drift | Gradual increase after the change point |
| Downward Drift | Sudden decrease in the sensor value |
| Increased Variance | Increased noise variance after the change point |
| Normal Variance Control | Stable control scenario for variance-related detection |

**Construction notes for the initial evaluation:**

- Downward Drift is constructed by reflecting the Sudden Offset signal around the baseline (`2 * BASELINE - sudden`). It therefore shares the same noise realization and is not an independent downward-drift simulation.
- Increased Variance detection uses the known baseline and initial noise standard deviation to construct the squared standardized input. This is an oracle-based transformation, not an online estimation procedure.

The online estimation experiments use a separate stream structure:

| Period | Samples | Purpose |
|---|---:|---|
| Warm-up | 1–125 | Estimate baseline and noise |
| Normal monitoring | 126–250 | Measure false alarms |
| Post-change | 251–375 | Evaluate drift detection |

Contamination is introduced into the warm-up period using outlier and drift contamination at different levels.

## 4. Estimators and Detectors

### 4.1 Estimators

Three estimation strategies are investigated:

- **Oracle:** Uses the known data-generation baseline and noise level. It serves as an ideal reference, not a deployable estimator.
- **Mean_Std:** Estimates location and scale using the mean and standard deviation.
- **Median_MAD:** Uses the median and median absolute deviation, with the implementation's scale conversion.

The online experiments use a squared standardized deviation:

`((x - estimated_baseline) / estimated_noise) ** 2`

This transformation allows changes in signal deviation to be monitored, but its scale depends on the quality of baseline and noise estimation.

### 4.2 ADWIN

ADWIN maintains an adaptive window and compares subwindows to identify statistically significant changes.

The initial comparative evaluation uses:

- `delta = 0.002`
- `clock = 1`

Separate experiments investigate the influence of the `clock` parameter and the effect of calibration under different false-alarm conditions.

### 4.3 Page-Hinkley

Page-Hinkley is evaluated on raw sensor readings and transformed variance-related data.

Recorded initial configurations include:

- Raw sensor data: threshold = 5
- Normalized squared deviations: threshold = 75
- `min_instances = 30`
- `delta = 0.005`
- `alpha = 0.9999`

Different thresholds are required because the input representations have different scales.

### 4.4 Kolmogorov–Smirnov Test

The initial KS detector compares two consecutive non-overlapping windows of 30 samples.

A change is reported when:

`p-value < 0.01`

The KS detector evaluates changes at test-window boundaries. Its detection delay is therefore affected by the window size and evaluation schedule and is not directly equivalent to sample-level detector delays.

## 5. Experimental Results

### 5.1 Initial Synthetic Evaluation

The initial synthetic evaluation compared ADWIN, Page-Hinkley, and KS-based detection across controlled scenarios.

Previously reported results included:

| Scenario | Detector | Detection Rate | Mean Detection Delay |
|---|---|---:|---:|
| Sudden Offset | ADWIN | 100% | 14.6 |
| Sudden Offset | Page-Hinkley | 100% | 4.1 |
| Sudden Offset | KS | 100% | 24 |
| Downward Drift | ADWIN | 100% | 14.6 |
| Downward Drift | Page-Hinkley | 100% | 4.1 |
| Downward Drift | KS | 100% | 24 |
| Gradual Drift | ADWIN | 100% | 62.8 |
| Gradual Drift | Page-Hinkley | 100% | 33.5 |
| Gradual Drift | KS | 100% | 42 |
| Increased Variance | ADWIN | 100% | 8.5 |
| Increased Variance | Page-Hinkley | 100% | 6.0 |
| Increased Variance | KS | 70% | 24 |

No pre-change false alarms were observed in the reported initial evaluation.

These are historical synthetic-data results under selected parameters and experimental conditions. They do not establish universal detector performance or validate the methods on real sensor traffic.

The KS results should be interpreted separately because its detection schedule is window-based.

The downward-drift results are not independent evidence from the sudden-offset results because the former is constructed by reflecting the latter around the baseline. Likewise, the increased-variance results use an oracle-based transformation with the known baseline and noise level. They should not be interpreted as evidence of online baseline or noise estimation performance.

### 5.2 ADWIN Clock Comparison

A separate experiment compared `clock = 1` and `clock = 32`.

| Scenario | Clock = 1 | Clock = 32 |
|---|---:|---:|
| Sudden Offset | 14.6 | 34.0 |
| Gradual Drift | 62.6 | 66.0 |
| Increased Variance | 10.5 | 40.4 |

Values represent mean detection delay in samples.

In these experiments, `clock = 1` reduced detection delay, particularly for sudden changes and increased variance. The computational overhead of more frequent checks has not yet been benchmarked.

### 5.3 Warm-up Estimation and Contamination

The warm-up experiments compare Mean_Std and Median_MAD under clean and contaminated data.

The recorded findings indicate:

- The estimators performed similarly on clean data.
- Mean and standard deviation became substantially biased as contamination increased.
- Median and MAD were more robust to warm-up contamination.

The corresponding experiments include:

- `warmup_estimator_evaluation`
- `warmup_contamination_evaluation`

Their detailed CSV outputs are stored under `results/warmup_analysis/`.

### 5.4 Online Estimation and Contamination Sensitivity

The online experiments evaluate ADWIN and Page-Hinkley using Oracle, Mean_Std, and Median_MAD.

They investigate:

- Outlier and drift contamination.
- Contamination levels of 5%, 10%, and 20%.
- False alarms during the normal monitoring period.
- Detection performance after the change point.
- The effect of estimated baseline and noise on the transformed signal.

The experiments use 100 seeds per configuration in the recorded evaluations.

Detailed outputs are organized under:

- `results/online_estimation/online_estimator_evaluation/`
- `results/online_estimation/contaminated_online_evaluation/`
- `results/online_estimation/contaminated_online_sensitivity/`

An important limitation of the earlier comparisons is that detector thresholds were held fixed across estimators, even though their transformed signal scales differed. Faster detection alone therefore does not establish better estimator performance; it may also reflect different false-alarm behaviour.

### 5.5 Matched False Alarm Rate (Matched-FAR)

Matched-FAR was introduced to address the fairness limitation of fixed detector parameters.

The experiment calibrates detector parameters separately for estimator and contamination conditions, targeting a shared false-alarm budget.

The target is:

`TARGET_FAR = 0.05`

FAR is defined as the probability of at least one false alarm during the 125-sample normal monitoring window.

The calibration and validation seed ranges are separate:

| Split | Seeds | Purpose |
|---|---|---|
| Calibration | 6000–6099 | Select detector parameters |
| Initial validation | 7000–7099 | Assess achieved FAR |
| Final test | 8000–8099 | Reserved independent evaluation |

The extended validation combined the initial 100 validation seeds with 500 additional seeds, giving 600 seeds per condition.

The extended results show that achieved FAR does not consistently match the 5% target across all estimator and contamination conditions.

Some configurations have Wilson 95% confidence intervals entirely above 5%, while others have intervals entirely below 5%. For the remaining configurations, the intervals include 5%; this does not establish equivalence to the target.

The additional 500 seeds were selected after inspecting the initial validation results. Therefore, the combined 600-seed analysis is an **extended exploratory validation**, not a fully untouched final test.

The detailed methodology, results, and confidence intervals are documented in `MATCHED_FAR_EXPERIMENT.md`.

The final test seed range remains unused.

### 5.6 Transformation Diagnostic

A separate diagnostic investigated how warm-up contamination affects estimated noise and the transformed detector input.

The observations indicate that increasing outlier contamination can inflate the Mean_Std noise estimate and reduce the mean transformed value.

Median_MAD was also affected, but its estimated noise increased less in the tested conditions.

These findings support the hypothesis that warm-up contamination can reduce the scale of the transformed detector input and may contribute to reduced ADWIN sensitivity.

The diagnostic does not establish causality. A controlled Fixed-scale versus Estimated-scale experiment is needed to isolate the effect.

## 6. Stack4Things and Lightning-rod Investigation

The project also investigates how sensor data and detection logic could be integrated into an edge IoT environment based on Stack4Things and Lightning-rod.

The Task 4 investigation examined the Lightning-rod plugin architecture, WAMP communication, and possible sensor-data transmission paths.

The inspected environment included a Docker Compose deployment with Lightning-rod, Conductor, Crossbar, RabbitMQ, and related services.

### Confirmed observations

- The inspected Lightning-rod installation was version 0.4.17.
- Board methods were registered as WAMP RPC procedures.
- A `wampNotify()` call used RPC rather than WAMP Pub/Sub.
- The plugin API exposes GPIO-related methods and an HTTP `sendRequest()` helper.
- An Arduino Yun example demonstrated sensor sampling and local logging.
- The inspected Hello World plugin did not generate sensor readings or telemetry.
- No active sensor-related WAMP Pub/Sub traffic was observed during the investigation.
- The inspected plugin example did not demonstrate actual transmission of sensor readings to Conductor.

### Important limitation

The absence of observed subscriptions or sensor-related traffic does not prove that the architecture cannot support Pub/Sub or another telemetry path.

The investigation did not establish a complete operational sensor-to-Conductor telemetry pipeline.

The main findings and limitations of this investigation are summarized in this section. The detailed investigation report has not yet been added to the repository.

### Possible integration direction

A reproducible next step is to implement a plugin that generates or reads sensor data and explicitly forwards readings to a local or cloud endpoint, then verify the complete communication path.

The implementation should record the relevant Stack4Things versions, subscriber configuration, and exact execution steps.

## 7. Repository Structure

```text
SensorDrift/
├── datasets/
│   ├── synthetic/
│   └── online/
├── experiments/
│   ├── initial/
│   ├── calibration/
│   ├── online_estimation/
│   ├── warmup_analysis/
│   ├── matched_far/
│   ├── sensitivity/
│   ├── diagnostics/
│   └── visualization/
├── results/
│   ├── initial/
│   ├── calibration/
│   ├── online_estimation/
│   ├── warmup_analysis/
│   ├── matched_far/
│   ├── sensitivity/
│   └── diagnostics/
├── reports/
├── generate_experimental_dataset.py
├── calibrate_matched_far.py
├── project_paths.py
├── requirements.txt
├── requirements-lock.txt
├── PROJECT_CONTEXT.md
├── MATCHED_FAR_EXPERIMENT.md
└── README.md
```

`project_paths.py` centralizes dataset and result locations so that experiment scripts do not depend on the current working directory for their output paths.

## 8. Installation and Reproducibility

### Requirements

The current recorded experimental environment uses:

- Python 3.14.4
- NumPy 2.5.5
- Pandas 3.1.2
- River 0.26.1
- Matplotlib 3.11.2
- SciPy 1.18.1

The exact dependency versions are recorded in `requirements-lock.txt`.

### Clone the repository

```bash
git clone https://github.com/kiarashshams/SensorDrift.git
cd SensorDrift
```

### Create and activate a virtual environment

On Linux or WSL:

```bash
python -m venv .venv
source .venv/bin/activate
```

### Install dependencies

For the recorded dependency versions:

```bash
python -m pip install -r requirements-lock.txt
```

Alternatively, install the main dependencies:

```bash
python -m pip install -r requirements.txt
```

### Run experiment scripts

Run scripts from the repository root using Python module execution where applicable.

For example:

```bash
python -m experiments.matched_far.validate_adwin_matched_far
```

The Matched-FAR workflow has dependencies between scripts and generated CSV files. Follow the execution order documented in `MATCHED_FAR_EXPERIMENT.md`; do not run dependent scripts without their required inputs.

Existing result files are preserved in `results/`. Reproducing an experiment may overwrite outputs if the corresponding script uses the same output filenames. Review the script and back up results before rerunning it.

## 9. Current Status and Next Steps

### Completed or investigated

- Initial synthetic detector comparisons.
- ADWIN clock comparison.
- Warm-up estimator evaluation.
- Warm-up contamination evaluation.
- Online contaminated detection experiments.
- Online contamination sensitivity experiments.
- Matched-FAR calibration and extended exploratory validation.
- Transformation-scale diagnostic.
- Initial Stack4Things / Lightning-rod architecture and WAMP investigation.
- Repository organization and centralized path configuration.

### Next research steps

1. Conduct a controlled Fixed-scale versus Estimated-scale experiment.
2. Further investigate online baseline and noise estimation.
3. Examine downward drift using independent noise realizations or a clearly identified symmetry experiment.
4. Continue fair comparisons with Page-Hinkley and KS-based methods.
5. Investigate online normalization and scale-dependent thresholds.
6. Connect the synthetic experiments to public wearable-sensor datasets such as SisFall and UP-Fall.
7. Define controlled sensor-drift injection and distinguish it from natural activity changes.
8. Evaluate downstream effects on activity or fall-detection performance.
9. Complete and document a reproducible sensor-data forwarding path in Stack4Things.
10. Freeze the experimental protocol before using the reserved final-test seeds.

## 10. Limitations

- Current detector experiments are primarily based on synthetic sensor data.
- Synthetic scenarios do not capture all complexities of real wearable-sensor activity.
- Matched-FAR validation does not establish stable 5% FAR across all conditions.
- The extended 600-seed validation is exploratory because additional seeds were selected after inspecting the initial validation.
- The final independent test has not been run.
- The transformation diagnostic supports a hypothesis but does not prove causality.
- The KS detector uses window-based evaluation and has a different detection granularity.
- ADWIN computational overhead at `clock = 1` has not been benchmarked.
- A complete operational sensor-to-Conductor telemetry path has not yet been demonstrated.

## 11. References and License

Relevant project documentation and experiment details:

- `PROJECT_CONTEXT.md` — project history, experimental status, and working principles.
- `MATCHED_FAR_EXPERIMENT.md` — Matched-FAR methodology, validation results, and limitations.

The repository license has not yet been specified. No license is currently declared.
