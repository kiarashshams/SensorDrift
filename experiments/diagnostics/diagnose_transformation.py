import numpy as np
import pandas as pd

from project_paths import DIAGNOSTICS_RESULTS_DIR

from calibrate_matched_far import (
    BASELINE,
    NOISE_STD,
    WARMUP_SIZE,
    NORMAL_SIZE,
    generate_null_stream,
    estimate_mean_std,
    estimate_median_mad,
    transform,
)

SEEDS = range(6000, 6100)
CONTAMINATION_LEVELS = [5, 10, 20]

ESTIMATORS = {
    "Oracle": lambda x: (BASELINE, NOISE_STD),
    "Mean_Std": estimate_mean_std,
    "Median_MAD": estimate_median_mad,
}


def main():
    records = []

    for percentage in CONTAMINATION_LEVELS:
        print(f"\nAnalyzing Outlier contamination: {percentage}%")

        for seed in SEEDS:
            warmup, normal = generate_null_stream(
                seed,
                "outlier",
                percentage,
            )

            for estimator_name, estimator in ESTIMATORS.items():
                estimated_baseline, estimated_noise = estimator(warmup)

                transformed = transform(
                    normal,
                    estimated_baseline,
                    estimated_noise,
                )

                records.append({
                    "seed": seed,
                    "contamination_level": percentage,
                    "estimator": estimator_name,
                    "estimated_baseline": estimated_baseline,
                    "estimated_noise": estimated_noise,
                    "transformed_mean": np.mean(transformed),
                    "transformed_median": np.median(transformed),
                    "transformed_std": np.std(transformed, ddof=1),
                    "transformed_p95": np.percentile(transformed, 95),
                    "transformed_max": np.max(transformed),
                })

    detailed = pd.DataFrame(records)

    metrics = [
        "estimated_baseline",
        "estimated_noise",
        "transformed_mean",
        "transformed_median",
        "transformed_std",
        "transformed_p95",
        "transformed_max",
    ]

    summary = (
        detailed
        .groupby(["contamination_level", "estimator"])[metrics]
        .agg(["mean", "std", "median"])
        .round(6)
    )

    output_dir = DIAGNOSTICS_RESULTS_DIR / "transformation_diagnostic"
    output_dir.mkdir(parents=True, exist_ok=True)

    detailed.to_csv(
        output_dir / "detailed_results.csv",
        index=False,
    )

    summary.to_csv(
        output_dir / "summary_results.csv"
    )

    print("\n" + "=" * 75)
    print("TRANSFORMATION DIAGNOSTIC SUMMARY")
    print("=" * 75)
    print(summary.to_string())

    print(f"\nDetailed results: {output_dir}/detailed_results.csv")
    print(f"Summary results: {output_dir}/summary_results.csv")


if __name__ == "__main__":
    main()
