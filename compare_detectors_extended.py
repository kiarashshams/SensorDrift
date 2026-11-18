from pathlib import Path

import numpy as np
import pandas as pd
from river import drift

from generate_experimental_dataset import generate_dataset


SEEDS = [42, 100, 200, 300, 400]
PH_THRESHOLDS = [5, 10, 20, 30, 50, 75, 100]
PH_MODES = ["both", "up"]

BASELINE = 24.0
NOISE_STD = 0.12
CHANGE_POINT = 126

OUTPUT_DIR = (
    Path(__file__).resolve().parent
    / "detector_comparison_extended"
)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_scenarios(df):
    variance_signal = (
        (df["increased_variance"].to_numpy() - BASELINE) ** 2
        / NOISE_STD ** 2
    )

    normal_variance_signal = (
        (df["normal"].to_numpy() - BASELINE) ** 2
        / NOISE_STD ** 2
    )

    return {
        "normal": {
            "values": df["normal"].to_numpy(),
            "change_point": None,
        },
        "sudden_offset": {
            "values": df["sudden_offset"].to_numpy(),
            "change_point": CHANGE_POINT,
        },
        "gradual_drift": {
            "values": df["gradual_drift"].to_numpy(),
            "change_point": CHANGE_POINT,
        },
        "increased_variance": {
            "values": variance_signal,
            "change_point": CHANGE_POINT,
        },
        "normal_variance_control": {
            "values": normal_variance_signal,
            "change_point": None,
        },
    }


def evaluate_detector(values, detector, change_point):
    detections = []

    for index, value in enumerate(values, start=1):
        detector.update(float(value))

        if detector.drift_detected:
            detections.append(index)

    false_alarms = (
        len(detections)
        if change_point is None
        else sum(sample < change_point for sample in detections)
    )

    if change_point is None:
        return {
            "detected": np.nan,
            "detection_sample": np.nan,
            "detection_delay": np.nan,
            "false_alarm_count": false_alarms,
            "false_alarm": false_alarms > 0,
        }

    valid_detections = [
        sample for sample in detections
        if sample >= change_point
    ]

    detection_sample = (
        valid_detections[0]
        if valid_detections
        else np.nan
    )

    delay = (
        detection_sample - change_point
        if not pd.isna(detection_sample)
        else np.nan
    )

    return {
        "detected": not pd.isna(detection_sample),
        "detection_sample": detection_sample,
        "detection_delay": delay,
        "false_alarm_count": false_alarms,
        "false_alarm": false_alarms > 0,
    }


def create_adwin():
    return drift.ADWIN(
        delta=0.002,
        clock=1,
    )


def create_page_hinkley(threshold, mode):
    return drift.PageHinkley(
        min_instances=30,
        delta=0.005,
        threshold=threshold,
        alpha=0.9999,
        mode=mode,
    )


def main():
    results = []

    for seed in SEEDS:
        print(f"\nRunning seed {seed}...")

        df = generate_dataset(seed)
        scenarios = get_scenarios(df)

        for scenario_name, scenario in scenarios.items():
            values = scenario["values"]
            change_point = scenario["change_point"]

            adwin_result = evaluate_detector(
                values,
                create_adwin(),
                change_point,
            )

            results.append({
                "seed": seed,
                "scenario": scenario_name,
                "detector": "ADWIN",
                "mode": "N/A",
                "threshold": np.nan,
                "parameter": "delta=0.002, clock=1",
                **adwin_result,
            })

            for mode in PH_MODES:
                for threshold in PH_THRESHOLDS:
                    ph_result = evaluate_detector(
                        values,
                        create_page_hinkley(threshold, mode),
                        change_point,
                    )

                    results.append({
                        "seed": seed,
                        "scenario": scenario_name,
                        "detector": "Page-Hinkley",
                        "mode": mode,
                        "threshold": threshold,
                        "parameter": (
                            f"mode={mode}, threshold={threshold}"
                        ),
                        **ph_result,
                    })

    results_df = pd.DataFrame(results)

    results_path = OUTPUT_DIR / "extended_tuning_results.csv"
    results_df.to_csv(results_path, index=False)

    summary = (
        results_df
        .groupby(
            [
                "scenario",
                "detector",
                "mode",
                "threshold",
                "parameter",
            ],
            dropna=False,
        )
        .agg(
            experiments=("seed", "count"),
            detection_rate=("detected", "mean"),
            mean_delay=("detection_delay", "mean"),
            delay_std=("detection_delay", "std"),
            total_false_alarms=("false_alarm_count", "sum"),
            false_alarm_run_rate=("false_alarm", "mean"),
        )
        .reset_index()
    )

    summary_path = OUTPUT_DIR / "extended_tuning_summary.csv"
    summary.to_csv(summary_path, index=False)

    print("\n" + "=" * 85)
    print("EXTENDED DETECTOR COMPARISON - TUNING RESULTS")
    print("=" * 85)

    print(
        summary.to_string(
            index=False,
            float_format=lambda x: f"{x:.3f}",
        )
    )

    print("\nDetailed results:", results_path)
    print("Summary results:", summary_path)


if __name__ == "__main__":
    main()
