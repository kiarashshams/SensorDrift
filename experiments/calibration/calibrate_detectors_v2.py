import numpy as np
import pandas as pd

from pathlib import Path
from river.drift import ADWIN, PageHinkley


# Independent calibration seeds
SEEDS = list(range(3100, 3200))

STREAM_LENGTH = 100_000

BASELINE = 24.0
NOISE_STD = 0.12

ADWIN_DELTAS = [
    0.0001, 0.0005, 0.001,
    0.002, 0.005, 0.01,
]

PH_THRESHOLDS = [
    5, 10, 20, 30, 50, 75, 100,
    150, 200, 300, 500, 750, 1000, 1500,
]

ADWIN_CLOCK = 1

PH_COMMON = {
    "min_instances": 30,
    "delta": 0.005,
    "alpha": 0.9999,
}

from project_paths import CALIBRATION_RESULTS_DIR

OUTPUT_DIR = CALIBRATION_RESULTS_DIR / "detector_calibration_v2"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)



def wilson_ci(successes, trials, z=1.959963984540054):
    """Return the two-sided 95% Wilson confidence interval."""
    if trials == 0:
        return np.nan, np.nan

    p = successes / trials
    denominator = 1 + z**2 / trials
    center = (p + z**2 / (2 * trials)) / denominator
    margin = (
        z * np.sqrt(
            p * (1 - p) / trials
            + z**2 / (4 * trials**2)
        ) / denominator
    )

    return center - margin, center + margin


def bootstrap_rmst_ci(values, n_bootstrap=10000, seed=20261207):
    """Bootstrap CI for RMST using independent stream-level observations."""
    values = np.asarray(values, dtype=float)

    if values.size == 0:
        return np.nan, np.nan

    rng = np.random.default_rng(seed)
    n = len(values)
    estimates = np.empty(n_bootstrap)

    for i in range(n_bootstrap):
        sample = rng.choice(values, size=n, replace=True)
        estimates[i] = np.mean(sample)

    return tuple(np.quantile(estimates, [0.025, 0.975]))

def evaluate_stream(
    values,
    detector_name,
    scenario_type,
    parameter_name,
    parameter_value,
    seed,
):

    if detector_name == "ADWIN":

        detector = ADWIN(
            delta=parameter_value,
            clock=ADWIN_CLOCK,
        )

    elif detector_name == "Page-Hinkley":

        mode = "both" if scenario_type == "raw" else "up"

        detector = PageHinkley(
            **PH_COMMON,
            threshold=parameter_value,
            mode=mode,
        )

    else:
        raise ValueError(f"Unknown detector: {detector_name}")

    alarm_samples = []

    for index, value in enumerate(values, start=1):

        detector.update(float(value))

        if detector.drift_detected:
            alarm_samples.append(index)

    first_alarm = (
        alarm_samples[0]
        if alarm_samples
        else None
    )

    alarm_observed = first_alarm is not None

    # Restricted observation time:
    # First alarm time, or stream end if no alarm occurs.
    censored_run_length = (
        first_alarm
        if alarm_observed
        else len(values)
    )

    return {
        "seed": seed,
        "stream_type": scenario_type,
        "detector": detector_name,
        "parameter": parameter_name,
        "parameter_value": parameter_value,

        "stream_length": len(values),

        "first_alarm_sample": first_alarm,
        "alarm_observed": alarm_observed,

        "total_false_alarms": len(alarm_samples),

        "censored_run_length": censored_run_length,
    }


