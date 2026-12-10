import csv
from pathlib import Path
import matplotlib.pyplot as plt

from project_paths import SYNTHETIC_DATASETS_DIR, INITIAL_FIGURES_DIR

DATASET_PATH = SYNTHETIC_DATASETS_DIR / "sensor_drift_dataset.csv"

with open(DATASET_PATH, newline="") as f:
    data = list(csv.DictReader(f))

scenarios = [
    "normal",
    "sudden_offset",
    "gradual_drift",
    "increased_variance"
]

fig, axes = plt.subplots(2, 2, figsize=(14, 9))
axes = axes.flatten()

for ax, scenario in zip(axes, scenarios):
    samples = [int(row["sample"]) for row in data]
    values = [float(row[scenario]) for row in data]

    ax.plot(samples, values, label="Sensor readings")

    if scenario in ["sudden_offset", "increased_variance"]:
        ax.axvline(
            126,
            linestyle=":",
            label="Change injection"
        )

    ax.set_title(scenario.replace("_", " ").title())
    ax.set_xlabel("Sample")
    ax.set_ylabel("Temperature (°C)")
    ax.grid(alpha=0.3)
    ax.legend()

fig.suptitle("Synthetic Sensor Drift Scenarios", fontsize=16)
plt.tight_layout()

INITIAL_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
plt.savefig(
    INITIAL_FIGURES_DIR / "figure17_sensor_scenarios.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()