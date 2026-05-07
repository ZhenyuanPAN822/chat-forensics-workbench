"""AIC comparison across exponential, log-normal, and power-law fits.

References:
- Akaike, H. (1974). A new look at the statistical model identification. IEEE T-AC.
- Clauset, A., Shalizi, C. R., Newman, M. E. J. (2009). Power-law distributions
  in empirical data. SIAM Review, 51(4), 661-703.

For each candidate distribution, we compute the MLE log-likelihood and
AIC = -2 log L + 2 k where k = #parameters.
"""
from __future__ import annotations

import math
import statistics


def fit_exponential(samples: list[float]) -> dict:
    """MLE: lambda = 1/mean."""
    if not samples or any(s < 0 for s in samples):
        return {"name": "exponential", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 1}
    pos = [s for s in samples if s > 0]
    if not pos:
        return {"name": "exponential", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 1}
    mean = sum(pos) / len(pos)
    if mean <= 0:
        return {"name": "exponential", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 1}
    lam = 1.0 / mean
    log_lik = len(pos) * math.log(lam) - lam * sum(pos)
    return {
        "name": "exponential",
        "params": {"lambda": lam},
        "log_lik": log_lik,
        "aic": -2 * log_lik + 2 * 1,
        "k": 1,
    }


def fit_lognormal(samples: list[float]) -> dict:
    pos = [s for s in samples if s > 0]
    if len(pos) < 2:
        return {"name": "lognormal", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 2}
    log_x = [math.log(s) for s in pos]
    mu = statistics.mean(log_x)
    sd = statistics.pstdev(log_x)
    if sd <= 0:
        return {"name": "lognormal", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 2}
    n = len(pos)
    log_lik = (
        -n / 2.0 * math.log(2 * math.pi)
        - n * math.log(sd)
        - sum(log_x)
        - sum((lx - mu) ** 2 for lx in log_x) / (2 * sd * sd)
    )
    return {
        "name": "lognormal",
        "params": {"mu": mu, "sigma": sd},
        "log_lik": log_lik,
        "aic": -2 * log_lik + 2 * 2,
        "k": 2,
    }


def fit_powerlaw(samples: list[float], xmin_pct: float = 0.05) -> dict:
    """Power-law tail fit (Clauset 2009 simplified): for x >= x_min,
    p(x) = (alpha-1)/x_min (x/x_min)^(-alpha)
    MLE: alpha = 1 + n / sum(log(x_i / x_min))
    """
    pos = sorted([s for s in samples if s > 0])
    if len(pos) < 5:
        return {"name": "powerlaw", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 2}
    # x_min = 5th percentile (simplified; Clauset 2009 picks x_min via K-S)
    idx = max(0, int(len(pos) * xmin_pct))
    x_min = pos[idx]
    if x_min <= 0:
        return {"name": "powerlaw", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 2}
    tail = [x for x in pos if x >= x_min]
    if len(tail) < 3:
        return {"name": "powerlaw", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 2}
    log_sum = sum(math.log(x / x_min) for x in tail)
    if log_sum <= 0:
        return {"name": "powerlaw", "params": {}, "log_lik": float("-inf"), "aic": float("inf"), "k": 2}
    alpha = 1 + len(tail) / log_sum
    n_tail = len(tail)
    log_lik = (
        n_tail * math.log(alpha - 1)
        - n_tail * math.log(x_min)
        - alpha * sum(math.log(x / x_min) for x in tail)
    )
    return {
        "name": "powerlaw",
        "params": {"alpha": alpha, "x_min": x_min, "n_tail": n_tail},
        "log_lik": log_lik,
        "aic": -2 * log_lik + 2 * 2,
        "k": 2,
    }


def best_fit(samples: list[float]) -> dict:
    """Return AIC for each candidate + best-name."""
    fits = [
        fit_exponential(samples),
        fit_lognormal(samples),
        fit_powerlaw(samples),
    ]
    best = min(fits, key=lambda f: f["aic"])
    return {
        "fits": fits,
        "best": best["name"],
        "best_aic": best["aic"],
        "delta_aic": {f["name"]: f["aic"] - best["aic"] for f in fits},
    }
