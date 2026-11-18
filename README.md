\# Sensor Drift Detection in Edge IoT Systems



\## Overview



This project investigates online sensor drift detection in edge IoT environments, with a focus on evaluating statistical change detection algorithms for streaming sensor data.



The experimental work compares three approaches:



\- \*\*ADWIN\*\* — Adaptive Windowing for detecting changes in streaming data.

\- \*\*Page-Hinkley\*\* — A sequential statistical method for detecting changes in the mean.

\- \*\*Kolmogorov–Smirnov (KS) Test\*\* — A two-sample statistical test for detecting distributional changes.



The experiments use reproducible synthetic sensor datasets to evaluate detection performance under different types of changes.



\## Objectives



The main objectives are to:



1\. Generate reproducible sensor data under different operating conditions.

2\. Simulate sudden, gradual, and variance-related changes.

3\. Evaluate ADWIN and Page-Hinkley using multiple random seeds.

4\. Compare detector performance using detection rate, detection delay, and false alarms.

5\. Investigate the effect of ADWIN's `clock` parameter.

6\. Explore the KS test as an additional distribution-based detection approach.

7\. Investigate how these methods could be integrated into an edge IoT environment based on Stack4Things.



\## Experimental Scenarios



The experimental dataset contains 250 samples per scenario.



| Scenario | Description |

|---|---|

| Normal | Stable sensor readings with Gaussian noise. |

| Sudden Offset | A sudden increase of approximately 1.0 unit after the change point. |

| Gradual Drift | A gradual increase from the change point until the end of the stream. |

| Downward Drift | A sudden decrease in the sensor reading. |

| Increased Variance | Increased noise variance after the change point. |

| Normal Variance Control | A stable control scenario used to evaluate false alarms on transformed variance data. |



The baseline sensor value is 24.0, with an initial noise standard deviation of 0.12.



The change point is at zero-based index 125 (sample 126).



\## Detection Methods



\### 1. ADWIN



ADWIN maintains an adaptive window and compares subwindows to identify statistically significant changes.



The final comparative evaluation uses:



\- `delta = 0.002`

\- `clock = 1`



A separate experiment compares `clock = 1` and `clock = 32` to investigate the effect of checking frequency on detection delay.



\### 2. Page-Hinkley



Page-Hinkley is evaluated on both raw sensor readings and transformed variance-related data.



The final configurations are:



\- Raw sensor data: threshold = 5

\- Normalized squared deviations: threshold = 75

\- `min\_instances = 30`

\- `delta = 0.005`

\- `alpha = 0.9999`



Different thresholds are used because mean-shift detection and variance-change detection operate on different input representations.



\### 3. Kolmogorov–Smirnov Test



The KS detector compares two consecutive non-overlapping windows of 30 samples.



A change is reported when the two-sample KS test returns:



`p-value < 0.01`



The detector evaluates changes at test-window boundaries. Consequently, its detection delay is influenced by the window size and evaluation schedule.



\## Evaluation Methodology



The experiments use multiple random seeds to reduce dependence on a single generated dataset.



| Experiment | Seeds |

|---|---|

| Initial detector tuning | 42, 100, 200, 300, 400 |

| ADWIN clock comparison | 1000–1009 |

| Final detector evaluation | 2000–2009 |



The final evaluation uses seeds separate from the initial tuning experiments.



\### Evaluation Metrics



\- \*\*Detection Rate:\*\* Percentage of experimental runs in which a detector identifies the change.

\- \*\*Detection Delay:\*\* Number of samples between the change point and the first detected alarm.

\- \*\*False Alarms:\*\* Alarms raised before the actual change point.

\- \*\*False Alarm Run Rate:\*\* Percentage of runs containing at least one pre-change false alarm.



Repeated alarms after a change are also recorded separately where applicable.



\## Final Experimental Results



The following results summarize the final synthetic-data evaluation.



| Scenario | Detector | Detection Rate | Mean Detection Delay |

|---|---|---:|---:|

| Sudden Offset | ADWIN | 100% | 14.6 |

| Sudden Offset | Page-Hinkley | 100% | 4.1 |

| Sudden Offset | KS Test | 100% | 24 |

| Downward Drift | ADWIN | 100% | 14.6 |

| Downward Drift | Page-Hinkley | 100% | 4.1 |

| Downward Drift | KS Test | 100% | 24 |

