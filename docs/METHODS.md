# Methods

Every equation implemented so far. No constant comes from a paper, code or standard: every number below is a tuning default tagged `DEFAULT`, so no file in `sources/` is needed.

## ingest

- Median step `dt_med = median(diff(t))`. A gap is a step `> 1.5 dt_med` (`DEFAULT`). Missing samples `= round(step / dt_med) - 1`.
- Clipping: on each axis, count samples with `|a| >= L (1 - 1e-9)` where `L` is the known full scale, or the largest `|a|` on that axis if unknown. Warn if the count `>= 3` (`DEFAULT`).
- Rate: `f_est = 1 / dt_med`. `SAMPLE_RATE_MISMATCH` if `|f_est - f_stated| / f_stated > 0.01` (`DEFAULT`). `SAMPLE_RATE_DRIFT` if the medians of the first and second halves of the steps imply rates differing by more than 1 % of the first.

## identify

- Windows of length `W` = 60 s (`DEFAULT`), skipped if shorter than expected by more than 2 samples or if any step exceeds `1.5 / f_s`.
- Per window: Welch estimate of the one-sided power spectral density of each axis, Hann taper, segments of 30 s (`DEFAULT`) with 50 % overlap, constant detrend; the three axis spectra are summed: `P_w(f) = sum_axes P_w,axis(f)`.
- Mean spectrum `P(f) = mean_w P_w(f)`. Peaks of `P` in the band `[0.5 Hz, 0.4 f_s]` (`DEFAULT`) are ranked by topographic prominence; the top `n_modes` are kept.
- Velocity spectrum `V(f) = P(f) / f^2`. For a mode with damping ratio `zeta` driven by white force, the acceleration spectrum peaks at `w_n / sqrt(1 - 2 zeta^2)`, above the natural frequency by a factor of about `1 + zeta^2`, whereas `V` peaks exactly at `w_n`. Refinement and the bootstrap use `V`; the stored `mean_psd` stays the acceleration spectrum.
- Parabolic refinement: with `y = ln V` at grid points `k-1, k, k+1`, the peak lies at `f_k + 0.5 (y_{k-1} - y_{k+1}) / (y_{k-1} - 2 y_k + y_{k+1}) * df`, shift limited to half a bin.
- Search band for mode `j`: `f_j +/- min(0.15 f_j, 0.4 |f_j - f_nearest|)` (`DEFAULT` fractions).
- Bootstrap: draw window counts `c ~ Multinomial(n_w, 1/n_w)` and use `P* = (c . P_w) / n_w`; repeat 1000 times (`DEFAULT`); the peak search is repeated on each `P*`. `std_dev` is the sample standard deviation of the draws.
- Interval: central percentile interval `[q_lo, q_hi]` of the draws at the stated level, widened about the peak `f_hat`: `[f_hat - c (f_hat - q_lo), f_hat + c (q_hi - f_hat)]` with `c = sqrt(n / (n - 1)) t_(p, n-1) / z_p`, `n` the number of windows, `p = (1 + level) / 2`, `t_(p, n-1)` the Student quantile and `z_p` the normal quantile. The first factor undoes the shrinkage of a spread measured by resampling `n` windows with replacement; the second allows for the spread itself being estimated from only `n` windows. For `n = 15` and level 0.95, `c = 1.13`.

## baseline

- Model per mode: `f_w = mu + b (T_w - T_ref) + e_w`, `e_w ~ N(0, sigma^2)`, `T_ref = mean(T_w)`; `b` only if `max T - min T >= 1 degC` (`DEFAULT`).
- With design matrix `X`, `beta_hat = (X'X)^-1 X'y`, `RSS = |y - X beta_hat|^2`, `nu = n - p`.
- Posterior under a flat prior on `beta` and `p(sigma^2) ~ 1/sigma^2`: `sigma^2 = RSS / chi2_nu`; `beta | sigma^2 ~ N(beta_hat, sigma^2 (X'X)^-1)`.

## change

- New period: window frequencies `y_1..y_m` of one mode, mean `ybar`, mean temperature `Tbar`. Baseline draws `(mu0, b0, s0)` from `baseline`; `dT = Tbar - T_ref` if a slope was fitted, else 0.
- Posterior of the new mean: `mu_new = ybar - b0 dT + (s0 / sqrt(m)) z`, `z ~ N(0, 1)`, one draw per baseline draw. Window scatter is taken from the baseline (assumed unchanged).
- Relative shift: `d = mu_new / mu0 - 1`. Change probability: `P(|d| > theta)`, with `theta` the owner's threshold (no default). Alarm if the probability exceeds `p_alarm = 0.95` (`DEFAULT`).
- False-alarm rate: draw a "true" `(mu_t, b_t, s_t)` from the baseline posterior, simulate `ybar_sim = mu_t + b_t dT + (s_t / sqrt(m)) z`, compute the change probability as above and record whether it exceeds `p_alarm`. The rate is the fraction of 2000 simulations (`DEFAULT`) that fire. It averages over the baseline's own uncertainty.
- Monte Carlo interval on a probability `p` from `n` draws: Wilson score interval with `z = 1.959964` (the standard normal 97.5 % point; a defining property of the normal distribution, not a tuned value). Samples are the probabilities of 20 equal batches of draws.

## synth

- `K phi = w^2 M phi` for a shear building; storey stiffnesses scaled by `(1 + s)^2` give frequencies scaled by `1 + s`. Modal acceleration `q'' = s^2 / (s^2 + 2 zeta w s + w^2) p`, discretised by zero-order hold. Roof acceleration `= sum_j phi_(roof,j) q_j''`. All constants `ILLUSTRATIVE` (see `synth.md`).

## Stated coverage (criterion M1)

- `identify` reports a 95 % interval. Measured on 1000 seeded synthetic records (15 windows each, `scripts/measure_m1_coverage.py`), coverage of the true natural frequency was 0.937, 0.948 and 0.961 for modes 1 to 3 (binomial standard errors 0.008, 0.007, 0.006), pooled 0.949 (standard error 0.004).
- Before v0.1.1 the interval was the raw percentile interval of 200 resamples around the acceleration-spectrum peak, and coverage was 0.89, 0.95 and 0.99 by mode. Three causes were found by measurement: the acceleration peak sits `zeta^2` above the natural frequency, plus grid effects, a bias of 0.1 % or about 0.3 standard errors in mode 1; the resampled spread is smaller than the true spread by `sqrt((n - 1) / n)` and is itself noisy with 15 windows; and 200 resamples leave the 2.5 % tails noisy. Velocity-spectrum refinement, the widening factor `c` and 1000 resamples address them.
- M1 tests nominal 0.95 within sampling error: 200 seeded trials per mode, passing if each mode is at least `0.95 - 3 sqrt(0.95 * 0.05 / 200) = 0.904` and the pooled fraction (600 interval checks) is at least `0.95 - 3 sqrt(0.95 * 0.05 / 600) = 0.923`, that is 3 binomial standard deviations below 0.95.
- The result holds for the synthetic structure (`ILLUSTRATIVE`, 2 % damping, 900 s records, white excitation, 5 % sensor noise). On measured buildings, non-white excitation, closely spaced modes and bias of the sensor are not covered by the interval.
