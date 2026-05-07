"""Kolmogorov-Smirnov goodness-of-fit test.

Reference: Massey, F. J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit.
Journal of the American Statistical Association, 46(253), 68-78.

We implement the one-sample K-S statistic D = max|F_n(x) - F(x)| against a
parametric null CDF, with critical values from Massey 1951 Table 1 for small N
and the asymptotic Kolmogorov distribution for large N.
"""
from __future__ import annotations

import math


# Massey 1951 Table 1, alpha=0.05, n -> D_crit
_CRIT_05 = {
    1: 0.975, 2: 0.842, 3: 0.708, 4: 0.624, 5: 0.565,
    6: 0.521, 7: 0.486, 8: 0.457, 9: 0.432, 10: 0.410,
    11: 0.391, 12: 0.375, 13: 0.361, 14: 0.349, 15: 0.338,
    16: 0.328, 17: 0.318, 18: 0.309, 19: 0.301, 20: 0.294,
    25: 0.264, 30: 0.242, 35: 0.230,
}


def _critical_05(n: int) -> float:
    """Critical D at alpha=0.05 from Massey 1951 table or asymptotic."""
    if n in _CRIT_05:
        return _CRIT_05[n]
    if n > 35:
        # Asymptotic: 1.36 / sqrt(n) is the standard alpha=0.05 approximation
        return 1.36 / math.sqrt(n)
    # Linear interpolate between tabulated points
    keys = sorted(_CRIT_05.keys())
    for i in range(len(keys) - 1):
        if keys[i] < n < keys[i + 1]:
            x0, x1 = keys[i], keys[i + 1]
            y0, y1 = _CRIT_05[x0], _CRIT_05[x1]
            return y0 + (y1 - y0) * (n - x0) / (x1 - x0)
    return 1.36 / math.sqrt(max(n, 1))


def _ks_p_value(d: float, n: int) -> float:
    """Asymptotic K-S p-value via Kolmogorov-Smirnov distribution.

    p = 2 * sum_{k=1..inf} (-1)^(k-1) exp(-2 k^2 lambda^2)
    where lambda = (sqrt(n) + 0.12 + 0.11/sqrt(n)) * D
    """
    en = math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)
    lam = en * d
    s = 0.0
    for k in range(1, 101):
        term = ((-1) ** (k - 1)) * math.exp(-2.0 * k * k * lam * lam)
        s += term
        if abs(term) < 1e-12:
            break
    p = 2.0 * s
    return max(0.0, min(1.0, p))


def kstest(samples: list[float], cdf_callable) -> dict:
    """One-sample K-S test against a callable cdf (returns CDF in [0,1]).

    Returns dict with keys: statistic (D), p_value, n, critical_05, rejected_05.
    """
    n = len(samples)
    if n < 2:
        return {
            "statistic": 0.0, "p_value": 1.0, "n": n,
            "critical_05": 1.0, "rejected_05": False,
        }
    sorted_s = sorted(samples)
    d = 0.0
    for i, x in enumerate(sorted_s):
        f_emp_above = (i + 1) / n
        f_emp_below = i / n
        f_theo = cdf_callable(x)
        d_above = abs(f_emp_above - f_theo)
        d_below = abs(f_emp_below - f_theo)
        d = max(d, d_above, d_below)
    crit = _critical_05(n)
    p = _ks_p_value(d, n)
    return {
        "statistic": d,
        "p_value": p,
        "n": n,
        "critical_05": crit,
        "rejected_05": d > crit,
    }


def exponential_cdf(rate: float):
    """Returns a CDF callable for Exponential(rate)."""
    def cdf(x: float) -> float:
        if x <= 0:
            return 0.0
        return 1.0 - math.exp(-rate * x)
    return cdf
