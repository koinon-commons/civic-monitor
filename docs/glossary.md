# Glossary

**Alarm probability.** The probability above which a mode raises an alarm. Default 0.95 (`DEFAULT`).

**Ambient vibration.** Vibration of a structure under normal loads such as wind and traffic, with no applied force.

**Assessment.** The shared `koinon_schema` record that holds results, inputs, provenance, method name and version, and the seed.

**Baseline.** The reference distribution of each natural frequency, built from an initial period assumed to be normal.

**Bootstrap.** Resampling the data with replacement to see how much an estimate varies. Here whole 60 s windows are resampled.

**Change probability.** The posterior probability that a frequency has moved by more than the owner's threshold, relative to the baseline.

**Clipping.** Samples stuck at the sensor's full-scale value. Reported as `CLIPPING`.

**Damping ratio.** The fraction of critical damping, dimensionless. 0.02 in the simulator.

**False-alarm rate.** The probability that the alarm rule fires when nothing has changed, for this baseline, threshold and number of new windows.

**Gap.** A step in the time stamps larger than 1.5 times the median step. Reported as `GAP`; windows containing a gap are skipped.

**Mode.** One of the characteristic vibration patterns of a structure, each with a natural frequency.

**Natural frequency.** A frequency at which a structure tends to vibrate; the mode frequencies are what this package tracks.

<span id="provenance"></span>**Provenance.** A tag on every number saying where it came from: `MEASURED`, `ASSUMED`, `DEFAULT` (a tuning value with no external source), `SYNTHETIC` (simulated data) or `ILLUSTRATIVE` (a placeholder constant). Derived numbers take the least direct tag among their inputs.

**Quantity.** The `koinon_schema` type for a number: value, unit, provenance, standard deviation, samples and interval.

**Shear building.** An idealised building whose floors are rigid masses joined by storey stiffnesses. The simulator uses one.

**Threshold.** The relative frequency shift, as a fraction, above which the owner counts a change.

**Welch spectrum.** A power spectral density estimate made by averaging tapered, overlapping segments.

**Window.** A consecutive 60 s stretch of a record, the unit that is analysed and resampled.
