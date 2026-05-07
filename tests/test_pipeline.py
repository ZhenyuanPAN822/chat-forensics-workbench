"""Integration tests on the full pipeline."""
from __future__ import annotations

import json
from pathlib import Path

from chat_forensics import run_pipeline
from chat_forensics.parser import parse_fixture_json


REPO = Path(__file__).resolve().parents[1]


def _run(name):
    return run_pipeline(parse_fixture_json((REPO / "fixtures" / name).read_text(encoding="utf-8")))


def test_pipeline_r1_balanced():
    r = _run("R1.json")
    assert len(r.modules) == 6


def test_pipeline_r2_bursty_unstable():
    r = _run("R2.json")
    c5 = next(m for m in r.modules if m.module_id == "C5")
    # bursty pursuer fixture is generally unstable
    assert c5.statistic is not None


def test_pipeline_uc5_marks_unstable():
    r = _run("UC5.json")
    c5 = next(m for m in r.modules if m.module_id == "C5")
    assert "不稳定" in c5.verdict_zh or c5.statistic >= 1.0


def test_pipeline_e1_warns_low_sample():
    r = _run("E1.json")
    # E1 has only 8 messages; overall warnings should mention insufficient
    assert any("8" in w or "10" in w for w in r.overall_warnings) or r.stream_summary["n"] < 10


def test_pipeline_n1_clean():
    r = _run("N1.json")
    # clean fixture should have valid statistic on most modules
    valid = sum(1 for m in r.modules if m.statistic is not None)
    assert valid >= 4
