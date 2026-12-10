import numpy as np
import pandas as pd
from pathlib import Path
from river.drift import ADWIN, PageHinkley

from project_paths import CALIBRATION_RESULTS_DIR

CALIBRATION_SEEDS = range(6000, 6100)
VALIDATION_SEEDS = range(7000, 7100)

BASELINE = 24.0
NOISE_STD = 0.12

WARMUP_SIZE = 125
NORMAL_SIZE = 125

CONTAMINATION_LEVELS = [5, 10, 20]
CONTAMINATION_TYPES = ["outlier", "drift"]

TARGET_FAR = 0.05

ADWIN_DELTAS = np.geomspace(1e-6, 0.1, 31)
PH_THRESHOLDS = np.unique(
    np.round(np.geomspace(1, 500, 40), 4)
)

OUTPUT_DIR = CALIBRATION_RESULTS_DIR / "matched_far_calibration"


def wilson_ci(successes, trials, z=1.959963984540054):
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


def estimate_mean_std(data):
    return np.mean(data), np.std(data, ddof=1)


def estimate_median_mad(data):
    baseline = np.median(data)
    mad = np.median(np.abs(data - baseline))
    return baseline, 1.4826 * mad


def contaminate_outliers(data, seed, percentage):
    contaminated = data.copy()
    count = round(len(data) * percentage / 100)

    rng = np.random.default_rng(seed + 100000)
    indices = rng.choice(len(data), size=count, replace=False)
    signs = rng.choice([-1, 1], size=count)

    contaminated[indices] += signs * 5 * NOISE_STD
    return contaminated


def contaminate_drift(data, percentage):
    contaminated = data.copy()
    count = round(len(data) * percentage / 100)

    start = len(data) - count
    contaminated[start:] += np.linspace(0, 1.0, count)

    return contaminated


def generate_null_stream(seed, contamination_type, percentage):
    rng = np.random.default_rng(seed)

    clean_warmup = (
        BASELINE + rng.normal(0, NOISE_STD, WARMUP_SIZE)
    )

    normal = (
        BASELINE + rng.normal(0, NOISE_STD, NORMAL_SIZE)
    )

    # Preserve the same RNG sequence as the previous experiment.
    rng.normal(0, 0.38, 125)

    if contamination_type == "outlier":
        warmup = contaminate_outliers(
            clean_warmup, seed, percentage
        )
    else:
        warmup = contaminate_drift(
            clean_warmup, percentage
        )

    return warmup, normal


def transform(values, baseline, noise):
    if not np.isfinite(noise) or noise <= 0:
        raise ValueError(f"Invalid noise estimate: {noise}")

    return ((values - baseline) / noise) ** 2


def build_detector(detector_name, parameter):
    if detector_name == "ADWIN":
        return ADWIN(delta=float(parameter), clock=1)

    return PageHinkley(
        min_instances=30,
        delta=0.005,
        threshold=float(parameter),
        alpha=0.9999,
        mode="up",
    )


def has_false_alarm(values, detector_name, parameter):
    detector = build_detector(detector_name, parameter)

    for value in values:
        detector.update(float(value))

        if detector.drift_detected:
            return True

    return False


def prepare_streams(seeds, contamination_type, percentage):
    estimators = {
        "Oracle": lambda x: (BASELINE, NOISE_STD),
        "Mean_Std": estimate_mean_std,
        "Median_MAD": estimate_median_mad,
    }

    prepared = {name: [] for name in estimators}

    for seed in seeds:
        warmup, normal = generate_null_stream(
            seed, contamination_type, percentage
        )

        for name, estimator in estimators.items():
            estimated_baseline, estimated_noise = estimator(warmup)

            transformed = transform(
                normal,
                estimated_baseline,
                estimated_noise,
            )

            prepared[name].append((seed, transformed))

    return prepared


def evaluate_grid(streams, detector_name, parameters):
    records = []

    for parameter in parameters:
        alarms = []

        for seed, values in streams:
            alarm = has_false_alarm(
                values, detector_name, parameter
            )

            alarms.append(alarm)

            records.append({
                "seed": seed,
                "detector": detector_name,
                "parameter_value": float(parameter),
                "false_alarm": alarm,
            })

        far = np.mean(alarms)

        records_summary = {
            "detector": detector_name,
            "parameter_value": float(parameter),
            "false_alarms": int(sum(alarms)),
            "runs": len(alarms),
            "far": float(far),
        }

        yield records_summary, records


