import numpy as np
import pandas as pd
from pathlib import Path

from project_paths import SYNTHETIC_DATASETS_DIR

rng = np.random.default_rng(42)

N = 250
baseline = 24.0
change_point = 125

# Scenario 1: Normal operation
normal = baseline + rng.normal(0, 0.12, N)

# Scenario 2: Sudden offset drift
sudden = baseline + rng.normal(0, 0.12, N)
sudden[change_point:] += 1.0

# Scenario 3: Gradual drift
gradual = (
    baseline
    + rng.normal(0, 0.12, N)
    + np.linspace(0, 1.0, N)
)

# Scenario 4: Increased variance
increased_variance = baseline + rng.normal(0, 0.12, N)

increased_variance[change_point:] = (
    baseline + rng.normal(0, 0.38, N - change_point)
)

data = {
    "sample": np.arange(1, N + 1),
    "normal": normal,
    "sudden_offset": sudden,
    "gradual_drift": gradual,
    "increased_variance": increased_variance,
}

df = pd.DataFrame(data)

# Always save the dataset next to this script
output_path = SYNTHETIC_DATASETS_DIR / "generated_sensor_drift_dataset.csv"
SYNTHETIC_DATASETS_DIR.mkdir(parents=True, exist_ok=True)
df.to_csv(output_path, index=False)

print("Dataset generated successfully!")
print(df.head())
print("\nDataset shape:", df.shape)
print("\nDataset saved to:", output_path)