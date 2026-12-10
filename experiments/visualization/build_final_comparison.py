
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from project_paths import INITIAL_RESULTS_DIR


# ============================================================
# CONFIGURATION
# ============================================================

ADWIN_PH_FILE = (
    INITIAL_RESULTS_DIR / "final_evaluation" /
    "final_detailed_results.csv"
)

KS_FILE = (
    INITIAL_RESULTS_DIR / "ks_comparison" /
    "ks_detailed_results.csv"
)

CLOCK_FILE = (
    INITIAL_RESULTS_DIR / "clock_comparison" /
    "clock_summary.csv"
)

OUTPUT_DIR = INITIAL_RESULTS_DIR / "final_report"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SCENARIO_ORDER = [
    "sudden_offset",
    "downward_drift",
    "gradual_drift",
    "increased_variance",
    "normal",
    "normal_variance_control",
]

DETECTOR_ORDER = [
    "ADWIN",
    "Page-Hinkley",
    "KS Test",
]


# ============================================================
# VALIDATION
# ============================================================

def check_input_files():
    files = [
        ADWIN_PH_FILE,
        KS_FILE,
        CLOCK_FILE,
    ]

    missing = [str(path) for path in files if not path.exists()]

    if missing:
        raise FileNotFoundError(
            "Missing required input files:\n" +
            "\n".join(missing)
        )


# ============================================================
# LOAD RESULTS
# ============================================================

def load_detector_results():

    adwin_ph = pd.read_csv(ADWIN_PH_FILE)
    ks = pd.read_csv(KS_FILE)

    required_columns = {
        "seed",
        "scenario",
        "detector",
        "detected",
        "detection_delay",
        "false_alarms",
        "false_alarms_per_1000",
        "post_change_alarms",
    }

    missing = required_columns - set(adwin_ph.columns)

    if missing:
        raise ValueError(
            f"Missing columns in ADWIN/PH results: {missing}"
        )

    ks_required = {
        "seed",
        "scenario",
        "detected",
        "detection_delay",
        "false_alarms",
        "false_alarms_per_1000",
        "post_change_alarms",
    }

    missing = ks_required - set(ks.columns)

    if missing:
        raise ValueError(
            f"Missing columns in KS results: {missing}"
        )

    # Normalize detector names.
    adwin_ph["detector"] = (
        adwin_ph["detector"].replace({
            "Page-Hinkley": "Page-Hinkley",
            "ADWIN": "ADWIN",
        })
    )

    # Add KS results to the same structure.
    ks["detector"] = "KS Test"

    # Keep only common columns.
    columns = [
        "seed",
        "scenario",
        "detector",
        "detected",
        "detection_delay",
        "false_alarms",
        "false_alarms_per_1000",
        "post_change_alarms",
    ]

    combined = pd.concat(
        [
            adwin_ph[columns],
            ks[columns],
        ],
        ignore_index=True,
    )

    combined["detected"] = pd.to_numeric(
        combined["detected"],
        errors="coerce",
    )

    numeric_columns = [
        "detection_delay",
        "false_alarms",
        "false_alarms_per_1000",
        "post_change_alarms",
    ]

    for column in numeric_columns:
        combined[column] = pd.to_numeric(
            combined[column],
            errors="coerce",
        )

    return combined


# ============================================================
# CREATE SUMMARY
# ============================================================

def create_summary(detailed):

    summary = (
        detailed.groupby(
            ["scenario", "detector"],
            sort=False,
        )
        .agg(
            runs=("seed", "nunique"),
            detection_rate=("detected", "mean"),
            mean_delay=("detection_delay", "mean"),
            delay_std=("detection_delay", "std"),
            total_false_alarms=("false_alarms", "sum"),
            mean_false_alarms_per_1000=(
                "false_alarms_per_1000",
                "mean",
            ),
            mean_post_change_alarms=(
                "post_change_alarms",
                "mean",
            ),
        )
        .reset_index()
    )

    summary["detection_rate"] *= 100

    summary["scenario"] = pd.Categorical(
        summary["scenario"],
        categories=SCENARIO_ORDER,
        ordered=True,
    )

    summary["detector"] = pd.Categorical(
        summary["detector"],
        categories=DETECTOR_ORDER,
        ordered=True,
    )

    summary = summary.sort_values(
        ["scenario", "detector"]
    ).reset_index(drop=True)

    return summary


# ============================================================
# CLOCK COMPARISON
# ============================================================

def load_clock_results():

    clock = pd.read_csv(CLOCK_FILE)

    required = {
        "scenario",
        "clock",
        "runs",
        "detection_rate",
        "mean_delay",
        "delay_std",
        "total_false_alarms",
        "mean_false_alarms_per_1000",
    }

    missing = required - set(clock.columns)

    if missing:
        raise ValueError(
            f"Missing columns in clock results: {missing}"
        )

    return clock


# ============================================================
# PLOT 1: DETECTION DELAY
# ============================================================

def plot_detection_delay(summary):

    data = summary[
        summary["scenario"].isin([
            "sudden_offset",
            "downward_drift",
            "gradual_drift",
            "increased_variance",
        ])
    ]

    pivot = data.pivot(
        index="scenario",
        columns="detector",
        values="mean_delay",
    )

    pivot = pivot.reindex(
        index=[
            "sudden_offset",
            "downward_drift",
            "gradual_drift",
            "increased_variance",
        ],
        columns=DETECTOR_ORDER,
    )

    ax = pivot.plot(
        kind="bar",
        figsize=(11, 6),
        width=0.8,
    )

    ax.set_title(
        "Detection Delay Comparison"
    )

    ax.set_xlabel("Scenario")
    ax.set_ylabel("Mean Detection Delay (samples)")

    ax.set_xticklabels(
        [
            "Sudden Offset",
            "Downward Drift",
            "Gradual Drift",
            "Increased Variance",
        ],
        rotation=15,
    )

    ax.legend(title="Detector")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "detection_delay.png",
        dpi=300,
    )

    plt.close()