def choose_threshold(grid, detector_name):
    feasible = [
        row for row in grid
        if row["far"] <= TARGET_FAR
    ]

    if not feasible:
        return None

    # Select the most sensitive feasible threshold.
    if detector_name == "ADWIN":
        return max(feasible, key=lambda x: x["parameter_value"])

    return min(feasible, key=lambda x: x["parameter_value"])


def main():
    calibration_records = []
    validation_records = []
    selected_records = []

    total_configs = (
        len(CONTAMINATION_TYPES)
        * len(CONTAMINATION_LEVELS)
        * 3
        * 2
    )

    completed = 0

    for contamination_type in CONTAMINATION_TYPES:
        for percentage in CONTAMINATION_LEVELS:

            print(
                f"\nScenario: {contamination_type}, "
                f"contamination={percentage}%"
            )

            calibration_streams = prepare_streams(
                CALIBRATION_SEEDS,
                contamination_type,
                percentage,
            )

            validation_streams = prepare_streams(
                VALIDATION_SEEDS,
                contamination_type,
                percentage,
            )

            for estimator_name in [
                "Oracle", "Mean_Std", "Median_MAD"
            ]:
                for detector_name, parameters in [
                    ("ADWIN", ADWIN_DELTAS),
                    ("Page-Hinkley", PH_THRESHOLDS),
                ]:

                    streams = calibration_streams[estimator_name]

                    grid = []

                    for parameter in parameters:
                        alarms = []

                        for seed, values in streams:
                            alarm = has_false_alarm(
                                values, detector_name, parameter
                            )

                            alarms.append(alarm)

                            calibration_records.append({
                                "seed": seed,
                                "contamination_type": contamination_type,
                                "contamination_percentage": percentage,
                                "estimator": estimator_name,
                                "detector": detector_name,
                                "parameter_value": float(parameter),
                                "false_alarm": alarm,
                            })

                        grid.append({
                            "parameter_value": float(parameter),
                            "false_alarms": int(sum(alarms)),
                            "runs": len(alarms),
                            "far": float(np.mean(alarms)),
                        })

                    selected = choose_threshold(
                        grid, detector_name
                    )

                    if selected is None:
                        print(
                            f"WARNING: No feasible threshold for "
                            f"{contamination_type} {percentage}% "
                            f"{estimator_name} {detector_name}"
                        )
                        continue

                    chosen_parameter = selected["parameter_value"]

                    validation_alarms = []

                    for seed, values in validation_streams[estimator_name]:
                        alarm = has_false_alarm(
                            values, detector_name, chosen_parameter
                        )

                        validation_alarms.append(alarm)

                        validation_records.append({
                            "seed": seed,
                            "contamination_type": contamination_type,
                            "contamination_percentage": percentage,
                            "estimator": estimator_name,
                            "detector": detector_name,
                            "parameter_value": chosen_parameter,
                            "false_alarm": alarm,
                        })

                    validation_false_alarms = int(
                        sum(validation_alarms)
                    )

                    ci_lower, ci_upper = wilson_ci(
                        validation_false_alarms,
                        len(validation_alarms),
                    )

                    selected_records.append({
                        "contamination_type": contamination_type,
                        "contamination_percentage": percentage,
                        "estimator": estimator_name,
                        "detector": detector_name,
                        "selected_parameter": chosen_parameter,
                        "calibration_false_alarms": selected["false_alarms"],
                        "calibration_far": selected["far"],
                        "validation_false_alarms": validation_false_alarms,
                        "validation_far": np.mean(validation_alarms),
                        "validation_ci_lower": ci_lower,
                        "validation_ci_upper": ci_upper,
                        "target_far": TARGET_FAR,
                    })

                    completed += 1

                    print(
                        f"[{completed}/{total_configs}] "
                        f"{estimator_name} | {detector_name} | "
                        f"parameter={chosen_parameter} | "
                        f"calibration FAR={selected['far']:.3f} | "
                        f"validation FAR="
                        f"{np.mean(validation_alarms):.3f}"
                    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(calibration_records).to_csv(
        OUTPUT_DIR / "calibration_detailed.csv",
        index=False,
    )

    pd.DataFrame(validation_records).to_csv(
        OUTPUT_DIR / "validation_detailed.csv",
        index=False,
    )

    summary = pd.DataFrame(selected_records)

    summary.to_csv(
        OUTPUT_DIR / "matched_far_summary.csv",
        index=False,
    )

    print("\nMATCHED-FAR CALIBRATION COMPLETED")
    print(f"Calibration seeds: {len(CALIBRATION_SEEDS)}")
    print(f"Validation seeds: {len(VALIDATION_SEEDS)}")
    print(f"Target FAR: {TARGET_FAR:.0%}")
    print(f"Results: {OUTPUT_DIR.resolve()}")
    print("\nSummary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
