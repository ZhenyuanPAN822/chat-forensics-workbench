"""Tests for the K-S test primitive (Massey 1951 reference)."""
from __future__ import annotations

import json
import math
from pathlib import Path

from chat_forensics.primitives.kstest import kstest, exponential_cdf, _critical_05


REPO = Path(__file__).resolve().parents[1]


def test_critical_value_n20_matches_massey():
    # Massey 1951 Table 1: D_crit at alpha=0.05, n=20 = 0.294
    assert abs(_critical_05(20) - 0.294) < 0.001


def test_critical_value_asymptotic_large_n():
    # Asymptotic 1.36 / sqrt(n) for n > 35
    assert abs(_critical_05(100) - 1.36 / math.sqrt(100)) < 1e-9


def test_v1_validation_uniform_n30():
    """V1 fixture: 30 uniform samples; critical = 0.242."""
    fix = json.loads((REPO / "fixtures" / "V1.json").read_text(encoding="utf-8"))
    assert abs(fix["expected_critical_05"] - _critical_05(30)) < 0.001


def test_uniform_samples_against_uniform_cdf_pass():
    # If we test uniform samples against uniform CDF, K-S should NOT reject
    samples = [(i + 0.5) / 30.0 for i in range(30)]
    res = kstest(samples, lambda x: max(0.0, min(1.0, x)))
    assert res["rejected_05"] is False


def test_known_bursty_against_exponential_rejects():
    # Heavy-tailed samples should reject Exponential null
    import random
    random.seed(11)
    samples = [random.paretovariate(1.2) for _ in range(120)]
    rate = 1.0 / (sum(samples) / len(samples))
    res = kstest(samples, exponential_cdf(rate))
    assert res["rejected_05"] is True
