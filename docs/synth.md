# synth

**Purpose.** A simple simulated structure that produces acceleration records with a known frequency shift. It is the only test data in this repository. Every record it makes is tagged `SYNTHETIC`. The repository has not been validated on measured building data.

**Inputs.** A `SynthStructure` (floor masses, storey stiffnesses, damping ratio), a seed, a duration and sample rate, and a fractional frequency `shift`.

**Model (derivation).** A shear building with `n` floors has mass matrix `M = diag(m_i)` and tridiagonal stiffness matrix `K` built from storey stiffnesses `k_i`:

```
K[i,i] = k_i + k_(i+1),   K[i,i+1] = K[i+1,i] = -k_(i+1),   K[n,n] = k_n
```

The undamped natural frequencies solve `K phi = w^2 M phi`, giving `f_j = w_j / (2 pi)` and mode shapes `phi_j`. Multiplying every `k_i` by `(1 + s)^2` multiplies every `f_j` by exactly `1 + s`, so `s` is the known fractional shift.

With independent white-noise forces on every floor, the modal force is `p_j = phi_j . F`. Each modal acceleration `q_j''` is `p_j` passed through `s^2 / (s^2 + 2 zeta w_j s + w_j^2)`, discretised by zero-order hold so the poles sit exactly at the true frequency. The roof acceleration is `sum_j phi_(roof,j) q_j''`. The x axis carries this plus white sensor noise (a fraction of the signal standard deviation); y and z carry sensor noise only. The first 30 s are discarded as start-up.

**Constants.** Floor mass 1e5 kg, storey stiffness 8e7 N/m, damping ratio 0.02 and sensor noise fraction 0.05 are all `ILLUSTRATIVE`. They give frequencies near 2.0, 5.6 and 8.1 Hz and describe no real building.

**Outputs.** `simulate` returns an `AccelRecord` (`SYNTHETIC`, no temperature column). `true_frequencies_hz` returns the exact model frequencies. `with_gap` and `with_clipping` return damaged copies so the data-quality warnings can be tested; nothing is repaired afterwards. Randomness is set entirely by the seed.

**Uncertainty.** The simulation is exact for the model, so the true frequencies carry no uncertainty. What the model leaves out (non-linearity, soil, true noise sources) is not represented, which is why synthetic results say nothing about a real building.

**Example.** Run by the test suite.

```python example
import numpy as np

from civic_monitor.identify import identify
from civic_monitor.synth import SynthStructure, simulate, true_frequencies_hz

structure = SynthStructure()
record = simulate(structure, seed=1, duration_s=900.0, shift=-0.03)
estimate = identify(record, seed=1)
truth = true_frequencies_hz(structure, shift=-0.03)
found = np.array([q.value for q in estimate.frequencies])
assert np.allclose(found, truth, rtol=0.01)
assert record.provenance.value == "SYNTHETIC"
```
