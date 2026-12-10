import numpy as np
import pandas as pd

from pathlib import Path
from river.drift import ADWIN

from project_paths import INITIAL_RESULTS_DIR
from generate_experimental_dataset import (
    generate_dataset,
    BASELINE,
    CHANGE_POINT,
)

SEEDS = [1000, 1001, 1002, 1003, 1004,
         1005, 1006, 1007, 1008, 1009]

DELTA = 0.002
CLOCKS = [1, 32]

OUTPUT_DIR = INITIAL_RESULTS_DIR / "clock_comparison"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_scenarios(df):
    return {
        "normal": {
            "data": df["normal"].to_numpy(),
            "change_point": None,
            "transform": "raw",
        },
        "sudden_offset": {
            "data": df["sudden_offset"].to_numpy(),
            "change_point": CHANGE_POINT + 1,
            "transform": "raw",
        },
        "gradual_drift": {
            "data": df["gradual_drift"].to_numpy(),
            "change_point": CHANGE_POINT + 1,
            "transform": "raw",
        },
        "increased_variance": {
            "data": (
                (df["increased_variance"].to_numpy() - BASELINE) ** 2
                / (0.12 ** 2)
            ),
            "change_point": CHANGE_POINT + 1,
            "transform": "squared_deviation",
        },
        "normal_variance_control": {
            "data": (
                (df["normal"].to_numpy() - BASELINE) ** 2
                / (0.12 ** 2)
            ),
            "change_point": None,
            "transform": "squared_deviation",
        },
    }


def evaluate(values, clock, change_point):
    detector = ADWIN(delta=DELTA, clock=clock)

    alarms = []

    for index, value in enumerate(values, start=1):
        detector.update(float(value))

        if detector.drift_detected:
            alarms.append(index)

    if change_point is None:
        false_alarms = len(alarms)
        detected = None
        delay = None
        exposure = len(values)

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
            if valid_alarms else None
        )

        exposure = change_point - 1

    return {
        "detected": detected,
        "detection_delay": delay,
        "false_alarms": false_alarms,
        "false_alarms_per_1000": (
            false_alarms / exposure * 1000
        ),
        "all_alarms": alarms,
    }


def main():
    detailed_results = []

    for seed in SEEDS:
        df = generate_dataset(seed)
        scenarios = get_scenarios(df)

        for scenario_name, scenario in scenarios.items():
            for clock in CLOCKS:
                result = evaluate(
                    scenario["data"],
                    clock,
                    scenario["change_point"],
                )

                detailed_results.append({
                    "seed": seed,
                    "scenario": scenario_name,
                    "clock": clock,
                    "delta": DELTA,
                    "detected": result["detected"],
                    "detection_delay": result["detection_delay"],
                    "false_alarms": result["false_alarms"],
                    "false_alarms_per_1000":
                        result["false_alarms_per_1000"],
                    "all_alarms": str(result["all_alarms"]),
                })

    detailed = pd.DataFrame(detailed_results)

    detailed.to_csv(
        OUTPUT_DIR / "clock_detailed_results.csv",
        index=False,
    )

    summary = (
        detailed.groupby(["scenario", "clock"])
        .agg(
            runs=("seed", "count"),
            detection_rate=("detected", "mean"),
            mean_delay=("detection_delay", "mean"),
            delay_std=("detection_delay", "std"),
            total_false_alarms=("false_alarms", "sum"),
            mean_false_alarms_per_1000=(
                "false_alarms_per_1000", "mean"
            ),
        )
        .reset_index()
    )

    summary["detection_rate"] *= 100

    summary.to_csv(
        OUTPUT_DIR / "clock_summary.csv",
        index=False,
    )

    print("\n=== ADWIN CLOCK COMPARISON ===")
    print(f"Seeds: {SEEDS}")
    print(f"Delta: {DELTA}")
    print(f"Clocks: {CLOCKS}")

    print("\n=== SUMMARY ===")
    print(summary.to_string(index=False))

    print("\nFiles saved in:", OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()