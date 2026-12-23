# Limitations and honesty

Read this before using any output.

## It has not been validated on measured buildings

The only data in this repository are simulated (`SYNTHETIC`). The simulated structure's masses, stiffnesses and damping are `ILLUSTRATIVE`. Calibration results (the 0.949 pooled coverage, the false-alarm test) hold for that simulator. Nothing here says the method works on a real building, and an operator should run it alongside an engineer's judgement for some time before relying on any number.

## What the probability means and does not mean

The change probability is a statement about this model and this sensor's natural frequencies. It excludes sensor bias and model error. A change in frequency can come from temperature, occupancy, boundary conditions, snow load or damage, and the number cannot tell them apart. It is a prompt for an engineer to inspect and never a verdict on whether a building is fit for use.

## Known weaknesses

- **Peak mis-identification.** On an unlucky record `identify` can lock onto a wrong peak (a spurious third mode was seen in one development run). The package does not guard against this. Check the spectrum of any period that raises an alarm. [Tutorial 5](tutorials/05_real_data_granada.ipynb) shows this on real data: two excerpts one hour apart pick different weaker peaks, so modes matched by rank give false alarms on modes 2 and 3, while the clear first mode does not.
- **Closely spaced modes** (within a few spectral bins) are not separated.
- **White-excitation assumption.** Real ambient loading is rarely white, which shifts and broadens peaks. The interval does not include this.
- **Windows assumed roughly independent.** Strong non-stationarity (traffic, machinery cycles) violates this.
- **Straight-line temperature model.** Non-linear temperature effects are not modelled.
- **Baseline scatter assumed unchanged.** `change` uses the baseline's window scatter for the new period.
- **Small false-alarm rates are model values.** A stated rate of 0.000 means below the Monte Carlo resolution of the simulation, not impossible.
- **One sensor at a time.** There is no multi-sensor fusion and no mode shapes.
- **No sensor calibration.** Units are whatever the file uses; only relative frequency change is reported.

## Seeds and platforms

Results are reproducible for a given seed on a given platform and library versions. Exact floating-point digits can differ between operating systems and SciPy versions, so tutorial outputs may differ in the last digit when you re-run them.

## Status

Alpha. Interfaces can change between versions; see the [changelog](changelog.md).
