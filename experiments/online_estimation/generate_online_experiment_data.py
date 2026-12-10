import numpy as np
import pandas as pd
from pathlib import Path

SEEDS = range(5000, 5100)

BASELINE = 24.0
NOISE_STD = 0.12

WARMUP_SIZE = 125
NORMAL_MONITORING_SIZE = 125
POST_CHANGE_SIZE = 125

from project_paths import ONLINE_DATASETS_DIR

OUTPUT_DIR = ONLINE_DATASETS_DIR


def generate_stream(seed):
    rng = np.random.default_rng(seed)

    warmup = BASELINE + rng.normal(0, NOISE_STD, WARMUP_SIZE)

    normal_monitoring = (
        BASELINE
        + rng.normal(0, NOISE_STD, NORMAL_MONITORING_SIZE)
    )

    post_change = (
        BASELINE
        + rng.normal(0, 0.38, POST_CHANGE_SIZE)
    )

    return pd.DataFrame({
        "sample": np.arange(1, 376),
        "value": np.concatenate([
            warmup,
            normal_monitoring,
            post_change,
        ]),
        "phase": (
            ["warmup"] * WARMUP_SIZE
            + ["normal_monitoring"] * NORMAL_MONITORING_SIZE
            + ["increased_variance"] * POST_CHANGE_SIZE
        ),
    })


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for seed in SEEDS:
        df = generate_stream(seed)
        df.to_csv(
            OUTPUT_DIR / f"online_seed_{seed}.csv",
            index=False,
        )

    print("Online experiment datasets generated.")
    print(f"Seeds: {len(SEEDS)}")
    print(f"Samples per stream: 375")
    print(f"Warm-up: 1–125")
    print(f"Normal monitoring: 126–250")
    print(f"Drift starts: 251")
    print(f"Output: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
