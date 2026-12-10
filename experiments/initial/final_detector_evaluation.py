import numpy as np
import pandas as pd

from pathlib import Path
from river.drift import ADWIN, PageHinkley

from project_paths import INITIAL_RESULTS_DIR

from generate_experimental_dataset import (
    generate_dataset,
    BASELINE,
    CHANGE_POINT,
)

# Independent evaluation seeds
SEEDS = list(range(2000, 2010))

# ADWIN configuration
ADWIN_DELTA = 0.002
ADWIN_CLOCK = 1

# Page-Hinkley configurations
PH_RAW = {
    "min_instances": 30,
    "delta": 0.005,
    "threshold": 5,
    "alpha": 0.9999,
    "mode": "both",
}

PH_VARIANCE = {
    "min_instances": 30,
    "delta": 0.005,
    "threshold": 75,
    "alpha": 0.9999,
    "mode": "up",
}

OUTPUT_DIR = INITIAL_RESULTS_DIR / "final_evaluation"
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


def create_detector(detector_name, scenario_type):
    if detector_name == "ADWIN":
        return ADWIN(
            delta=ADWIN_DELTA,
            clock=ADWIN_CLOCK,
        )

    if detector_name == "Page-Hinkley":
        config = (
            PH_RAW
            if scenario_type == "raw"
            else PH_VARIANCE
        )

        return PageHinkley(**config)

    raise ValueError(f"Unknown detector: {detector_name}")


def evaluate_detector(values, detector_name, scenario_type,
                      change_point):

    detector = create_detector(detector_name, scenario_type)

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

        exposure = change_point - 1
        post_change_alarms = len(valid_alarms)

    return {
        "detected": detected,
        "detection_delay": delay,
        "false_alarms": false_alarms,
        "false_alarms_per_1000": (
            false_alarms / exposure * 1000
        ),
        "post_change_alarms": post_change_alarms,
        "all_alarms": alarms,
    }


def main():
    records = []

    for seed in SEEDS:
        print(f"Running seed {seed}...")

        df = generate_dataset(seed)
        scenarios = get_scenarios(df)

        for scenario_name, scenario in scenarios.items():

            for detector_name in ["ADWIN", "Page-Hinkley"]:

                result = evaluate_detector(
                    scenario["data"],
                    detector_name,
                    scenario["type"],
                    scenario["change_point"],
                )

                records.append({
                    "seed": seed,
                    "scenario": scenario_name,
                    "detector": detector_name,
                    "detected": result["detected"],
                    "detection_delay": result["detection_delay"],
                    "false_alarms": result["false_alarms"],
                    "false_alarms_per_1000":
                        result["false_alarms_per_1000"],
                    "post_change_alarms":
                        result["post_change_alarms"],
                    "all_alarms": str(result["all_alarms"]),
                })

    detailed = pd.DataFrame(records)

    detailed.to_csv(
        OUTPUT_DIR / "final_detailed_results.csv",
        index=False,
    )

    summary = (
        detailed.groupby(["scenario", "detector"])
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
        OUTPUT_DIR / "final_summary.csv",
        index=False,
    )

    print("\n========== FINAL DETECTOR EVALUATION ==========")
    print(f"Seeds: {SEEDS}")
    print(f"ADWIN: delta={ADWIN_DELTA}, clock={ADWIN_CLOCK}")
    print(f"Page-Hinkley raw: {PH_RAW}")
    print(f"Page-Hinkley variance: {PH_VARIANCE}")

    print("\n========== SUMMARY ==========")
    print(summary.to_string(index=False))

    print("\nResults saved in:", OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()