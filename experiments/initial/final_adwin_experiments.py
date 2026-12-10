import csv
from pathlib import Path
from river import drift

from project_paths import SYNTHETIC_DATASETS_DIR, INITIAL_RESULTS_DIR

# --------------------------------------------------
# 1. Paths
# --------------------------------------------------

DATASET_PATH = SYNTHETIC_DATASETS_DIR / "sensor_drift_dataset.csv"
OUTPUT_PATH = INITIAL_RESULTS_DIR / "adwin_final_results.csv"

# --------------------------------------------------
# 2. Load dataset
# --------------------------------------------------

with open(DATASET_PATH, "r", newline="") as file:
    data = list(csv.DictReader(file))

scenarios = [
    "normal",
    "sudden_offset",
    "gradual_drift",
    "increased_variance"
]

results = []

# --------------------------------------------------
# 3. Experiment A: Default ADWIN on raw readings
# --------------------------------------------------

print("\n=== EXPERIMENT A: DEFAULT ADWIN ===")

for scenario in scenarios:

    detector = drift.ADWIN()
    detections = []

    for i, row in enumerate(data):
        value = float(row[scenario])
        detector.update(value)

        if detector.drift_detected:
            detections.append(i + 1)

    print(f"\nScenario: {scenario}")
    print("Detections:", detections)

    results.append({
        "experiment": "Default ADWIN - Raw",
        "scenario": scenario,
        "delta": 0.002,
        "clock": 32,
        "feature": "Raw temperature",
        "detections": str(detections),
        "number_of_detections": len(detections)
    })

# --------------------------------------------------
# 4. Experiment B: Variance detection
#    Squared Deviation + ADWIN
# --------------------------------------------------

print("\n=== EXPERIMENT B: VARIANCE DETECTION ===")

for delta in [0.002, 0.01, 0.05, 0.1]:

    for clock in [1, 32]:

        detector = drift.ADWIN(
            delta=delta,
            clock=clock
        )

        detections = []

        for i, row in enumerate(data):

            temperature = float(row["increased_variance"])

            value = (temperature - 24.0) ** 2

            detector.update(value)

            if detector.drift_detected:
                detections.append(i + 1)

        print(
            f"\nDelta: {delta} | Clock: {clock}"
        )
        print("Detections:", detections)

        results.append({
            "experiment": "Squared Deviation - ADWIN",
            "scenario": "increased_variance",
            "delta": delta,
            "clock": clock,
            "feature": "Squared deviation",
            "detections": str(detections),
            "number_of_detections": len(detections)
        })

# --------------------------------------------------
# 5. Save results
# --------------------------------------------------

fieldnames = [
    "experiment",
    "scenario",
    "delta",
    "clock",
    "feature",
    "detections",
    "number_of_detections"
]

with open(OUTPUT_PATH, "w", newline="") as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)

print("\n===================================")
print("All experiments completed.")
print("Total experiments:", len(results))
print("Results saved to:", OUTPUT_PATH)
print("===================================")