import numpy as np
import pandas as pd
from pathlib import Path

from generate_experimental_dataset import (
    generate_dataset,
    BASELINE,
    CHANGE_POINT,
)

SEEDS = range(2000, 2100)
WARMUP_SIZE = CHANGE_POINT
TRUE_NOISE_STD = 0.12
CONTAMINATION_LEVELS = [0, 5, 10, 20]

from project_paths import WARMUP_RESULTS_DIR

OUTPUT_DIR = WARMUP_RESULTS_DIR / "warmup_contamination_evaluation"


def estimate_mean_std(data):
    return np.mean(data), np.std(data, ddof=1)


def estimate_median_mad(data):
    baseline = np.median(data)
    mad = np.median(np.abs(data - baseline))
    noise = 1.4826 * mad
    return baseline, noise


def contaminate_outliers(data, percentage, seed):
    contaminated = data.copy()
    count = round(len(data) * percentage / 100)

    if count == 0:
        return contaminated

    rng = np.random.default_rng(seed)
    indices = rng.choice(len(data), size=count, replace=False)
    signs = rng.choice([-1, 1], size=count)

    contaminated[indices] += signs * 5 * TRUE_NOISE_STD

    return contaminated


def contaminate_drift(data, percentage):
    contaminated = data.copy()
    count = round(len(data) * percentage / 100)

    if count == 0:
        return contaminated

    start = len(data) - count
    contaminated[start:] += np.linspace(0, 1.0, count)

    return contaminated


def main():
    estimators = {
        "Mean_Std": estimate_mean_std,
        "Median_MAD": estimate_median_mad,
    }

    results = []

    for seed in SEEDS:
        df = generate_dataset(seed)
        clean_warmup = df["normal"].to_numpy()[:WARMUP_SIZE]

        for contamination_type in ["outlier", "drift"]:
            for percentage in CONTAMINATION_LEVELS:

                if contamination_type == "outlier":
                    warmup = contaminate_outliers(
                        clean_warmup,
                        percentage,
                        seed + percentage,
                    )
                else:
                    warmup = contaminate_drift(
                        clean_warmup,
                        percentage,
                    )

                for estimator_name, estimator in estimators.items():
                    estimated_baseline, estimated_noise = estimator(warmup)

                    results.append({
                        "seed": seed,
                        "contamination_type": contamination_type,
                        "contamination_percentage": percentage,
                        "estimator": estimator_name,
                        "estimated_baseline": estimated_baseline,
                        "baseline_error": estimated_baseline - BASELINE,
                        "baseline_abs_error": abs(estimated_baseline - BASELINE),
                        "estimated_noise": estimated_noise,
                        "noise_error": estimated_noise - TRUE_NOISE_STD,
                        "noise_abs_error": abs(estimated_noise - TRUE_NOISE_STD),
                    })

    detailed = pd.DataFrame(results)

    summary = (
        detailed
        .groupby([
            "contamination_type",
            "contamination_percentage",
            "estimator",
        ])
        .agg(
            runs=("seed", "count"),
            baseline_bias=("baseline_error", "mean"),
            baseline_mae=("baseline_abs_error", "mean"),
            baseline_rmse=(
                "baseline_error",
                lambda x: np.sqrt(np.mean(x ** 2)),
            ),
            noise_bias=("noise_error", "mean"),
            noise_mae=("noise_abs_error", "mean"),
            noise_rmse=(
                "noise_error",
                lambda x: np.sqrt(np.mean(x ** 2)),
            ),
        )
        .reset_index()
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    detailed.to_csv(
        OUTPUT_DIR / "contamination_detailed_results.csv",
        index=False,
    )
    summary.to_csv(
        OUTPUT_DIR / "contamination_summary.csv",
        index=False,
    )

    print("Warm-up contamination evaluation completed.")
    print(f"Seeds: {len(SEEDS)}")
    print(f"Warm-up size: {WARMUP_SIZE}")
    print(f"Results: {OUTPUT_DIR.resolve()}")
    print("\nSummary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