| Gradual Drift | ADWIN | 100% | 62.8 |

| Gradual Drift | Page-Hinkley | 100% | 33.5 |

| Gradual Drift | KS Test | 100% | 42 |

| Increased Variance | ADWIN | 100% | 8.5 |

| Increased Variance | Page-Hinkley | 100% | 6.0 |

| Increased Variance | KS Test | 70% | 24 |



No pre-change false alarms were observed in the reported final evaluation.



\*\*Important:\*\* These results are specific to the synthetic datasets, selected parameters, and experimental setup. They do not establish universal detector performance or validate the methods on real sensor traffic.



The KS detector evaluates changes at window boundaries, so its detection delay is not directly equivalent to the sample-level detectors.



\## ADWIN Clock Comparison



A separate experiment compares ADWIN with `clock = 1` and `clock = 32`, using the same delta and datasets.



| Scenario | Clock = 1 | Clock = 32 |

|---|---:|---:|

| Sudden Offset | 14.6 | 34.0 |

| Gradual Drift | 62.6 | 66.0 |

| Increased Variance | 10.5 | 40.4 |



Values represent mean detection delay in samples.



In these experiments, `clock = 1` reduces detection delay, particularly for sudden changes and increased variance. The computational overhead of more frequent checks has not yet been measured.



\## Repository Structure



```text

SensorDrift/

│

├── generate\_dataset.py

├── generate\_experimental\_dataset.py

│

├── run\_adwin.py

├── run\_adwin\_variance.py

├── final\_adwin\_experiments.py

├── final\_detector\_evaluation.py

│

├── compare\_detectors.py

├── compare\_detectors\_extended.py

├── compare\_detectors\_diagnostic.py

├── compare\_adwin\_clock.py

├── compare\_ks\_test.py

│

├── build\_final\_comparison.py

│

├── plot\_adwin.py

├── plot\_sensor\_scenarios.py

├── plot\_final\_results.py

│

├── sensor\_drift\_dataset.csv

├── experimental\_datasets/

├── clock\_comparison/

├── detector\_comparison/

├── detector\_comparison\_extended/

├── detector\_comparison\_diagnostic/

├── final\_evaluation/

├── ks\_comparison/

├── final\_report/

│

├── requirements.txt

└── README.md

```



\## Installation



Python 3.12 is used for the current experimental environment.



Clone the repository:



```bash

git clone <REPOSITORY\_URL>

cd SensorDrift

```



Install dependencies:



```bash

python -m pip install -r requirements.txt

```



\## Reproducing the Experiments



Generate an experimental dataset:



```bash

python generate\_experimental\_dataset.py --seed 42

```



Run the ADWIN clock comparison:



```bash

python compare\_adwin\_clock.py

```



Run the detector tuning experiments:



```bash

python compare\_detectors.py

```



Run the final detector evaluation:



```bash

python final\_detector\_evaluation.py

```



Run the KS comparison:



```bash

python compare\_ks\_test.py

```



Build the combined comparison report:



```bash

python build\_final\_comparison.py

```



The scripts generate CSV files and figures in their corresponding output directories.



\## Dependencies



The main dependencies are:



\- NumPy

\- Pandas

\- River 0.26.1

\- Matplotlib

\- SciPy



See `requirements.txt` for the dependency list.



\## Current Project Status



\### Completed



\- Synthetic sensor dataset generation.

\- Initial ADWIN experiments.

\- ADWIN clock comparison.

\- Page-Hinkley parameter tuning.

\- ADWIN and Page-Hinkley final evaluation.

\- Preliminary KS test evaluation.

\- CSV result generation and comparison plots.

\- Combined experimental report.



\### Remaining Work



\- Investigate the Lightning-rod side of the Stack4Things architecture.

\- Observe actual WAMP traffic on Crossbar using a subscriber while a plugin is running.

\- Document the data path and findings, including unsuccessful investigation attempts.

\- Investigate the integration of the detection approach into the edge IoT environment.



\## Limitations



\- Current detector comparisons are based on synthetic sensor data.

\- Results depend on the selected scenarios, parameters, and window sizes.

\- The KS test uses fixed-size windows and does not evaluate every individual sample.

\- ADWIN's computational overhead at `clock = 1` has not been benchmarked.

\- Real-world integration and validation with Stack4Things are still ongoing.



\## License



To be defined.

