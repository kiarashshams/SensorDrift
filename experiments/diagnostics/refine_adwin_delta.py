import numpy as np
import pandas as pd
from pathlib import Path

from project_paths import CALIBRATION_RESULTS_DIR

from calibrate_matched_far import (
    CALIBRATION_SEEDS,
    CONTAMINATION_TYPES,
    CONTAMINATION_LEVELS,
    prepare_streams,
    has_false_alarm,
)

SOURCE_FILE = (
    CALIBRATION_RESULTS_DIR
    / "adwin_delta_diagnostic"
    / "summary_results.csv"
)

OUTPUT_DIR = CALIBRATION_RESULTS_DIR / "adwin_delta_refinement"

TARGET_FAR = 0.05

PREVIOUS_DELTAS = [0.1, 0.2, 0.3, 0.5, 0.7, 0.9]


def get_refinement_grid(selected_delta):
    if selected_delta == 0.9:
        lower = 0.9
        upper = 0.99
    else:
        lower = selected_delta
        upper = min(
            delta for delta in PREVIOUS_DELTAS
            if delta > selected_delta
        )

    candidates = np.linspace(
        lower,
        upper,
        11,
    )[1:-1]

    return [
        float(round(delta, 6))
        for delta in candidates
        if not any(
            np.isclose(delta, old)
            for old in PREVIOUS_DELTAS
        )
    ]


def main():
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Missing diagnostic results: {SOURCE_FILE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    previous = pd.read_csv(SOURCE_FILE)

    detailed_records = []
    summary_records = []

    for contamination_type in CONTAMINATION_TYPES:
        for percentage in CONTAMINATION_LEVELS:

            print(
                f"\nScenario: {contamination_type}, "
                f"contamination={percentage}%"
            )

            streams_by_estimator = prepare_streams(
                CALIBRATION_SEEDS,
                contamination_type,
                percentage,
            )

            for estimator, streams in streams_by_estimator.items():

                group = previous[
                    (previous["contamination_type"] == contamination_type)
                    & (previous["contamination_level"] == percentage)
                    & (previous["estimator"] == estimator)
                ]

                feasible = group[
                    group["far"] <= TARGET_FAR
                ]

                if feasible.empty:
                    print(
                        f"  {estimator}: no feasible previous delta"
                    )
                    continue

                selected_delta = float(
                    feasible.loc[
                        feasible["delta"].idxmax(),
                        "delta",
                    ]
                )

                grid = get_refinement_grid(selected_delta)

                print(
                    f"  {estimator}: previous best delta="
                    f"{selected_delta:.2f}; "
                    f"testing {len(grid)} new values"
                )

                for delta in grid:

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

                    summary_records.append({
                        "contamination_type": contamination_type,
                        "contamination_level": percentage,
                        "estimator": estimator,
                        "delta": delta,
                        "false_alarms": false_alarms,
                        "runs": runs,
                        "far": far,
                    })

                    print(
                        f"    delta={delta:.3f} | "
                        f"alarms={false_alarms}/{runs} | "
                        f"FAR={far:.1%}"
                    )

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

    print("\nRefinement completed.")
    print(f"New configurations: {len(summary_df)}")
    print(f"Detailed results: {OUTPUT_DIR / 'detailed_results.csv'}")
    print(f"Summary results:  {OUTPUT_DIR / 'summary_results.csv'}")


if __name__ == "__main__":
    main()
