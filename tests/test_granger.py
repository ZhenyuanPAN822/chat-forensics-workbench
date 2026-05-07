"""Tests for Granger causality primitive (V4 reference)."""
from __future__ import annotations

import json
from pathlib import Path

from chat_forensics.primitives.granger import granger_test


REPO = Path(__file__).resolve().parents[1]


def test_v4_known_causal_structure():
    """V4: x causes y by construction; Granger p should be < 0.05."""
    fix = json.loads((REPO / "fixtures" / "V4.json").read_text(encoding="utf-8"))
    res = granger_test(fix["x"], fix["y"], p=fix["lags"])
    assert res["p_value"] < fix["expected_p_below"]


def test_independent_series_no_causality():
    import random
    random.seed(13)
    n = 200
    x = [random.gauss(0, 1) for _ in range(n)]
    y = [random.gauss(0, 1) for _ in range(n)]
    res = granger_test(x, y, p=3)
    assert res["p_value"] > 0.05


def test_insufficient_sample_returns_flag():
    res = granger_test([1.0] * 5, [2.0] * 5, p=3)
    assert res.get("insufficient", False) or res["p_value"] == 1.0


def test_lag_param_respected():
    res = granger_test([float(i) for i in range(50)], [float(i) for i in range(50)], p=2)
    assert res["lags"] == 2
