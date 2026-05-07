"""Exact two-sided binomial test.

Standard formulation: under H0 of p=p0, P(X=k) = C(n,k) p0^k (1-p0)^(n-k).
Two-sided p-value = sum of P(X=k) for all k with P(X=k) <= P(X=k_obs).
"""
from __future__ import annotations

import math


def _log_choose(n: int, k: int) -> float:
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def _log_pmf(k: int, n: int, p: float) -> float:
    if p <= 0:
        return 0.0 if k == 0 else float("-inf")
    if p >= 1:
        return 0.0 if k == n else float("-inf")
    return _log_choose(n, k) + k * math.log(p) + (n - k) * math.log(1 - p)


def binomial_test(k: int, n: int, p0: float = 0.5) -> dict:
    """Exact two-sided binomial test.

    Returns dict with: statistic (k/n), p_value, n.
    """
    if n == 0:
        return {"statistic": 0.0, "p_value": 1.0, "n": 0, "k": 0}
    obs_log = _log_pmf(k, n, p0)
    if obs_log == float("-inf"):
        # observed value impossible under H0 — p-value = 0
        return {"statistic": k / n, "p_value": 0.0, "n": n, "k": k}
    p_total = 0.0
    for i in range(0, n + 1):
        log_p = _log_pmf(i, n, p0)
        if log_p == float("-inf"):
            continue
        if log_p <= obs_log + 1e-12:
            p_total += math.exp(log_p)
    return {
        "statistic": k / n,
        "p_value": min(1.0, max(0.0, p_total)),
        "n": n,
        "k": k,
    }
