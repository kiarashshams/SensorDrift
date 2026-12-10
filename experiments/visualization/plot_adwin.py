import csv
import matplotlib.pyplot as plt
from river import drift
from pathlib import Path

from project_paths import SYNTHETIC_DATASETS_DIR, INITIAL_FIGURES_DIR

DATASET_PATH = SYNTHETIC_DATASETS_DIR / "sensor_drift_dataset.csv"
# Load dataset

with open(DATASET_PATH, "r", newline="") as file:
    reader = csv.DictReader(file)
    data = list(reader)

scenarios = [
    "normal",
    "sudden_offset",
    "gradual_drift",
    "increased_variance"
]

# Known drift starting points
drift_points = {
    "normal": None,
    "sudden_offset": 126,
    "gradual_drift": None,
    "increased_variance": 126
}

fig, axes = plt.subplots(2, 2, figsize=(14, 9))
axes = axes.flatten()

for ax, scenario in zip(axes, scenarios):

    detector = drift.ADWIN()
    detected_changes = []

    samples = []
    values = []

    for i, row in enumerate(data):
        sample = int(row["sample"])
        value = float(row[scenario])

        samples.append(sample)
        values.append(value)

        detector.update(value)

        if detector.drift_detected:
            detected_changes.append(sample)

    ax.plot(samples, values, linewidth=1, label="Sensor readings")

    # Mark detected changes
    for j, point in enumerate(detected_changes):
        ax.axvline(
            point,
            linestyle="--",
            label="ADWIN detection" if j == 0 else None
        )

    # Mark known sudden change
    if scenario in ["sudden_offset", "increased_variance"]:
        ax.axvline(
            126,
            linestyle=":",
            label="Change injection"
        )

    ax.set_title(scenario.replace("_", " ").title())
    ax.set_xlabel("Sample")
    ax.set_ylabel("Temperature (°C)")
    ax.grid(True, alpha=0.3)
    ax.legend()

plt.suptitle("ADWIN Drift Detection – Synthetic Sensor Dataset", fontsize=15)
plt.tight_layout()

INITIAL_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH = INITIAL_FIGURES_DIR / "adwin_results.png"
plt.savefig(OUTPUT_PATH, dpi=300, bbox_inches="tight")
plt.show()

print("Chart saved to:", OUTPUT_PATH)