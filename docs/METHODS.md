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
- Parabolic refinement: with `y = ln P` at grid points `k-1, k, k+1`, the peak lies at `f_k + 0.5 (y_{k-1} - y_{k+1}) / (y_{k-1} - 2 y_k + y_{k+1}) * df`, shift limited to half a bin.
- Search band for mode `j`: `f_j +/- min(0.15 f_j, 0.4 |f_j - f_nearest|)` (`DEFAULT` fractions).
- Bootstrap: draw window counts `c ~ Multinomial(n_w, 1/n_w)` and use `P* = (c . P_w) / n_w`; repeat 200 times (`DEFAULT`); the peak search is repeated on each `P*`. Interval = central percentile interval at the stated level; `std_dev` is the sample standard deviation of the draws.

## baseline

- Model per mode: `f_w = mu + b (T_w - T_ref) + e_w`, `e_w ~ N(0, sigma^2)`, `T_ref = mean(T_w)`; `b` only if `max T - min T >= 1 degC` (`DEFAULT`).
- With design matrix `X`, `beta_hat = (X'X)^-1 X'y`, `RSS = |y - X beta_hat|^2`, `nu = n - p`.
- Posterior under a flat prior on `beta` and `p(sigma^2) ~ 1/sigma^2`: `sigma^2 = RSS / chi2_nu`; `beta | sigma^2 ~ N(beta_hat, sigma^2 (X'X)^-1)`.
