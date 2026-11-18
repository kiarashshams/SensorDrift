import csv
from pathlib import Path
from river import drift

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "sensor_drift_dataset.csv"

with open(DATASET_PATH, "r", newline="") as file:
    data = list(csv.DictReader(file))

deltas = [0.002, 0.01, 0.05, 0.1]

for delta in deltas:

    detector = drift.ADWIN(
        delta=delta,
        clock=32
    )

    detected_changes = []

    for i, row in enumerate(data):
        temperature = float(row["increased_variance"])

        value = (temperature - 24.0) ** 2

        detector.update(value)

        if detector.drift_detected:
            detected_changes.append(i + 1)

    print("\nDelta:", delta)
    print("Detected changes:", detected_changes)
    print("Number of detections:", len(detected_changes))