
import csv

from project_paths import SYNTHETIC_DATASETS_DIR
from river import drift

# Load dataset
with open(SYNTHETIC_DATASETS_DIR / "sensor_drift_dataset.csv", "r", newline="") as file:
    reader = csv.DictReader(file)
    data = list(reader)

scenarios = [
    "normal",
    "sudden_offset",
    "gradual_drift",
    "increased_variance"
]

for scenario in scenarios:

    detector = drift.ADWIN()
    detected_changes = []

    for i, row in enumerate(data):
        value = float(row[scenario])
        detector.update(value)

        if detector.drift_detected:
            detected_changes.append(i + 1)

    print(f"\nScenario: {scenario}")
    print("Detected changes:", detected_changes)
    print("Number of detections:", len(detected_changes))
