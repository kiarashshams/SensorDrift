import pandas as pd
from pathlib import Path

from project_paths import (
    CALIBRATION_RESULTS_DIR,
    MATCHED_FAR_RESULTS_DIR,
)

from calibrate_matched_far import (
    prepare_streams,
    has_false_alarm,
    wilson_ci,
)

CALIBRATION_FILE = (
    CALIBRATION_RESULTS_DIR
    / "adwin_final_calibration_candidates.csv"
)

PREVIOUS_VALIDATION = (
    MATCHED_FAR_RESULTS_DIR
    / "adwin_matched_far_validation"
    / "detailed_results.csv"
)

NEW_SEEDS = range(7100, 7600)

OUTPUT_DIR = (
    MATCHED_FAR_RESULTS_DIR
    / "adwin_matched_far_validation_extended"
)


def main():
    if not CALIBRATION_FILE.exists():
        raise FileNotFoundError(CALIBRATION_FILE)

    if not PREVIOUS_VALIDATION.exists():
        raise FileNotFoundError(PREVIOUS_VALIDATION)

    candidates = pd.read_csv(CALIBRATION_FILE)
    previous = pd.read_csv(PREVIOUS_VALIDATION)

    if len(candidates) != 18:
        raise ValueError(
            f"Expected 18 configurations, found {len(candidates)}"
        )

    if previous["seed"].nunique() != 100:
        raise ValueError("Previous validation must contain 100 unique seeds")

    if set(previous["seed"]) != set(range(7000, 7100)):
        raise ValueError("Previous validation seed range is incorrect")

    detailed_records = []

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
            NEW_SEEDS,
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

        print(
            f"  Additional validation: "
            f"{false_alarms}/{runs} "
            f"({false_alarms / runs:.1%})"
        )

    new_df = pd.DataFrame(detailed_records)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    new_df.to_csv(
        OUTPUT_DIR / "additional_500_detailed.csv",
        index=False,
    )

    previous["source"] = "previous_100"
    new_df["source"] = "additional_500"

    combined = pd.concat(
        [previous, new_df],
        ignore_index=True,
    )

    if combined["seed"].nunique() != 600:
        raise ValueError("Combined validation does not contain 600 unique seeds")

    if len(combined) != 18 * 600:
        raise ValueError("Unexpected number of combined validation records")

    summary_records = []

    group_columns = [
        "contamination_type",
        "contamination_level",
        "estimator",
        "delta",
    ]

    for config, group in combined.groupby(group_columns):

        false_alarms = int(group["false_alarm"].sum())
        runs = len(group)
        far = false_alarms / runs

        ci_lower, ci_upper = wilson_ci(
            false_alarms,
            runs,
        )

        summary_records.append({
            "contamination_type": config[0],
            "contamination_level": config[1],
            "estimator": config[2],
            "delta": config[3],
            "false_alarms": false_alarms,
            "runs": runs,
            "validation_far": far,
            "wilson_95_lower": ci_lower,
            "wilson_95_upper": ci_upper,
        })

    summary_df = pd.DataFrame(summary_records)

    combined.to_csv(
        OUTPUT_DIR / "combined_600_detailed.csv",
        index=False,
    )

    summary_df.to_csv(
        OUTPUT_DIR / "combined_600_summary.csv",
        index=False,
    )

    print("\nExtended validation completed.")
    print("New runs:", len(new_df))
    print("Combined runs:", len(combined))
    print("Configurations:", len(summary_df))

    print("\nCOMBINED VALIDATION SUMMARY")
    print(
        summary_df.to_string(index=False)
    )

    print("\nOutput directory:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
