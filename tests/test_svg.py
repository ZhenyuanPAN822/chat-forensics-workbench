"""Tests for SVG renderer."""
from __future__ import annotations

from pathlib import Path

from chat_forensics import run_pipeline, render_svgs
from chat_forensics.parser import parse_fixture_json


REPO = Path(__file__).resolve().parents[1]


def _r(name):
    return run_pipeline(parse_fixture_json((REPO / "fixtures" / name).read_text(encoding="utf-8")))


def test_three_svgs_returned():
    svgs = render_svgs(_r("R1.json"))
    assert "reply_delay_histogram" in svgs
    assert "diurnal_spectrum" in svgs
    assert "queue_gauge" in svgs


def test_each_svg_is_valid_root():
    svgs = render_svgs(_r("UC5.json"))
    for k, v in svgs.items():
        assert v.startswith("<svg") and v.endswith("</svg>"), k


def test_gauge_shows_rho():
    svgs = render_svgs(_r("UC5.json"))
    assert "ρ" in svgs["queue_gauge"]
