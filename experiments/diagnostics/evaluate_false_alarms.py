import numpy as np
import pandas as pd

from pathlib import Path
from river.drift import ADWIN, PageHinkley

from project_paths import DIAGNOSTICS_RESULTS_DIR


# Independent pilot seeds
SEEDS = list(range(3000, 3010))

# Pilot configuration
STREAM_LENGTH = 100_000

BASELINE = 24.0
NOISE_STD = 0.12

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

OUTPUT_DIR = DIAGNOSTICS_RESULTS_DIR / "false_alarm_evaluation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def create_detector(name, scenario_type):

    if name == "ADWIN":
        return ADWIN(
            delta=ADWIN_DELTA,
            clock=ADWIN_CLOCK,
        )

    if name == "Page-Hinkley":
        config = PH_RAW if scenario_type == "raw" else PH_VARIANCE
        return PageHinkley(**config)

    raise ValueError(f"Unknown detector: {name}")


def evaluate_stream(values, detector_name, scenario_type, seed):

    detector = create_detector(detector_name, scenario_type)

    alarm_samples = []

    for index, value in enumerate(values, start=1):

        detector.update(float(value))

        if detector.drift_detected:
            alarm_samples.append(index)

    intervals = [
        alarm_samples[i] - alarm_samples[i - 1]
        for i in range(1, len(alarm_samples))
    ]

    first_alarm = (
        alarm_samples[0]
        if alarm_samples
        else None
    )

    return {
        "seed": seed,
        "stream_type": scenario_type,
        "detector": detector_name,
        "stream_length": len(values),

        "first_alarm_sample": first_alarm,
        "alarm_observed": first_alarm is not None,

        "total_false_alarms": len(alarm_samples),

        "alarm_samples": str(alarm_samples),
        "inter_alarm_intervals": str(intervals),

        "censored_run_length": (
            first_alarm
            if first_alarm is not None
            else len(values)
        ),
    }


def main():

    records = []

    for seed in SEEDS:

        print(f"Running seed {seed}...")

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

            for detector_name in ["ADWIN", "Page-Hinkley"]:

                result = evaluate_stream(
                    values,
                    detector_name,
                    scenario_type,
                    seed,
                )

                records.append(result)

                print(
                    f"  {scenario_type} | "
                    f"{detector_name} | "
                    f"alarms={result['total_false_alarms']} | "
                    f"first={result['first_alarm_sample']} | "
                    f"intervals={result['inter_alarm_intervals']}"
                )

    detailed = pd.DataFrame(records)

    output_path = (
        OUTPUT_DIR / "false_alarm_pilot_detailed_results.csv"
    )

    detailed.to_csv(output_path, index=False)

    print("\n========== FALSE ALARM PILOT ==========")
    print(
        detailed[
            [
                "seed",
                "stream_type",
                "detector",
                "first_alarm_sample",
                "total_false_alarms",
                "alarm_samples",
                "inter_alarm_intervals",
            ]
        ].to_string(index=False)
    )

    print("\nResults saved to:", output_path.resolve())


if __name__ == "__main__":
    main()