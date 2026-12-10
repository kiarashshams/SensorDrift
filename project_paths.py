from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent

# Dataset directories
DATASETS_DIR = PROJECT_ROOT / "datasets"
SYNTHETIC_DATASETS_DIR = DATASETS_DIR / "synthetic"
EXPERIMENTAL_DATASETS_DIR = (
    SYNTHETIC_DATASETS_DIR / "experimental_datasets"
)
ONLINE_DATASETS_DIR = (
    DATASETS_DIR / "online" / "online_experiment_datasets"
)

# Results root
RESULTS_DIR = PROJECT_ROOT / "results"

# Result categories
INITIAL_RESULTS_DIR = RESULTS_DIR / "initial"
CALIBRATION_RESULTS_DIR = RESULTS_DIR / "calibration"
ONLINE_ESTIMATION_RESULTS_DIR = RESULTS_DIR / "online_estimation"
WARMUP_RESULTS_DIR = RESULTS_DIR / "warmup_analysis"
MATCHED_FAR_RESULTS_DIR = RESULTS_DIR / "matched_far"
SENSITIVITY_RESULTS_DIR = RESULTS_DIR / "sensitivity"
DIAGNOSTICS_RESULTS_DIR = RESULTS_DIR / "diagnostics"

# Figures
INITIAL_FIGURES_DIR = INITIAL_RESULTS_DIR / "figures"
