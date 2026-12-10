import numpy as np
import pandas as pd
from pathlib import Path

from project_paths import (
    CALIBRATION_RESULTS_DIR,
    MATCHED_FAR_RESULTS_DIR,
)

from calibrate_matched_far import (
    VALIDATION_SEEDS,
    prepare_streams,
    has_false_alarm,
    wilson_ci,
)

CALIBRATION_FILE = (
    CALIBRATION_RESULTS_DIR
    / "adwin_final_calibration_candidates.csv"
)

OUTPUT_DIR = (
    MATCHED_FAR_RESULTS_DIR
    / "adwin_matched_far_validation"
)


def main():
    if not CALIBRATION_FILE.exists():
        raise FileNotFoundError(CALIBRATION_FILE)

    candidates = pd.read_csv(CALIBRATION_FILE)

    detailed_records = []
    summary_records = []

    for _, candidate in candidates.iterrows():

        contamination_type = candidate["contamination_type"]
        percentage = int(candidate["contamination_level"])
        estimator = candidate["estimator"]
        delta = float(candidate["delta"])

        print(
            f"\nScenario: {contamination_type}, "
            f"contamination={percentage}%, "
            f"estimator={estimator}, delta={delta:.3f}"
        )

        streams_by_estimator = prepare_streams(
            VALIDATION_SEEDS,
            contamination_type,
            percentage,
        )

        streams = streams_by_estimator[estimator]

        alarms = []

        for seed, values in streams:

            alarm = has_false_alarm(
                values,
                "ADWIN",
                delta,
            )

            alarms.append(alarm)

            detailed_records.append({
                "contamination_type": contamination_type,
                "contamination_level": percentage,
                "estimator": estimator,
                "seed": seed,
                "delta": delta,
                "false_alarm": int(alarm),
            })

        false_alarms = int(sum(alarms))
        runs = len(alarms)
        far = false_alarms / runs

        ci_lower, ci_upper = wilson_ci(
            false_alarms,
            runs,
        )

        summary_records.append({
            "contamination_type": contamination_type,
            "contamination_level": percentage,
            "estimator": estimator,
            "delta": delta,
            "calibration_far": float(candidate["far"]),
            "validation_false_alarms": false_alarms,
            "validation_runs": runs,
            "validation_far": far,
            "wilson_95_lower": ci_lower,
            "wilson_95_upper": ci_upper,
        })

        print(
            f"  Validation FAR={far:.1%} "
            f"({false_alarms}/{runs}) | "
            f"Wilson 95% CI=[{ci_lower:.3f}, {ci_upper:.3f}]"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    detailed_df = pd.DataFrame(detailed_records)
    summary_df = pd.DataFrame(summary_records)

    detailed_df.to_csv(
        OUTPUT_DIR / "detailed_results.csv",
        index=False,
    )

    summary_df.to_csv(
        OUTPUT_DIR / "summary_results.csv",
        index=False,
    )

    print("\nValidation completed.")
    print("Configurations:", len(summary_df))
    print("Total validation runs:", len(detailed_df))
    print("Output directory:", OUTPUT_DIR)

    print("\nVALIDATION SUMMARY")
    print(
        summary_df[
            [
                "contamination_type",
                "contamination_level",
                "estimator",
                "delta",
                "calibration_far",
                "validation_far",
                "wilson_95_lower",
                "wilson_95_upper",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
