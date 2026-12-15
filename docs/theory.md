# Theory

This page states the method behind each stage with its equations and the reasons for each choice. All constants are tuning defaults (`DEFAULT`) or `ILLUSTRATIVE` simulation values; none comes from a measured building. The stage-by-stage formulas with every default are in [Methods](METHODS.md).

## 1. Structural model used for simulation

A shear building with \(n\) floors has mass matrix \(M\) and tridiagonal stiffness matrix \(K\). Its natural frequencies and mode shapes solve the generalised eigenproblem

\[
K\,\phi_j = \omega_j^2\, M\,\phi_j,\qquad f_j = \frac{\omega_j}{2\pi}.
\]

Scaling every storey stiffness by \((1+s)^2\) scales every frequency by exactly \(1+s\), so a simulated change of known size can be injected. Each mode is a damped resonator with transfer function

\[
H_j(s) = \frac{s^2}{s^2 + 2\zeta\omega_j s + \omega_j^2},
\]

discretised exactly by a zero-order hold, driven by independent white forces on every floor. The roof acceleration is \(\sum_j \phi_{\text{roof},j}\,\ddot q_j\) plus white sensor noise.

![Mode shapes of the simulated structure](_static/img/mode_shapes.png)

## 2. Identifying natural frequencies

Each record is cut into windows of \(W\) seconds. In window \(w\) a Welch estimate gives the one-sided power spectral density summed over the three axes, \(P_w(f)\). The mean spectrum is \(P(f)=\tfrac1{n_w}\sum_w P_w(f)\).

For a mode driven by white force, the acceleration spectrum peaks near \(\omega_n/\sqrt{1-2\zeta^2}\), slightly above the natural frequency, whereas the velocity spectrum \(V(f)=P(f)/f^2\) peaks at \(\omega_n\). Peaks are therefore refined on \(V\) with a parabola through \(\ln V\) at three grid points:

\[
\hat f = f_k + \frac{\Delta f}{2}\,\frac{y_{k-1}-y_{k+1}}{y_{k-1}-2y_k+y_{k+1}},\qquad y=\ln V.
\]

![Spectra with identified peaks](_static/img/spectra.png)

**Uncertainty.** Whole windows are resampled with replacement (multinomial counts), the peak search is repeated, and the central percentile interval is widened about the peak by

\[
c=\sqrt{\tfrac{n}{n-1}}\,\frac{t_{p,\,n-1}}{z_p},\qquad p=\tfrac{1+\text{level}}2,
\]

to undo the shrinkage of a bootstrap spread and to allow for few windows. Measured coverage on simulated records is 0.949 pooled for a nominal 0.95 (see the README).

## 3. Baseline posterior

For each mode the window frequencies follow

\[
f_w = \mu + b\,(T_w - T_{\text{ref}}) + \varepsilon_w,\qquad \varepsilon_w\sim\mathcal N(0,\sigma^2),
\]

with the temperature term only if the baseline spans at least 1 degree C. Under a flat prior on the coefficients and \(p(\sigma^2)\propto 1/\sigma^2\), the posterior is

\[
\sigma^2 = \frac{\text{RSS}}{\chi^2_\nu},\qquad \beta\mid\sigma^2\sim\mathcal N\big(\hat\beta,\ \sigma^2 (X^\top X)^{-1}\big),
\]

and posterior draws carry the uncertainty about the baseline into every later comparison.

## 4. Change probability

For a new period with window frequencies \(y_1,\dots,y_m\) (mean \(\bar y\)), each baseline draw \((\mu_0,b_0,s_0)\) gives

\[
\mu_{\text{new}} = \bar y - b_0\,\Delta T + \frac{s_0}{\sqrt m}\,z,\qquad d=\frac{\mu_{\text{new}}}{\mu_0}-1,
\]

and the reported probability is \(P(|d|>\theta)\) for the owner's threshold \(\theta\). An alarm needs this to exceed 0.95. The false-alarm rate is estimated by simulating "nothing changed" periods from the baseline posterior and counting how often the alarm rule fires.

![Posterior of the shift and change probability](_static/img/posteriors.png)

## 5. What the probability means

It is a statement about the model above and about this sensor's natural frequencies only. It excludes sensor bias and model error, and a change in frequency can be caused by temperature, occupancy or boundary conditions as well as by damage. It is a prompt for an engineer to inspect, never a verdict on whether a building is fit for use.

## References

- Welch, P. D. (1967). The use of fast Fourier transform for the estimation of power spectra. *IEEE Trans. Audio Electroacoust.* 15(2), 70-73.
- Efron, B. and Tibshirani, R. J. (1993). *An Introduction to the Bootstrap.* Chapman and Hall.
- Brincker, R. and Ventura, C. (2015). *Introduction to Operational Modal Analysis.* Wiley.
- Gelman, A. et al. (2013). *Bayesian Data Analysis*, 3rd ed. CRC Press (conjugate regression posterior).
- Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *J. Amer. Statist. Assoc.* 22, 209-212.
