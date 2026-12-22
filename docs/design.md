# Design choices

Short reasons for the choices that a user is most likely to question. Equations are in [Methods](METHODS.md).

**Windows are the resampling unit.** `identify` bootstraps whole 60 s windows, not samples, because samples inside a window are strongly correlated and resampling them would give an interval that is far too narrow.

**Three axes are summed.** The spectra of the three axes are added, so a mode visible on any axis is found. This means the package does not report mode shapes.

**The timestamps decide the sample rate.** `identify` uses the rate implied by the median timestamp step, not the stated rate, because the time axis is what the data record. `ingest` reports the mismatch.

**Peaks are refined on the velocity spectrum.** For a damped mode driven by white force, the acceleration spectrum peaks about `zeta^2` above the natural frequency, while the acceleration spectrum divided by `f^2` peaks at it. At 2 % damping that is about 0.04 % of the frequency from damping alone; measured on the simulator, damping and spectral-grid effects together gave a bias of about 0.1 %, roughly 0.3 standard errors for mode 1.

**The interval is widened for few windows.** The raw percentile interval of a window bootstrap is too narrow with 15 windows. Measured coverage was 0.89, 0.95 and 0.99 by mode in the first release and is 0.937, 0.948 and 0.961 since the widening factor and 1000 resamples were added (see [Verification](verification.md)).

**Flat prior for the baseline.** The baseline uses a flat prior on the coefficients and a `1/sigma^2` prior on the variance, so that no prior constant has to be invented without a source.

**Baseline scatter includes estimation noise.** The window-to-window scatter contains spectral-estimation noise as well as any real variation. `change` divides it by the square root of the number of new windows when comparing period means.

**The threshold has no default.** What counts as a change is the owner's decision, so `detect_change` requires `threshold`. The alarm probability, 0.95, is a `DEFAULT` that you can change.

**The false-alarm rate is computed from the model alone.** It averages over the baseline's own posterior uncertainty, so a thin baseline gives a larger stated false-alarm rate.

**Every constant is tagged.** A number with no source is a tuning default (`DEFAULT`) or an illustrative value (`ILLUSTRATIVE`). Nothing in the code is taken from a paper or a standard without a source file, and currently nothing is.

**`check_all` exists so simulated records are checked like files.** `ingest` calls it, and `synth` output can be passed to it.
