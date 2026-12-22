# FAQ

**Does this tell me whether my building is safe?**
No. It reports the probability that natural frequencies have shifted by more than a threshold you choose. It never states a safety verdict, and the test suite checks that no verdict phrases appear.

**Has it been tested on real buildings?**
No. All test data are simulated. See [Limitations](limitations.md).

**What sensors do I need?**
Any accelerometer that logs time-stamped samples on three axes at a steady rate, written to the [CSV format](howto/own_data.md). The identification band runs from 0.5 Hz to 40 % of the sample rate, so a 50 Hz rate covers modes up to 20 Hz.

**How long a record do I need?**
At least six valid 60 s windows, so six minutes with no gaps; the code refuses fewer. The interval narrows as windows are added (see the figure on the [Verification](verification.md) page), so fifteen minutes or more is better.

**Why is there no default threshold?**
Because what counts as a meaningful change is the owner's decision. A 2 % threshold is used in the tutorials as an example only.

**My baseline period was unusual. What now?**
Build a new baseline from a period you consider normal. The baseline is only a statement about the period it was built from.

**What does the false-alarm rate mean?**
If nothing had changed, the fraction of simulated periods, drawn from the baseline posterior, in which the alarm rule would fire for this threshold and this number of new windows. Zero means too small to see in the number of simulations used.

**Why does `identify` raise an error instead of returning something?**
With too few valid windows an interval would be meaningless. The package prefers to stop.

**Can I use it with a different structure type?**
The identification works on any ambient-vibration record with clear spectral peaks. The simulator is a shear building only to supply test data.

**Does the report need internet access?**
No. It is a single HTML file with an inline SVG trend.

**Why does the SYNTHETIC banner appear?**
Any result computed from simulated or illustrative input carries the banner so it cannot be mistaken for a measurement.

**How do I cite it?**
See `CITATION.cff`.
