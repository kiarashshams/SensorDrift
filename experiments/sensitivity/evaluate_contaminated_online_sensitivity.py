import numpy as np
import pandas as pd
from pathlib import Path
from river.drift import ADWIN, PageHinkley

SEEDS = range(5000, 5100)

BASELINE = 24.0
NOISE_STD = 0.12

WARMUP_SIZE = 125
NORMAL_SIZE = 125
POST_CHANGE_SIZE = 125

DRIFT_START = 251
POST_CHANGE_HORIZON = 125

ADWIN_DELTA = 0.002
PH_THRESHOLD = 50

CONTAMINATION_LEVELS = [5, 10, 20]
from project_paths import SENSITIVITY_RESULTS_DIR

OUTPUT_DIR = SENSITIVITY_RESULTS_DIR / "contaminated_online_sensitivity"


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


def build_detector(name):
    if name == "ADWIN":
        return ADWIN(delta=ADWIN_DELTA, clock=1)

    return PageHinkley(
        min_instances=30,
        delta=0.005,
        threshold=PH_THRESHOLD,
        alpha=0.9999,
        mode="up",
    )


def transform(values, baseline, noise):
    if not np.isfinite(noise) or noise <= 0:
        raise ValueError(f"Invalid noise estimate: {noise}")

    return ((values - baseline) / noise) ** 2


def evaluate(values, detector_name):
    detector = build_detector(detector_name)
    alarms = []

    for sample_index, value in enumerate(values, start=126):
        detector.update(float(value))

        if detector.drift_detected:
            alarms.append(sample_index)

    pre_alarms = [x for x in alarms if x < DRIFT_START]
    post_alarms = [x for x in alarms if x >= DRIFT_START]

    first_post = post_alarms[0] if post_alarms else None
    detected = len(pre_alarms) == 0 and first_post is not None
    delay = first_post - DRIFT_START if detected else None

    return {
        "pre_change_false_alarms": len(pre_alarms),
        "post_change_alarms": len(post_alarms),
        "total_alarms": len(alarms),
        "detected": detected,
        "detection_delay": delay,
        "restricted_delay": (
            delay if detected else POST_CHANGE_HORIZON
        ),
    }


def main():
    estimators = {
        "Oracle": lambda x: (BASELINE, NOISE_STD),
        "Mean_Std": estimate_mean_std,
        "Median_MAD": estimate_median_mad,
    }

    records = []

    for seed_index, seed in enumerate(SEEDS, start=1):
        rng = np.random.default_rng(seed)

        clean_warmup = (
            BASELINE + rng.normal(0, NOISE_STD, WARMUP_SIZE)
        )

        normal = (
            BASELINE + rng.normal(0, NOISE_STD, NORMAL_SIZE)
        )

        increased_variance = (
            BASELINE + rng.normal(0, 0.38, POST_CHANGE_SIZE)
        )

        monitoring_stream = np.concatenate([
            normal,
            increased_variance,
        ])

        for contamination_type in ["outlier", "drift"]:
            for percentage in CONTAMINATION_LEVELS:

                if contamination_type == "outlier":
                    warmup = contaminate_outliers(
                        clean_warmup, seed, percentage
                    )
                else:
                    warmup = contaminate_drift(
                        clean_warmup, percentage
                    )

                for estimator_name, estimator in estimators.items():
                    estimated_baseline, estimated_noise = estimator(warmup)

                    transformed = transform(
                        monitoring_stream,
                        estimated_baseline,
                        estimated_noise,
                    )

                    for detector_name in ["ADWIN", "Page-Hinkley"]:
                        result = evaluate(transformed, detector_name)

                        records.append({
                            "seed": seed,
                            "contamination_type": contamination_type,
                            "contamination_percentage": percentage,
                            "estimator": estimator_name,
                            "estimated_baseline": estimated_baseline,
                            "estimated_noise": estimated_noise,
                            "detector": detector_name,
                            **result,
                        })

        if seed_index % 10 == 0:
            print(f"Completed {seed_index}/{len(SEEDS)} seeds")

    detailed = pd.DataFrame(records)

    summary = (
        detailed
        .groupby(
            [
                "contamination_type",
                "contamination_percentage",
                "estimator",
                "detector",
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
            mean_post_change_alarms=("post_change_alarms", "mean"),
            mean_detection_delay=("detection_delay", "mean"),
            mean_restricted_delay=("restricted_delay", "mean"),
            total_alarms=("total_alarms", "sum"),
            mean_estimated_baseline=("estimated_baseline", "mean"),
            mean_estimated_noise=("estimated_noise", "mean"),
        )
    )

    summary["detection_rate"] = (
        summary["detected_runs"] / summary["runs"]
    )
    summary["missed_runs"] = (
        summary["runs"] - summary["detected_runs"]
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    detailed.to_csv(
        OUTPUT_DIR / "sensitivity_detailed.csv",
        index=False,
    )

    summary.to_csv(
        OUTPUT_DIR / "sensitivity_summary.csv",
        index=False,
    )

    print("\nCONTAMINATION SENSITIVITY EVALUATION COMPLETED")
    print(f"Seeds: {len(SEEDS)}")
    print(f"Contamination levels: {CONTAMINATION_LEVELS}")
    print(f"Total runs: {len(detailed)}")
    print(f"Results: {OUTPUT_DIR.resolve()}")
    print("\nSummary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
