import csv
from pathlib import Path
import matplotlib.pyplot as plt

from project_paths import INITIAL_RESULTS_DIR, INITIAL_FIGURES_DIR

RESULTS_PATH = INITIAL_RESULTS_DIR / "adwin_final_results.csv"

with open(RESULTS_PATH, "r", newline="") as file:
    results = list(csv.DictReader(file))

labels = []
detections = []

for row in results:
    if row["experiment"] == "Default ADWIN - Raw":
        label = row["scenario"] + "\nDefault"
    else:
        label = (
            f"Squared Dev.\n"
            f"δ={row['delta']}, clock={row['clock']}"
        )

    labels.append(label)

    detected = row["number_of_detections"] != "0"
    detections.append(1 if detected else 0)

fig, ax = plt.subplots(figsize=(14, 7))

bars = ax.bar(labels, detections)

ax.set_title("ADWIN Experimental Results", fontsize=16)
ax.set_ylabel("Change detected (1 = Yes, 0 = No)")
ax.set_ylim(0, 1.25)
ax.set_yticks([0, 1])
ax.set_yticklabels(["No detection", "Detection"])

ax.grid(axis="y", alpha=0.3)

for bar, row in zip(bars, results):
    detection_text = (
        row["detections"]
        if row["number_of_detections"] != "0"
        else "None"
    )

    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 0.03,
        detection_text,
        ha="center",
        va="bottom",
        fontsize=8,
        rotation=0
    )

plt.xticks(rotation=35, ha="right")
plt.tight_layout()

INITIAL_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
output = INITIAL_FIGURES_DIR / "adwin_final_comparison.png"

plt.savefig(output, dpi=300, bbox_inches="tight")
plt.show()

print("Chart saved to:", output)