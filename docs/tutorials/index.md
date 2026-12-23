# Tutorials

Five tutorials, each a Jupyter notebook. Tutorials 1 to 4 run on **SYNTHETIC** data; Tutorial 5 runs on **REAL** (`MEASURED`) data from a public record. The cells run in order, the outputs stored in each notebook were captured by running them (`scripts/docs/run_notebooks.py`), and the test suite executes every cell. You can download a notebook from the repository and run it yourself.

| Tutorial | You learn |
|---|---|
| [1. A first assessment](01_first_assessment.ipynb) | the whole pipeline: simulate, identify, baseline, change, report |
| [2. Data quality](02_data_quality.ipynb) | the CSV format, gaps, clipping, sample-rate checks, refusal on too little data |
| [3. Thresholds and false alarms](03_thresholds_and_false_alarms.ipynb) | how the owner's threshold and the baseline change the answer |
| [4. Temperature](04_temperature.ipynb) | fitting and using a temperature term |
| [5. Real data, Granada](05_real_data_granada.ipynb) | the pipeline on two excerpts of a historic building's record (CC-BY-4.0), and where it breaks |

Everything is small enough to run on a laptop CPU. Tutorial 1 takes a few seconds.
