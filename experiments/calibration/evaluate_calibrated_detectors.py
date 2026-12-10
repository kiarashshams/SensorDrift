import numpy as np
import pandas as pd

from pathlib import Path
from river.drift import ADWIN, PageHinkley

from generate_experimental_dataset import (
    generate_dataset,
    N,
    BASELINE,
    CHANGE_POINT,
)

SEEDS = list(range(4100, 4150))

NOISE_STD = 0.12
POST_CHANGE_HORIZON = N - CHANGE_POINT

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

OUTPUT_DIR = CALIBRATION_RESULTS_DIR / "calibrated_detector_evaluation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def build_detector(detector_name, scenario_type, parameter_value):
    if detector_name == "ADWIN":
        return ADWIN(
            delta=parameter_value,
            clock=ADWIN_CLOCK,
        )

    if detector_name == "Page-Hinkley":
        mode = "both" if scenario_type == "raw" else "up"

        return PageHinkley(
            **PH_COMMON,
            threshold=parameter_value,
            mode=mode,
        )

    raise ValueError(f"Unknown detector: {detector_name}")


def evaluate_stream(
    values,
    detector_name,
    scenario_type,
    scenario,
    parameter_name,
    parameter_value,
    seed,
):
    detector = build_detector(
        detector_name,
        scenario_type,
        parameter_value,
    )

    alarm_samples = []

    for sample_index, value in enumerate(values, start=1):
        detector.update(float(value))

        if detector.drift_detected:
            alarm_samples.append(sample_index)

    change_sample = CHANGE_POINT + 1

    pre_change_alarms = [
        sample for sample in alarm_samples
        if sample < change_sample
    ]

    post_change_alarms = [
        sample for sample in alarm_samples
        if sample >= change_sample
    ]

    first_pre_change_alarm = (
        pre_change_alarms[0]
        if pre_change_alarms else None
    )

    first_post_change_alarm = (
        post_change_alarms[0]
        if post_change_alarms else None
    )

    detected = (
        first_pre_change_alarm is None
        and first_post_change_alarm is not None
    )

    detection_delay = (
        first_post_change_alarm - change_sample
        if detected else None
    )

    restricted_delay = (
        detection_delay
        if detected else POST_CHANGE_HORIZON
    )

    return {
        "seed": seed,
        "scenario": scenario,
        "stream_type": scenario_type,
        "detector": detector_name,
        "parameter": parameter_name,
        "parameter_value": parameter_value,
        "stream_length": len(values),
        "change_sample": change_sample,
        "post_change_horizon": POST_CHANGE_HORIZON,
        "first_pre_change_alarm": first_pre_change_alarm,
        "first_post_change_alarm": first_post_change_alarm,
        "pre_change_false_alarms": len(pre_change_alarms),
        "post_change_alarms": len(post_change_alarms),
        "total_alarms": len(alarm_samples),
        "detected": detected,
        "detection_delay": detection_delay,
        "restricted_delay": restricted_delay,
    }


def get_streams(df):
    normal = df["normal"].to_numpy()

    increased_variance = (
        df["increased_variance"].to_numpy()
    )

    increased_variance_transformed = (
        (increased_variance - BASELINE) ** 2
        / NOISE_STD ** 2
    )

    return {
        ("sudden_offset", "raw"):
            df["sudden_offset"].to_numpy(),

        ("gradual_drift", "raw"):
            df["gradual_drift"].to_numpy(),

        ("increased_variance", "raw"):
            increased_variance,

        ("increased_variance", "variance"):
            increased_variance_transformed,
    }


def main():
    records = []

    configurations = (
        len(ADWIN_DELTAS) + len(PH_THRESHOLDS)
    )

    total_tests = (
        len(SEEDS) * 4 * configurations
    )

    completed = 0

    for seed in SEEDS:
        print(f"\nGenerating dataset for seed {seed}...")

        df = generate_dataset(seed)
        streams = get_streams(df)

        for (scenario, scenario_type), values in streams.items():

            for delta in ADWIN_DELTAS:
                result = evaluate_stream(
                    values=values,
                    detector_name="ADWIN",
                    scenario_type=scenario_type,
                    scenario=scenario,
                    parameter_name="delta",
                    parameter_value=delta,
                    seed=seed,
                )

                records.append(result)
                completed += 1

                print(
                    f"[{completed}/{total_tests}] "
                    f"ADWIN | {scenario} | {scenario_type} | "
                    f"delta={delta} | "
                    f"detected={result['detected']} | "
                    f"pre_FA={result['pre_change_false_alarms']}"
                )

            for threshold in PH_THRESHOLDS:
                result = evaluate_stream(
                    values=values,
                    detector_name="Page-Hinkley",
                    scenario_type=scenario_type,
                    scenario=scenario,
                    parameter_name="threshold",
                    parameter_value=threshold,
                    seed=seed,
                )

                records.append(result)
                completed += 1

                print(
                    f"[{completed}/{total_tests}] "
                    f"Page-Hinkley | {scenario} | {scenario_type} | "
                    f"threshold={threshold} | "
                    f"detected={result['detected']} | "
                    f"pre_FA={result['pre_change_false_alarms']}"
                )

    detailed = pd.DataFrame(records)

    detailed_path = (
        OUTPUT_DIR / "drift_evaluation_detailed.csv"
    )
    detailed.to_csv(detailed_path, index=False)

    summary = (
        detailed
        .groupby(
            [
                "scenario",
                "stream_type",
                "detector",
                "parameter",
                "parameter_value",
            ],
            as_index=False,
        )
        .agg(
            runs=("seed", "count"),
            detected_runs=("detected", "sum"),
            mean_pre_change_false_alarms=(
                "pre_change_false_alarms", "mean"
            ),
            total_pre_change_false_alarms=(
                "pre_change_false_alarms", "sum"
            ),
            mean_post_change_alarms=(
                "post_change_alarms", "mean"
            ),
            mean_detection_delay=(
                "detection_delay", "mean"
            ),
            mean_restricted_delay=(
                "restricted_delay", "mean"
            ),
            total_alarms=("total_alarms", "sum"),
        )
    )

    summary["detection_rate"] = (
        summary["detected_runs"] / summary["runs"]
    )

    summary["missed_runs"] = (
        summary["runs"] - summary["detected_runs"]
    )

    summary_path = (
        OUTPUT_DIR / "drift_evaluation_summary.csv"
    )
    summary.to_csv(summary_path, index=False)

    print("\n========== DRIFT EVALUATION SUMMARY ==========")
    print(summary.to_string(index=False))

    print("\nDetailed results:", detailed_path.resolve())
    print("Summary results:", summary_path.resolve())


if __name__ == "__main__":
    main()