def main():

    records = []

    total_configs = (
        len(SEEDS)
        * 2
        * (len(ADWIN_DELTAS) + len(PH_THRESHOLDS))
    )

    completed = 0

    for seed in SEEDS:

        print(f"\nGenerating streams for seed {seed}...")

        rng = np.random.default_rng(seed)

        normal = (
            BASELINE
            + rng.normal(0, NOISE_STD, STREAM_LENGTH)
        )

        normal_variance = (
            (normal - BASELINE) ** 2
            / (NOISE_STD ** 2)
        )

        streams = {
            "raw": normal,
            "variance": normal_variance,
        }

        for scenario_type, values in streams.items():

            # ADWIN calibration
            for delta in ADWIN_DELTAS:

                result = evaluate_stream(
                    values,
                    "ADWIN",
                    scenario_type,
                    "delta",
                    delta,
                    seed,
                )

                records.append(result)
                completed += 1

                print(
                    f"[{completed}/{total_configs}] "
                    f"ADWIN | {scenario_type} | "
                    f"delta={delta} | "
                    f"alarms={result['total_false_alarms']}"
                )

            # Page-Hinkley calibration
            for threshold in PH_THRESHOLDS:

                result = evaluate_stream(
                    values,
                    "Page-Hinkley",
                    scenario_type,
                    "threshold",
                    threshold,
                    seed,
                )

                records.append(result)
                completed += 1

                print(
                    f"[{completed}/{total_configs}] "
                    f"Page-Hinkley | {scenario_type} | "
                    f"threshold={threshold} | "
                    f"alarms={result['total_false_alarms']}"
                )

    # Save detailed results
    detailed = pd.DataFrame(records)

    detailed_path = (
        OUTPUT_DIR / "calibration_detailed_results.csv"
    )

    detailed.to_csv(detailed_path, index=False)

    # Aggregate results
    summary = (
        detailed
        .groupby(
            [
                "stream_type",
                "detector",
                "parameter",
                "parameter_value",
            ],
            as_index=False,
        )
        .agg(
            runs=("seed", "count"),

            runs_with_alarm=("alarm_observed", "sum"),

            mean_total_alarms=("total_false_alarms", "mean"),

            total_alarms=("total_false_alarms", "sum"),

            mean_censored_run_length=(
                "censored_run_length",
                "mean",
            ),

            mean_first_alarm_among_detected=(
                "first_alarm_sample",
                "mean",
            ),
        )
    )

    # Probability of at least one false alarm
    summary["alarm_probability"] = (
        summary["runs_with_alarm"]
        / summary["runs"]
    )

    # Recurrent alarm rate per 100,000 observed samples
    summary["alarms_per_100k_samples"] = (
        summary["total_alarms"]
        / (summary["runs"] * STREAM_LENGTH)
        * 100_000
    )

    # Wilson 95% confidence intervals for alarm probability
    wilson_bounds = summary.apply(
        lambda row: wilson_ci(
            int(row["runs_with_alarm"]),
            int(row["runs"]),
        ),
        axis=1,
    )

    summary["alarm_probability_ci_lower"] = [
        bounds[0] for bounds in wilson_bounds
    ]
    summary["alarm_probability_ci_upper"] = [
        bounds[1] for bounds in wilson_bounds
    ]

    # Bootstrap 95% confidence intervals for RMST
    rmst_bounds = []

    for group_index, row in summary.iterrows():
        mask = (
            (detailed["stream_type"] == row["stream_type"])
            & (detailed["detector"] == row["detector"])
            & (detailed["parameter"] == row["parameter"])
            & (detailed["parameter_value"] == row["parameter_value"])
        )

        stream_times = detailed.loc[
            mask, "censored_run_length"
        ].to_numpy()

        rmst_bounds.append(
            bootstrap_rmst_ci(
                stream_times,
                n_bootstrap=10000,
                seed=20261207 + group_index,
            )
        )

    summary["rmst_ci_lower"] = [
        bounds[0] for bounds in rmst_bounds
    ]
    summary["rmst_ci_upper"] = [
        bounds[1] for bounds in rmst_bounds
    ]

    # Save summary
    summary_path = (
        OUTPUT_DIR / "calibration_summary.csv"
    )

    summary.to_csv(summary_path, index=False)

    print("\n========== CALIBRATION SUMMARY ==========")

    print(
        summary.to_string(index=False)
    )

    print("\nDetailed results:", detailed_path.resolve())
    print("Summary results:", summary_path.resolve())


if __name__ == "__main__":
    main()