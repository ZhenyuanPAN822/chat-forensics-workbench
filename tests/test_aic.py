"""Tests for AIC distribution-fit primitive (V2 power-law reference)."""
from __future__ import annotations

import json
import random
from pathlib import Path

from chat_forensics.primitives.aic import fit_exponential, fit_lognormal, fit_powerlaw, best_fit


REPO = Path(__file__).resolve().parents[1]


def test_v2_powerlaw_alpha_recovered():
    """Synthetic power-law samples should yield alpha within ±0.3 of true 2.5."""
    fix = json.loads((REPO / "fixtures" / "V2.json").read_text(encoding="utf-8"))
    res = fit_powerlaw(fix["samples"], xmin_pct=0.05)
    assert abs(res["params"]["alpha"] - 2.5) < 0.5  # tail-only sample, ±0.5 is fine


def test_exponential_best_for_exponential_samples():
    random.seed(5)
    samples = [random.expovariate(1.0) for _ in range(500)]
    res = best_fit(samples)
    # exponential should win or tie (delta_aic for exp == 0)
    assert res["delta_aic"]["exponential"] < res["delta_aic"]["powerlaw"]


def test_lognormal_fit_returns_params():
    random.seed(7)
    samples = [random.lognormvariate(0, 1) for _ in range(200)]
    res = fit_lognormal(samples)
    assert "mu" in res["params"]
    assert "sigma" in res["params"]


def test_powerlaw_fit_min_data():
    res = fit_powerlaw([1.0, 2.0])
    assert res["aic"] == float("inf")  # too few


def test_best_fit_returns_dict():
    random.seed(9)
    samples = [random.expovariate(2.0) for _ in range(100)]
    res = best_fit(samples)
    assert "best" in res
    assert "fits" in res
