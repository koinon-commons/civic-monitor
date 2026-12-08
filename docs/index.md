# civic-monitor

Tracks a building's vibration behaviour over time from low-cost accelerometers and reports the probability that its natural frequencies have changed.

**What it is:** a screening aid that tells an engineer when the measured natural frequencies look different from a reference period, with uncertainty.

**What it is not:** a statement about whether a building is fit for use. It has not been validated on measured building data; its only test data is `SYNTHETIC`.

**Pipeline:** `ingest` (read, warn) then `identify` (frequencies) then `baseline` (reference) then `change` (probability and false-alarm rate) then `report` (HTML and `Assessment`). `synth` supplies the simulated test data. One page per module sits beside this one; equations are in `METHODS.md`.
