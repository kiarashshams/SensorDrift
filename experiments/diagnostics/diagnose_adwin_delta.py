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

ADWIN_DELTAS = [0.1, 0.2, 0.3, 0.5, 0.7, 0.9]

OUTPUT_DIR = CALIBRATION_RESULTS_DIR / "adwin_delta_diagnostic"


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    detailed_records = []
    summary_records = []

    total_configs = (
        len(CONTAMINATION_TYPES)
        * len(CONTAMINATION_LEVELS)
        * 3
    )

    completed = 0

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

                for delta in ADWIN_DELTAS:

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
                        f"  {estimator:10s} | "
                        f"delta={delta:.1f} | "
                        f"alarms={false_alarms}/{runs} | "
                        f"FAR={far:.3%}"
                    )

            completed += 1
            print(f"Scenario progress: {completed}/{total_configs}")

    detailed_df = pd.DataFrame(detailed_records)
    summary_df = pd.DataFrame(summary_records)

    detailed_path = OUTPUT_DIR / "detailed_results.csv"
    summary_path = OUTPUT_DIR / "summary_results.csv"

    detailed_df.to_csv(detailed_path, index=False)
    summary_df.to_csv(summary_path, index=False)

    print("\nDiagnostic completed.")
    print(f"Detailed results: {detailed_path}")
    print(f"Summary results:  {summary_path}")

    print("\nOverall FAR by delta:")
    overall = (
        summary_df.groupby("delta")
        .agg(
            total_false_alarms=("false_alarms", "sum"),
            total_runs=("runs", "sum"),
        )
    )
    overall["far"] = (
        overall["total_false_alarms"] / overall["total_runs"]
    )

    print(overall.to_string())


if __name__ == "__main__":
    main()
