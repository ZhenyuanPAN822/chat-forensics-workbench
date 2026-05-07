"""Direct DFT for small N (24-bin diurnal histograms).

Reference: Cooley, J. W., Tukey, J. W. (1965). An algorithm for the machine
calculation of complex Fourier series.

At N=24 we compute DFT directly; speed is irrelevant.
"""
from __future__ import annotations

import cmath
import math


def dft(x: list[float]) -> list[complex]:
    """Direct DFT: H[m] = sum_k x[k] exp(-2 pi i m k / N)."""
    n = len(x)
    out = []
    for m in range(n):
        s = 0.0 + 0.0j
        for k in range(n):
            s += x[k] * cmath.exp(-2j * math.pi * m * k / n)
        out.append(s)
    return out


def magnitude_spectrum(x: list[float]) -> list[float]:
    """Returns power spectrum |H[m]|^2 for m=0..N-1."""
    h = dft(x)
    return [(c.real * c.real + c.imag * c.imag) for c in h]


def peak_period_hours(hist24: list[float]) -> dict:
    """Given a 24-element hourly histogram, find dominant period.

    Returns: {peak_m, period_hours, power, ratio_to_mean_power}
    """
    if len(hist24) != 24:
        raise ValueError("expect 24-bin histogram")
    spec = magnitude_spectrum(hist24)
    # m=0 is DC; m=1..12 are physical frequencies (m=12 is Nyquist)
    physical = spec[1:13]
    if not physical:
        return {"peak_m": 0, "period_hours": float("inf"), "power": 0.0, "ratio_to_mean_power": 1.0}
    peak_idx = max(range(len(physical)), key=lambda i: physical[i])
    peak_m = peak_idx + 1
    mean_power = sum(physical) / len(physical)
    return {
        "peak_m": peak_m,
        "period_hours": 24.0 / peak_m,
        "power": physical[peak_idx],
        "ratio_to_mean_power": physical[peak_idx] / mean_power if mean_power > 0 else 1.0,
    }
