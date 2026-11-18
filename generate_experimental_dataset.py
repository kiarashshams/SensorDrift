import argparse
from pathlib import Path

import numpy as np
import pandas as pd


N = 250
BASELINE = 24.0
CHANGE_POINT = 125  # Zero-based index; sample 126


def generate_dataset(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # Scenario 1: Normal operation
    normal = BASELINE + rng.normal(0, 0.12, N)

    # Scenario 2: Sudden offset drift
    sudden = BASELINE + rng.normal(0, 0.12, N)
    sudden[CHANGE_POINT:] += 1.0

    # Scenario 3: Gradual drift
    gradual = BASELINE + rng.normal(0, 0.12, N)
    gradual[CHANGE_POINT:] += np.linspace(
        0.0, 1.0, N - CHANGE_POINT
    )

    # Scenario 4: Increased variance
    increased_variance = (
        BASELINE + rng.normal(0, 0.12, N)
    )
    increased_variance[CHANGE_POINT:] = (
        BASELINE
        + rng.normal(
            0,
            0.38,
            N - CHANGE_POINT
        )
    )

    return pd.DataFrame({
        "sample": np.arange(1, N + 1),
        "normal": normal,
        "sudden_offset": sudden,
        "gradual_drift": gradual,
        "increased_variance": increased_variance,
    })


def main():
    parser = argparse.ArgumentParser(
        description="Generate reproducible sensor drift datasets."
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed (default: 42)"
    )

    args = parser.parse_args()

    df = generate_dataset(args.seed)

    output_dir = (
        Path(__file__).resolve().parent
        / "experimental_datasets"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = (
        output_dir / f"sensor_drift_seed_{args.seed}.csv"
    )

    df.to_csv(output_path, index=False)

    print("Experimental dataset generated successfully!")
    print(f"Seed: {args.seed}")
    print(f"Shape: {df.shape}")
    print(f"Change point: sample {CHANGE_POINT + 1}")
    print(f"Saved to: {output_path}")
    print("\nFirst five rows:")
    print(df.head())


if __name__ == "__main__":
    main()
