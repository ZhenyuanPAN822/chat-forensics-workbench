"""Tests for the exact binomial test (V3 reference)."""
from __future__ import annotations

import json
from pathlib import Path

from chat_forensics.primitives.binomial import binomial_test


REPO = Path(__file__).resolve().parents[1]


def test_v3_known_p_value():
    """V3: k=15, n=20, p0=0.5; expected p≈0.041 (two-sided)."""
    fix = json.loads((REPO / "fixtures" / "V3.json").read_text(encoding="utf-8"))
    res = binomial_test(fix["k"], fix["n"], fix["p0"])
    # textbook two-sided exact p ≈ 0.041
    assert abs(res["p_value"] - 0.041) < 0.005


def test_balanced_k_n_p1():
    """For k=n/2 with p0=0.5, p≈1.0."""
    res = binomial_test(50, 100, 0.5)
    assert res["p_value"] > 0.9


def test_extreme_imbalance_rejects():
    res = binomial_test(95, 100, 0.5)
    assert res["p_value"] < 1e-15


def test_p_value_bounded():
    res = binomial_test(40, 50, 0.5)
    assert 0 <= res["p_value"] <= 1
