"""Tests for the FFT primitive."""
from __future__ import annotations

import math

from chat_forensics.primitives.fft import dft, magnitude_spectrum, peak_period_hours


def test_dft_constant_signal_dc_only():
    x = [1.0] * 24
    h = dft(x)
    # DC should equal sum
    assert abs(h[0].real - 24.0) < 1e-9
    # Other frequencies should be ~0
    for m in range(1, 24):
        assert abs(h[m]) < 1e-9


def test_dft_period_24_pure_cosine():
    x = [math.cos(2 * math.pi * k / 24) for k in range(24)]
    spec = magnitude_spectrum(x)
    # m=1 should dominate
    physical = spec[1:13]
    peak = max(range(len(physical)), key=lambda i: physical[i])
    assert peak == 0  # m=1 is index 0 in physical


def test_uc3_diurnal_peak_recovers():
    # synthetic histogram with peak at hour 23
    h = [1.0] * 24
    h[22] = 6.0
    h[23] = 12.0
    h[0] = 4.0
    res = peak_period_hours(h)
    # m=1 (24h period) should be the dominant freq
    assert res["peak_m"] == 1