# ============================================================
# PLOT 2: DETECTION RATE
# ============================================================

def plot_detection_rate(summary):

    data = summary[
        summary["scenario"].isin([
            "sudden_offset",
            "downward_drift",
            "gradual_drift",
            "increased_variance",
        ])
    ]

    pivot = data.pivot(
        index="scenario",
        columns="detector",
        values="detection_rate",
    )

    pivot = pivot.reindex(
        index=[
            "sudden_offset",
            "downward_drift",
            "gradual_drift",
            "increased_variance",
        ],
        columns=DETECTOR_ORDER,
    )

    ax = pivot.plot(
        kind="bar",
        figsize=(11, 6),
        width=0.8,
    )

    ax.set_title(
        "Detection Rate Comparison"
    )

    ax.set_xlabel("Scenario")
    ax.set_ylabel("Detection Rate (%)")

    ax.set_ylim(0, 110)

    ax.set_xticklabels(
        [
            "Sudden Offset",
            "Downward Drift",
            "Gradual Drift",
            "Increased Variance",
        ],
        rotation=15,
    )

    ax.legend(title="Detector")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "detection_rate.png",
        dpi=300,
    )

    plt.close()


# ============================================================
# PLOT 3: FALSE ALARMS
# ============================================================

def plot_false_alarms(summary):

    data = summary[
        summary["scenario"].isin([
            "normal",
            "normal_variance_control",
        ])
    ]

    pivot = data.pivot(
        index="scenario",
        columns="detector",
        values="total_false_alarms",
    )

    pivot = pivot.reindex(
        index=[
            "normal",
            "normal_variance_control",
        ],
        columns=DETECTOR_ORDER,
    )

    ax = pivot.plot(
        kind="bar",
        figsize=(10, 6),
        width=0.8,
    )

    ax.set_title(
        "False Alarms Under Normal Conditions"
    )

    ax.set_xlabel("Control Scenario")
    ax.set_ylabel("Total False Alarms")

    ax.set_xticklabels(
        [
            "Normal",
            "Normal Variance Control",
        ],
        rotation=0,
    )

    ax.legend(title="Detector")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "false_alarms.png",
        dpi=300,
    )

    plt.close()


# ============================================================
# CREATE TEXT REPORT
# ============================================================

def create_text_report(summary, clock):

    lines = []

    lines.append("=" * 65)
    lines.append("FINAL SENSOR DRIFT DETECTION REPORT")
    lines.append("=" * 65)

    lines.append("")
    lines.append("DETECTORS")
    lines.append("- ADWIN")
    lines.append("- Page-Hinkley")
    lines.append("- Kolmogorov-Smirnov Test")

    lines.append("")
    lines.append("EVALUATION")
    lines.append("- Independent seeds: 2000-2009")
    lines.append("- ADWIN clock: 1")
    lines.append("- ADWIN delta: 0.002")
    lines.append("- KS window size: 30")
    lines.append("- KS significance level: 0.01")

    lines.append("")
    lines.append("IMPORTANT METHODOLOGICAL NOTE")
    lines.append(
        "ADWIN and Page-Hinkley process observations sequentially."
    )
    lines.append(
        "The KS implementation compares consecutive non-overlapping "
        "windows of 30 observations."
    )
    lines.append(
        "Therefore, detection delays are affected by different "
        "detection schedules and are not perfectly equivalent."
    )

    lines.append("")
    lines.append("DETECTOR SUMMARY")
    lines.append("-" * 65)

    lines.append(
        summary.to_string(index=False)
    )

    lines.append("")
    lines.append("CLOCK COMPARISON")
    lines.append("-" * 65)

    lines.append(
        clock.to_string(index=False)
    )

    lines.append("")
    lines.append("INTERPRETATION")
    lines.append(
        "The results describe the tested synthetic scenarios and "
        "parameter configurations."
    )
    lines.append(
        "They do not establish universal superiority or guarantee "
        "performance on real sensor traffic."
    )

    report_path = OUTPUT_DIR / "comparison_summary.txt"

    report_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("\nChecking input files...")

    check_input_files()

    print("Loading detector results...")

    detailed = load_detector_results()

    print("Creating final summary...")

    summary = create_summary(detailed)

    print("Loading clock comparison...")

    clock = load_clock_results()

    # Save combined detailed and summary results.
    detailed.to_csv(
        OUTPUT_DIR / "all_detector_detailed_results.csv",
        index=False,
    )

    summary.to_csv(
        OUTPUT_DIR / "final_comparison.csv",
        index=False,
    )

    clock.to_csv(
        OUTPUT_DIR / "clock_comparison.csv",
        index=False,
    )

    print("Generating charts...")

    plot_detection_delay(summary)
    plot_detection_rate(summary)
    plot_false_alarms(summary)

    print("Creating text report...")

    create_text_report(summary, clock)

    print("\n" + "=" * 60)
    print("FINAL COMPARISON COMPLETED")
    print("=" * 60)

    print("\nFINAL DETECTOR SUMMARY:")
    print(summary.to_string(index=False))

    print("\nCLOCK COMPARISON:")
    print(clock.to_string(index=False))

    print("\nAll outputs saved in:")
    print(OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()