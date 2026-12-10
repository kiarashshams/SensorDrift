import numpy as np
import pandas as pd
from pathlib import Path

from generate_experimental_dataset import (
    generate_dataset,
    BASELINE,
    CHANGE_POINT,
)

SEEDS = range(1000, 1100)
WARMUP_SIZE = CHANGE_POINT
TRUE_NOISE_STD = 0.12

from project_paths import WARMUP_RESULTS_DIR

OUTPUT_DIR = WARMUP_RESULTS_DIR / "warmup_estimator_evaluation"


def estimate_mean_std(data):
    baseline = np.mean(data)
    noise = np.std(data, ddof=1)
    return baseline, noise


def estimate_median_mad(data):
    baseline = np.median(data)
    mad = np.median(np.abs(data - baseline))
    noise = 1.4826 * mad
    return baseline, noise


def main():
    results = []

    estimators = {
        "Mean_Std": estimate_mean_std,
        "Median_MAD": estimate_median_mad,
    }

    scenarios = [
        "normal",
        "sudden_offset",
        "gradual_drift",
        "increased_variance",
    ]

    for seed in SEEDS:
        df = generate_dataset(seed)

        for scenario in scenarios:
            warmup = df[scenario].to_numpy()[:WARMUP_SIZE]

            for estimator_name, estimator in estimators.items():
                estimated_baseline, estimated_noise = estimator(warmup)

                results.append({
                    "seed": seed,
                    "scenario": scenario,
                    "estimator": estimator_name,
                    "estimated_baseline": estimated_baseline,
                    "baseline_error": estimated_baseline - BASELINE,
                    "estimated_noise": estimated_noise,
                    "noise_error": estimated_noise - TRUE_NOISE_STD,
                    "baseline_abs_error": abs(estimated_baseline - BASELINE),
                    "noise_abs_error": abs(estimated_noise - TRUE_NOISE_STD),
                })

    detailed = pd.DataFrame(results)

    summary = (
        detailed
        .groupby(["scenario", "estimator"])
        .agg(
            runs=("seed", "count"),
            baseline_bias=("baseline_error", "mean"),
            baseline_mae=("baseline_abs_error", "mean"),
            baseline_rmse=("baseline_error", lambda x: np.sqrt(np.mean(x ** 2))),
            noise_bias=("noise_error", "mean"),
            noise_mae=("noise_abs_error", "mean"),
            noise_rmse=("noise_error", lambda x: np.sqrt(np.mean(x ** 2))),
        )
        .reset_index()
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    detailed.to_csv(OUTPUT_DIR / "warmup_detailed_results.csv", index=False)
    summary.to_csv(OUTPUT_DIR / "warmup_summary.csv", index=False)

    print("\nWarm-up estimator evaluation completed.")
    print(f"Seeds: {len(SEEDS)}")
    print(f"Warm-up size: {WARMUP_SIZE}")
    print(f"Results: {OUTPUT_DIR.resolve()}")

    print("\nSummary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
