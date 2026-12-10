import csv
import statistics

from project_paths import SYNTHETIC_DATASETS_DIR
from pathlib import Path

DATASET_PATH = SYNTHETIC_DATASETS_DIR / "sensor_drift_dataset.csv"

with open(DATASET_PATH, "r", newline="") as file:
    data = list(csv.DictReader(file))

before = [
    float(row["increased_variance"])
    for row in data[:125]
]

after = [
    float(row["increased_variance"])
    for row in data[125:]
]

before_sq = [(x - 24.0) ** 2 for x in before]
after_sq = [(x - 24.0) ** 2 for x in after]

print("Before variance change:")
print("Temperature variance:", statistics.variance(before))
print("Mean squared deviation:", statistics.mean(before_sq))

print("\nAfter variance change:")
print("Temperature variance:", statistics.variance(after))
print("Mean squared deviation:", statistics.mean(after_sq))