import numpy as np
import pandas as pd

from pathlib import Path
from scipy.stats import ks_2samp

from project_paths import INITIAL_RESULTS_DIR

from generate_experimental_dataset import (
    generate_dataset,
    BASELINE,
    CHANGE_POINT,
)

# Independent evaluation seeds
SEEDS = list(range(2000, 2010))

# KS Test configuration
WINDOW_SIZE = 30
SIGNIFICANCE_LEVEL = 0.01

OUTPUT_DIR = INITIAL_RESULTS_DIR / "ks_comparison"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_scenarios(df):
    sudden = df["sudden_offset"].to_numpy()

    return {
        "normal": {
            "data": df["normal"].to_numpy(),
            "change_point": None,
            "type": "raw",
        },
        "sudden_offset": {
            "data": sudden,
            "change_point": CHANGE_POINT + 1,
            "type": "raw",
        },
        "gradual_drift": {
            "data": df["gradual_drift"].to_numpy(),
            "change_point": CHANGE_POINT + 1,
            "type": "raw",
        },
        "downward_drift": {
            "data": 2 * BASELINE - sudden,
            "change_point": CHANGE_POINT + 1,
            "type": "raw",
        },
        "increased_variance": {
            "data": (
                (df["increased_variance"].to_numpy() - BASELINE) ** 2
                / (0.12 ** 2)
            ),
            "change_point": CHANGE_POINT + 1,
            "type": "variance",
        },
        "normal_variance_control": {
            "data": (
                (df["normal"].to_numpy() - BASELINE) ** 2
                / (0.12 ** 2)
            ),
            "change_point": None,
            "type": "variance",
        },
    }


def evaluate_ks(values, change_point):
    alarms = []
    window_results = []

    # Compare consecutive, non-overlapping windows.
    for start in range(
        0,
        len(values) - 2 * WINDOW_SIZE + 1,
        WINDOW_SIZE,
    ):
        reference = values[start:start + WINDOW_SIZE]

        test_start = start + WINDOW_SIZE
        test = values[test_start:test_start + WINDOW_SIZE]

        statistic, p_value = ks_2samp(
            reference,
            test,
            alternative="two-sided",
            method="auto",
        )

        detection_sample = test_start + WINDOW_SIZE

        is_alarm = p_value < SIGNIFICANCE_LEVEL

        if is_alarm:
            alarms.append(detection_sample)

        window_results.append({
            "reference_start": start + 1,
            "reference_end": start + WINDOW_SIZE,
            "test_start": test_start + 1,
            "test_end": test_start + WINDOW_SIZE,
            "ks_statistic": statistic,
            "p_value": p_value,
            "alarm": is_alarm,
        })

    if change_point is None:
        detected = None
        delay = None

        false_alarms = len(alarms)

        evaluated_samples = sum(
            item["test_end"] for item in []
        )

        evaluated_samples = (
            len(window_results) * WINDOW_SIZE
        )

        post_change_alarms = None

    else:
        false_alarms = sum(
            alarm < change_point for alarm in alarms
        )

        valid_alarms = [
            alarm for alarm in alarms
            if alarm >= change_point
        ]

        detected = bool(valid_alarms)

        delay = (
            valid_alarms[0] - change_point
            if valid_alarms
            else None
        )

        evaluated_samples = sum(
            WINDOW_SIZE
            for item in window_results
            if item["test_end"] < change_point
        )

        post_change_alarms = len(valid_alarms)

    false_alarms_per_1000 = (
        false_alarms / evaluated_samples * 1000
        if evaluated_samples > 0
        else 0.0
    )

    return {
        "detected": detected,
        "detection_delay": delay,
        "false_alarms": false_alarms,
        "false_alarms_per_1000": false_alarms_per_1000,
        "post_change_alarms": post_change_alarms,
        "all_alarms": alarms,
        "window_results": window_results,
    }


def main():
    detailed_records = []
    window_records = []

    for seed in SEEDS:
        print(f"Running seed {seed}...")

        df = generate_dataset(seed)
        scenarios = get_scenarios(df)

        for scenario_name, scenario in scenarios.items():

            result = evaluate_ks(
                scenario["data"],
                scenario["change_point"],
            )

            detailed_records.append({
                "seed": seed,
                "scenario": scenario_name,
                "detected": result["detected"],
                "detection_delay": result["detection_delay"],
                "false_alarms": result["false_alarms"],
                "false_alarms_per_1000":
                    result["false_alarms_per_1000"],
                "post_change_alarms":
                    result["post_change_alarms"],
                "all_alarms": str(result["all_alarms"]),
            })

            for window in result["window_results"]:
                window_records.append({
                    "seed": seed,
                    "scenario": scenario_name,
                    **window,
                })

    detailed = pd.DataFrame(detailed_records)
    windows = pd.DataFrame(window_records)

    detailed.to_csv(
        OUTPUT_DIR / "ks_detailed_results.csv",
        index=False,
    )

    windows.to_csv(
        OUTPUT_DIR / "ks_window_results.csv",
        index=False,
    )

    summary = (
        detailed.groupby("scenario")
        .agg(
            runs=("seed", "count"),
            detection_rate=("detected", "mean"),
            mean_delay=("detection_delay", "mean"),
            delay_std=("detection_delay", "std"),
            total_false_alarms=("false_alarms", "sum"),
            mean_false_alarms_per_1000=(
                "false_alarms_per_1000", "mean"
            ),
            mean_post_change_alarms=(
                "post_change_alarms", "mean"
            ),
        )
        .reset_index()
    )

    summary["detection_rate"] *= 100

    summary.to_csv(
        OUTPUT_DIR / "ks_summary.csv",
        index=False,
    )

    print("\n========== KS TEST EVALUATION ==========")
    print(f"Seeds: {SEEDS}")
    print(f"Window size: {WINDOW_SIZE}")
    print(f"Significance level: {SIGNIFICANCE_LEVEL}")

    print("\n========== SUMMARY ==========")
    print(summary.to_string(index=False))

    print("\nResults saved in:", OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()