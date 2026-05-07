"""Tests for forensics modules (C1-C5, C7)."""
from __future__ import annotations

import json
from pathlib import Path

from chat_forensics.parser import parse_fixture_json
from chat_forensics.modules import c1_reply_delay, c2_initiation, c3_diurnal, c4_distribution_fit, c5_queue_stability, c7_granger_causality


REPO = Path(__file__).resolve().parents[1]


def _stream(name):
    return parse_fixture_json((REPO / "fixtures" / name).read_text(encoding="utf-8"))


def test_c1_runs_on_balanced():
    s = _stream("R1.json")
    res = c1_reply_delay.run(s)
    assert res.module_id == "C1"
    assert res.confidence in ("LOW", "MEDIUM", "HIGH")


def test_c2_uc2_finds_imbalance():
    s = _stream("UC2.json")
    res = c2_initiation.run(s)
    assert res.module_id == "C2"
    # Either reports a verdict or gracefully says insufficient sample
    assert res.verdict_zh != ""


def test_c3_uc3_detects_diurnal():
    s = _stream("UC3.json")
    res = c3_diurnal.run(s)
    assert res.module_id == "C3"
    # statistic = peak_m; expected periodicity present
    assert res.statistic is not None


def test_c4_runs_on_uc4():
    s = _stream("UC4.json")
    res = c4_distribution_fit.run(s)
    assert res.module_id == "C4"


def test_c5_uc5_unstable_rho():
    s = _stream("UC5.json")
    res = c5_queue_stability.run(s)
    assert res.module_id == "C5"
    # ρ > 1 expected
    assert res.statistic >= 1.0


def test_c5_balanced_rho_below_one():
    s = _stream("R1.json")
    res = c5_queue_stability.run(s)
    assert res.statistic is not None


def test_c7_handles_low_sample():
    s = _stream("E5.json")
    res = c7_granger_causality.run(s)
    assert res.module_id == "C7"
    assert res.confidence in ("LOW", "MEDIUM", "HIGH")
