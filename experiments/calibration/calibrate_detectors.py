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

OUTPUT_DIR = CALIBRATION_RESULTS_DIR / "detector_calibration_100seeds"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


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

    # Mean number of alarms per 100,000 samples
    summary["alarms_per_100k_samples"] = (
        summary["total_alarms"]
        / summary["runs"]
    )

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