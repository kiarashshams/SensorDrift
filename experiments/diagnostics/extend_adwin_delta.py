import pandas as pd
from pathlib import Path

from project_paths import CALIBRATION_RESULTS_DIR

from calibrate_matched_far import (
    CALIBRATION_SEEDS,
    prepare_streams,
    has_false_alarm,
)

EXTENDED_DELTAS = [
    0.982,
    0.985,
    0.990,
    0.995,
    0.999,
]

SCENARIOS = [
    ("outlier", 10),
    ("outlier", 20),
]

OUTPUT_DIR = CALIBRATION_RESULTS_DIR / "adwin_delta_extended"


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    detailed_records = []
    summary_records = []

    for contamination_type, percentage in SCENARIOS:

        print(
            f"\nScenario: {contamination_type}, "
            f"contamination={percentage}%"
        )

        streams_by_estimator = prepare_streams(
            CALIBRATION_SEEDS,
            contamination_type,
            percentage,
        )

        streams = streams_by_estimator["Mean_Std"]

        for delta in EXTENDED_DELTAS:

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
                    "estimator": "Mean_Std",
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
                "estimator": "Mean_Std",
                "delta": delta,
                "false_alarms": false_alarms,
                "runs": runs,
                "far": far,
            })

            print(
                f"  delta={delta:.3f} | "
                f"alarms={false_alarms}/{runs} | "
                f"FAR={far:.1%}"
            )

    pd.DataFrame(detailed_records).to_csv(
        OUTPUT_DIR / "detailed_results.csv",
        index=False,
    )

    pd.DataFrame(summary_records).to_csv(
        OUTPUT_DIR / "summary_results.csv",
        index=False,
    )

    print("\nExtended sweep completed.")
    print("New configurations:", len(summary_records))
    print("Output directory:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
