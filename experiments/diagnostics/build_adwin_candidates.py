from pathlib import Path
import numpy as np
import pandas as pd

from project_paths import CALIBRATION_RESULTS_DIR

INPUT_FILES = [
    CALIBRATION_RESULTS_DIR / "adwin_delta_diagnostic" / "summary_results.csv",
    CALIBRATION_RESULTS_DIR / "adwin_delta_refinement" / "summary_results.csv",
    CALIBRATION_RESULTS_DIR / "adwin_delta_extended" / "summary_results.csv",
]

EXISTING_FILE = CALIBRATION_RESULTS_DIR / "adwin_final_calibration_candidates.csv"
OUTPUT_FILE = CALIBRATION_RESULTS_DIR / "adwin_final_calibration_candidates_rebuilt.csv"

KEYS = [
    "contamination_type",
    "contamination_level",
    "estimator",
]

REQUIRED_COLUMNS = KEYS + [
    "delta",
    "false_alarms",
    "runs",
    "far",
]


def main():
    frames = []

    for path in INPUT_FILES:
        if not path.exists():
            raise FileNotFoundError(path)

        df = pd.read_csv(path)

        missing = set(REQUIRED_COLUMNS) - set(df.columns)
        if missing:
            raise ValueError(f"{path}: missing columns {missing}")

        frames.append(df[REQUIRED_COLUMNS].copy())
        print(f"Loaded {len(df)} rows from {path}")

    combined = pd.concat(frames, ignore_index=True)

    if not (combined["runs"] == 100).all():
        raise ValueError("Unexpected calibration run count.")

    candidates = []

    for _, group in combined.groupby(KEYS):
        feasible = group[group["far"] <= 0.05]

        if feasible.empty:
            raise ValueError(
                f"No feasible Delta for configuration: {group[KEYS].iloc[0].to_dict()}"
            )

        selected = feasible.loc[feasible["delta"].idxmax()]
        candidates.append(selected)

    result = pd.DataFrame(candidates)
    result = result.sort_values(KEYS).reset_index(drop=True)

    if len(result) != 18:
        raise ValueError(f"Expected 18 candidates, got {len(result)}")

    result.to_csv(OUTPUT_FILE, index=False)

    print("\nRebuilt candidates:")
    print(result.to_string(index=False))

    existing = pd.read_csv(EXISTING_FILE)
    existing = existing[REQUIRED_COLUMNS].sort_values(KEYS).reset_index(drop=True)

    rebuilt = result[REQUIRED_COLUMNS].sort_values(KEYS).reset_index(drop=True)

    numeric_columns = [
        "contamination_level",
        "delta",
        "false_alarms",
        "runs",
        "far",
    ]

    same = (
        existing[KEYS].equals(rebuilt[KEYS])
        and all(
            np.allclose(
                existing[col].to_numpy(dtype=float),
                rebuilt[col].to_numpy(dtype=float),
            )
            for col in numeric_columns
        )
    )

    print("\nComparison with existing candidates:")
    print("MATCH" if same else "MISMATCH")

    print(f"\nSaved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
